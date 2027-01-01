"""Replay six actual RC1 Forge event streams in synthetic envelopes plus one local call tree."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
MINT = '0eebfc46d23d420f9a5b6c3c2e377e6a9cf1fe68c84f7ab627e31b568354a3a4'
TRACE = '1ba56f5c0921237a391d2df1e1bf7d761525a2190422c9b61076e64d06fc3683'
LOGS = [
    '959cccd035d156bef7c85a8581fcdeadc375ce40695d43a76e05436d3f42270a',
    'bc0dfd7056df64326c2f649e8ec31e7c20bd0cf9b21acc43992f1f94d1e729b8',
    'e50efc54ac2db09f7028f0419f966d325b7f6016442137caff22f00bbef2dfa3',
    '1ae49db83591665f1c1a048116fe6da8adee20dc5d8d73f2e5164673f7a3d96a',
    '5223f8903d35626941ea47c05b7f4274c55db3e71c48549a6c344a4e779d8951',
    '3e34ebd74fd99d40aa61d62ac44528f067b2f58bfec0c599a7cd0f33a57fd450',
]


def need(ok):
    if not ok:
        raise ValueError('Settlement check failed')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(path, pin):
    raw = path.read_bytes()
    need(sha(raw) == pin)
    return raw


def unpack(raw):
    def uint(p):
        return int.from_bytes(raw[p:p+32], 'big')
    count = uint(32)
    need(uint(0) == 32 and 0 < count <= 64)
    for i in range(count):
        off = 64 + uint(64 + i*32)
        t = off + uint(off)
        d = off + uint(off+32)
        need(uint(t) <= 4 and d+32+uint(d) <= len(raw))
        yield dict(address='0x'+raw[off+76:off+96].hex(),
                   topics=['0x'+raw[p:p+32].hex() for p in range(t+32,t+32+32*uint(t),32)],
                   data='0x'+raw[d+32:d+32+uint(d)].hex())


def addr(i):
    return f'0x{i:040x}'


def exercise(a):
    capsule = a.capsule.resolve(strict=True)
    cli = HERE/'rc_mint_settlement.py'
    tool = runpy.run_path(str(cli))
    drop = runpy.run_path(str(HERE/'rc_proof.py'))['load'](capsule)
    from zzz_ops import abi, operator_review
    from frontend_api import fixed_artwork
    state = operator_review.decode(pinned(a.call, TRACE), 2 << 20)
    # This separate preconfigured PUBLIC lab has no team reservation. Check
    # the real direct trace only. Never accept its configuration as a sale.
    root = state['trace']
    review = dict(payer=root['from'], recipient=root['from'], quantity='3')
    terms = dict(fee_bps='1000', creator_payout_address=state['creator'],
                 fee_recipient=addr(state['config'][13]), nft_contract=state['nft'], seadrop=root['to'])
    need(tool['check_trace'](root, root, terms, review, abi) == dict(
        gross_wei='150000000000000000', platform_wei='15000000000000000', creator_wei='135000000000000000'))

    batch = json.loads(pinned(a.mints/'result.json', MINT))
    roles = json.loads(pinned(a.roles, batch['roles']))[0]
    source = pinned(a.mints/'changes/test/Maximum.t.sol', batch['harness']).decode('ascii')
    calls = re.findall(r'buy\([12],[^;]*?hex"([a-f0-9]+)",true', source)
    need(len(calls) == 4)
    plans = [json.loads(pinned(a.mints/f'private-plan-{i}.json', p)) for i, p in enumerate(batch['plans'])]
    receipts, samples = [], []
    for i, (version, qty, paid, fee, stamp) in enumerate([
            (0, 1, 0, 0, 1796862209), (0, 1, 50000000000000000, 1250000000000000, 1796862284),
            (1, 1, 50000000000000000, 1250000000000000, 1796862284),
            (2, 1, 50000000000000019, 1250000000000000, 1796862329),
            (3, 3, 150000000000000057, 4995000000000001, 1796862384),
            (4, 1, 50000000000000019, 1665000000000000, 1796862652)]):
        manifest = plans[version]
        terms = manifest['request']
        buyer, payer = addr(100001 + min(i, 4)), addr(100000)
        phase = 'team' if i == 0 else 'allowlist' if i <= 3 else 'public'
        calldata = ('0x' + calls[i] if i < 4 else abi.calldata('mintPublic(address,address,address,uint256)',
                    roles['nft'], terms['fee_recipient'], buyer, qty))
        intent = dict(schema=1, manifest=manifest, intent=dict(caller=payer, minter=buyer, phase=phase,
                      quantity=str(qty), review_timestamp=str(stamp)),
                      unsigned_transaction={'chain_id':'4663', 'from':payer, 'to':roles['seadrop'],
                                            'value':str(paid), 'data':calldata})
        common = dict(blockNumber=hex(200 + i), blockHash='0x'+f'{i+123:064x}', transactionIndex='0x2')
        txid = '0x'+f'{i+1000:064x}'
        tx = dict(common, hash=txid, input=calldata, value=hex(paid), chainId='0x1237',
                  **{'from':payer, 'to':roles['seadrop']})
        raw = pinned(a.mints/f'private-logs-{i}.abi', LOGS[i])
        logs = [dict(log, **common, transactionHash=txid, logIndex=hex(11+j), removed=False)
                for j, log in enumerate(unpack(raw))]
        receipt = dict(common, transactionHash=txid, logs=logs, status='0x1', contractAddress=None,
                       **{'from':payer, 'to':roles['seadrop']})
        def leg(to, value, payload='0x'):
            return {'type':'CALL', 'from':roles['seadrop'], 'to':to, 'value':hex(value), 'input':payload}
        children = [leg(roles['nft'], 0, abi.calldata('mintSeaDrop(address,uint256)', buyer, qty))]
        if paid:
            children.extend([leg(terms['fee_recipient'], fee), leg(terms['creator_payout_address'], paid - fee)])
        trace = dict(type='CALL', calls=children, to=roles['seadrop'], input=calldata, value=hex(paid),
                     **{'from':payer})
        capture = dict(transaction=tx, receipt=receipt, trace=trace)
        anchor = dict(schema=1, transaction_hash=txid, block_hash=common['blockHash'],
                      block_number=common['blockNumber'], transaction_index='0x2', timestamp=hex(stamp),
                      vault=roles['vault'], helper=roles['seadrop_mint'], first_ordinal=1+i if i < 5 else 8,
                      intent_sha256=sha(drop.render(intent)), capture_sha256=sha(drop.render(capture)))
        result = tool['reconcile'](capsule, anchor, intent, capture)
        need(result['amounts'] == dict(gross_wei=str(paid), platform_wei=str(fee), creator_wei=str(paid-fee)))
        need(len(result['issuance']) == qty and not result['production_approved'])
        receipts.append(result)
        samples.append((anchor, intent, capture))
    need([row['ordinal'] for r in receipts for row in r['issuance']] == list(range(1,9)))
    need(len({row['token_id'] for r in receipts for row in r['issuance']}) == 8)
    need(sum(int(r['amounts']['platform_wei']) for r in receipts) == int(batch['observed']['platform wei']))

    # Repeat only the affected comparison for each disagreement.
    bad = []
    def refuse(label, work):
        try:
            work()
        except tool['Refused']:
            bad.append(label)
            return
        raise ValueError('Unexpected match for ' + label)

    anchor, intent, capture = samples[4]
    sale = intent['manifest']['request']
    reviewed = drop.review_mint(intent, source_capsule=capsule)
    tx, receipt, tree = capture.values()
    def identity(tx=tx, rx=receipt, header=anchor):
        return tool['check_identity'](tx, rx, header, sale, reviewed, abi.address)
    header = identity()
    for field, value in dict(hash='0x'+'f'*64, input=tx['input']+'00', value='0x0',
                             chainId='0x01', transactionIndex='0x3').items():
        refuse(field, lambda: identity(tx=dict(tx, **{field:value})))
    for field, value in dict(status='0x0', transactionHash='0x'+'c'*64, blockHash='0x'+'b'*64,
                             to=addr(91)).items():
        refuse(field, lambda: identity(rx=dict(receipt, **{field:value})))
    refuse('stale end', lambda: identity(header=dict(anchor, timestamp=hex(1796862480))))
    for field, value in [('first_ordinal', 6), ('first_ordinal', True), ('vault', addr(93)), ('helper', addr(92))]:
        refuse('anchor ' + field, lambda: tool['issuance'](receipt['logs'], header,
               dict(anchor, **{field:value}), sale, reviewed, abi, fixed_artwork))
    for label, ix, key, value in [('removed', 0, 'removed', True), ('duplicate index', 1, 'logIndex', '0xb'),
                                 ('wrong transaction', 3, 'transactionHash', '0x'+'d'*64),
                                 ('vault price', 1, 'data', tool['word'](1)), ('wrong NFT', 2, 'topics', []),
                                 ('artwork', 4, 'data', '0x'), ('metadata', 5, 'data', '0x'),
                                 ('singleton rate', -1, 'data', '0x')]:
        changed = deepcopy(receipt['logs'])
        changed[ix][key] = value
        refuse(label, lambda: tool['issuance'](changed, header, anchor, sale, reviewed, abi, fixed_artwork))
    for label, ix, field, value in [('fee short', 1, 'value', hex(4995000000000000)),
                                    ('reverted creator', 2, 'error', 'revert'), ('creator', 2, 'to', addr(93)),
                                    ('wrong mint', 0, 'input', '0x')]:
        changed = deepcopy(tree)
        changed['calls'][ix][field] = value
        refuse(label, lambda: tool['check_trace'](changed, tx, sale, reviewed, abi))
    for label, legs in [('missing creator', tree['calls'][:2]), ('double fee', tree['calls']+tree['calls'][1:2])]:
        refuse(label, lambda: tool['check_trace'](dict(tree, calls=legs), tx, sale, reviewed, abi))
    # Same PUBLIC gross, recipient and calldata, different fee rate.
    old = dict(intent, manifest=plans[2])
    drop.review_mint(old, source_capsule=capsule)
    refuse('stale PUBLIC split', lambda: tool['reconcile'](capsule, anchor, old, capture))
    changed = deepcopy(tree)
    for leg, amount in zip(changed['calls'][1:], (3750000000000001,146250000000000056), strict=True):
        leg['value'] = hex(amount)
    # Even a trace made to agree with the old terms must disagree with the actual sale log.
    refuse('stale singleton event', lambda: tool['reconcile'](
        capsule, anchor, old, dict(capture, trace=changed)))
    approved, rotated, completed = samples[2]
    original = dict(rotated, manifest=plans[0])
    drop.review_mint(original, source_capsule=capsule)
    refuse('old creator with unchanged proof', lambda: tool['reconcile'](
        capsule, approved, original, completed))

    a.output.mkdir(exist_ok=False)
    args = [sys.executable,'-I','-B',str(cli),'--capsule',str(capsule)]
    for key, obj in [('anchor',anchor), ('intent',intent), ('capture',capture)]:
        path = a.output/('private-'+key+'.json')
        path.write_bytes(drop.render(obj))
        args += ['--'+key, str(path)]
    out = a.output/'private-result.json'
    args += ['--output', str(out), '--anchor-sha256', sha(drop.render(anchor))]
    def run(command, code):
        r = subprocess.run(command, capture_output=True, timeout=40)
        need(r.returncode == code and not r.stdout and
             (not r.stderr if code == 0 else r.stderr.startswith(b'Mint reconciliation refused.')))
    run(args[:-1]+['0'*64], 1)
    need(not out.exists())
    run(args, 0)
    saved = out.read_bytes()
    need(json.loads(saved) == dict(receipts[4], anchor_sha256=args[-1], checker_sha256=sha(cli.read_bytes())))
    run(args, 1)
    need(out.read_bytes() == saved)
    need(len(list(a.output.iterdir())) == 4)
    proof = dict(checker=sha(cli.read_bytes()), script=sha(Path(__file__).read_bytes()), mint=MINT, trace=TRACE,
                 receipts=6, issued=8, event_counts=[len(s[2]['receipt']['logs']) for s in samples],
                 emitter_streams=LOGS, refused=bad, cli_controls=['wrong anchor pin','existing output'],
                 actual_public_direct_calls=len(root['calls']), actual_public_trace_only=True,
                 scope='Forge event bodies in synthetic RPC envelopes and payout frames. Independent '
                       'Anvil PUBLIC direct call tree only. No platform, inclusion, finality or fee acceptance.',
                 deployment=False, sealing=False, submitted_transactions=0, production_approved=False)
    (a.output/'result.json').write_text(json.dumps(proof, indent=2, sort_keys=True)+'\n',
                                       encoding='ascii', newline='\n')
    print('Six receipts, eight IDs, negative controls', len(bad)+2)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for key in ('capsule', 'mints', 'roles', 'call', 'output'):
        parser.add_argument('--'+key, type=Path, required=True)
    exercise(parser.parse_args())
