"""Read the actual direct PUBLIC mint call tree from the RC1 synthetic pre-sale state."""
import argparse
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rc_cold_entry import lab, read, sha, words, data, addr, CAP, ROLES, need, record

SEED = '746cd539f8d20554d0b0233cb36df863a4a0f1f7f2590418299207d42aef10ce'
STAMP = 1796862479


class Reader(lab.Lab):
    def call(self, method, *params):
        need(method in ('eth_getBlockByNumber', 'eth_chainId', 'eth_call', 'debug_traceCall'),
             'Read-only lab')
        return super().call(method, *params)


def main(args):
    alloc = json.loads(read(args.genesis, SEED))
    roles = json.loads(read(args.roles, ROLES))[0]
    args.output.mkdir(exist_ok=False)
    snapshot = args.output/'private-genesis.json'
    # Build a separate synthetic timestamp at the inclusive public end.
    alloc['timestamp'] = hex(STAMP)
    snapshot.write_text(json.dumps(alloc), encoding='ascii')
    node = Reader(args.anvil, snapshot, args.output/'node', STAMP)
    with node:
        node.reconstruct = False
        head = node.head()
        def view(role, sig, *values):
            return words(node.call('eth_call', dict(to=roles[role], data=data(sig, *values)), 'latest'))
        cfg = view('seadrop_mint', 'mintConfig()')
        price, = view('seadrop_mint', 'reviewedMintPrice()')
        creator, = view('seadrop', 'getCreatorPayoutAddress(address)', int(roles['nft'], 16))
        need(cfg[10] == STAMP and cfg[3] == 1000 and price == 50_000_000_000_000_000,
             'Synthetic sale terms')
        buyer = addr(900011)
        tx = {'from': buyer, 'to': roles['seadrop'], 'value': hex(price * 3), 'gas': hex(CAP),
              'data': data('mintPublic(address,address,address,uint256)',
                           int(roles['nft'], 16), cfg[13], 0, 3)}
        trace = node.call('debug_traceCall', tx, 'latest', dict(
            tracer='callTracer', tracerConfig={'withLog': True},
            stateOverrides={buyer: {'balance':hex(10**18)}}, timeout='45s'))
        need('error' not in trace and node.head() == head and not head['transactions']
             and view('nft', 'mintedCount()') == [0], 'CALL or state')
    need(node.child.poll() is not None, 'Unclosed node')
    record(args.output/'private-call.json', dict(config=cfg, creator=addr(creator), trace=trace,
           nft=roles['nft'], helper=roles['seadrop_mint'], seed=SEED, roles=ROLES,
           source=sha(Path(__file__).read_bytes()), anvil=lab.ANVIL, calls=node.calls))
    print('Read-only PUBLIC trace', len(trace.get('calls', [])), 'direct calls')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('genesis', 'roles', 'anvil', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    main(parser.parse_args())
