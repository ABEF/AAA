"""Only public, deterministic Entry reader controls. No wallet or state overrides."""
import hashlib
import time

import screen
from entry_screen import quantity
from frontend_api import binding_batch, entry_binding_batch, wallet_rpc_batch
from zzz_ops.work_budget import consume, expire_at

require = screen.require
KINDS = ('sealed', 'configuration', 'portfolio')
COUNTS = (105, 125, 71)


def _word(n):
    return n.to_bytes(32, 'big')


def fixture(kind):
    """Use only the two digest precompiles for this synthetic wire check.

    Repeated targets are specific to this probe. Actual preview builders
    require distinct reviewed contract addresses, never these fixtures.
    """
    sealed = kind == 'sealed'
    if sealed:
        rows, plan = binding_batch._plan()
        size = 23
        program = binding_batch._creation()
    else:
        roles, rows, plan = entry_binding_batch._plan(kind)
        size = len(roles)
        program = entry_binding_batch._creation()
    require(len(rows) == COUNTS[KINDS.index(kind)], 'getter_count')
    # Binding has a fixed address[23] head. Entry uses two dynamic tails.
    targets = tuple(2+i%2 for i in range(size))
    head = (*targets, 768) if sealed else (64, 96+size*32, size, *targets)
    args = b''.join(map(_word, head)) + _word(len(plan)) + plan + bytes(-len(plan)%32)
    expected = []
    for index, data in rows:
        digest = hashlib.new('sha256' if targets[index]==2 else 'ripemd160', bytes.fromhex(data[2:]))
        expected.append('0x'+digest.hexdigest().rjust(64,'0'))
    return program + args, args, tuple(expected)


def verify(kind, proof, args, expected):
    if kind == 'sealed':
        words = binding_batch._parse(proof, args, screen.CHAIN)
    else:
        words = entry_binding_batch._parse(proof, args, screen.CHAIN, len(expected))
    require(words == expected, 'getter_value')
    return hashlib.sha256(bytes.fromhex(proof[2:])).hexdigest()


def measure(rpc, result):
    def header(tag):
        row = screen.header(rpc.call('eth_getBlockByNumber', [tag, False]))
        require(tag == 'latest' or row[0] == int(tag, 16), 'height')
        return row

    require(header('0x0')[1] == screen.GENESIS, 'genesis')
    head = quantity(rpc.call('eth_blockNumber'))
    require(head > 11, 'depth')
    anchor = header(hex(head-11))
    require(anchor[2] <= time.time(), 'future')
    expire_at(anchor[2]+120, time.time)
    result.update(anchor=anchor, head=head, proofs={}, targets='public_digest_precompiles',
                  live_popl_state=False, state_overrides=False)
    for kind in KINDS:
        result['stage'] = kind
        code, args, expected = fixture(kind)
        count = len(expected)
        require(len(code) <= 49152, 'initcode_size')
        tx = {'data':'0x'+code.hex(), 'gas':hex(24_000_000), 'value':'0x0', 'from':'0x'+'0'*40}
        for _ in range(count-1):
            consume('calls')
        width = 32*(4+count)
        proof, = wallet_rpc_batch._send(rpc.inner, [('eth_call',[tx,screen.selector(anchor)])],
                                         lengths=(width,))
        digest = verify(kind, proof, args, expected)
        result['proofs'][kind] = dict(rows=count, input_bytes=len(code), output_bytes=width,
                                      input_sha256=hashlib.sha256(code).hexdigest(),
                                      output_sha256=digest)
    result['stage'] = 'closing'
    require(header(hex(anchor[0])) == anchor, 'anchor_changed')
    final = header('latest')
    require(final[0] >= head and anchor[2] <= final[2] <= time.time(), 'final_anchor')
    result['final'] = final
    return anchor
