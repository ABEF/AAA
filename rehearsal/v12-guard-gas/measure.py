"""Unsigned V12 LP delta screen on authentic external code, synthetic Q03 balances.

Read-only eth_call/eth_estimateGas/debug_traceCall overrides are scoped to
each measurement. The old ETH opening receipt is a prerequisite for growth,
replayed only on the owned offline node, never regraded as a new test.
"""
import argparse
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fixture import (Local, END, CAP, CONTEXT, GENESIS, need, number, verify_code, logs,
                     record, load, sha, checked, keccak256)
from bindings import streams, TARGETS

PINS = '61ce9f17f5375609296d6a01d0e31712e7494fe49836b444d1ff16d6c094e2d1'
LIVE = 'a246c760f8edea95081e8b59f743d1c414aefb27c974ff747fa5328f1eb57073'
GROWTH = '0x95d0ad3d7ff9df49809dfca453b1401003562d202817adfe381384f5127d8254'
INTENTS = {
    'opening-ETH': '3ddd9fcd0ce001845cbe49b47163eb7f0554b187f1e98e736b28db2c19bc64bc',
    'opening-ZZZ': '1c6c915e75a47ecd537f572f063cb224d057e031aecbe12546917743c58bc34e',
    'growth-ETH': '8689b84bd442703cb7280f26183a68d4c145e92945f2d8a68e6f9add9b7d3eca',
    'growth-ZZZ': '42e6833c037afdcc714a76852d602083f430f283619e651642a3d662ab566e2c',
}
RECEIPTS = {
    'opening-ETH': '68aaa588569df210a2da49187d9f32e407293717b381bc70caf0b47a3bdfc269',
    'opening-ZZZ': '15246057a83f4f53e5350bb16a7e69c5b09823d8e312f050c347cfdf8876ada6',
    'growth-ETH': '51f129c464707836034b064ac78c34b217616f82c5d37c77d1bb03fc5f3a5a0a',
    'growth-ZZZ': 'f9f30c4ef2000591329eb2e2b8f7baa9ed8c1a73c40304addbe0589ad474ea08',
}
HEADS = {'opening-ZZZ': (1511,1796866085,END), 'opening-ETH': (1512,1796866086,END),
         'growth-ETH': (1513,1796866090,GROWTH), 'growth-ZZZ': (1514,1796866090,GROWTH)}


def digest(raw):
    return '0x'+keccak256(raw).hex()


def bind(comparison, ctx):
    pins = load(HERE/'bindings.json', PINS)
    _, out = streams(comparison)
    changes, hashes = {}, {}
    for role, name in TARGETS.items():
        spec = pins['bindings'][role]
        raw = out['contracts']['src/'+name+'.sol'][name]['evm']['deployedBytecode']['object']
        code = bytearray.fromhex(raw)
        need(len(code) <= 24576 and sha(code)==spec['template_sha256'], 'Runtime template')
        for dep, starts in spec['offsets'].items():
            data = bytes.fromhex(ctx['contracts'][dep][2:]).rjust(32,b'\0')
            for pos in starts:
                need(code[pos:pos+32]==bytes(32), 'Immutable placeholder')
                code[pos:pos+32] = data
        hashes[role] = digest(bytes(code))
        need(hashes[role]!=ctx['runtime_pins'][role], 'Expected changed code')
        changes[ctx['contracts'][role]] = {'code':'0x'+code.hex()}
    return changes, hashes


def selector(signature):
    return digest(signature.encode())[:10]


def walk(node):
    yield node
    for inner in node.get('calls',[]):
        yield from walk(inner)


def ledger(trace):
    def events(root):
        for frame in walk(root):
            yield from frame.get('logs',[])
    rows = list(events(trace))
    need(len({r['index'] for r in rows})==len(rows), 'Nonunique trace log index')
    return logs(sorted(rows,key=lambda x:number(x['index'])))


def inspect(trace, old_trace, receipt, a):
    need(not trace.get('error') and trace.get('output','0x')=='0x', 'Guarded trace reverted')
    actual = ledger(trace)
    need(actual == logs(receipt['logs']) == ledger(old_trace), 'Changed ordered events')
    frames = list(walk(trace))
    executor = a['lp_position_executor']
    math = a['lp_balance_math']
    increase = selector('increase(bytes32,uint256,uint256,uint256,uint128,uint256)')
    debt = selector('deploymentDebts(uint160,int24,int24,uint128)')
    calls = [f for f in frames if f.get('to')==executor and f['input'][:10]==increase]
    need(len(calls)==1 and calls[0]['from']==a['liquidity'], 'Existing main increase')
    subtree = list(walk(calls[0]))
    def gross(f):
        return f.get('from')==executor and f.get('to')==math and f['input'][:10]==debt
    debts = [f for f in subtree if gross(f)]
    need(len(debts)==1 and len(calls[0]['output'])==130 and calls[0]['output']==debts[0]['output'],
         'Gross debts and actual spent')
    need(not any(gross(f) for f in walk(old_trace)), 'Wrong comparison scope')
    # The only expected additional reads are the router's balanceMath()
    # lookup and the two-asset gross debt calculation. Compare all external
    # dependency calls, including any nested failures, in execution order.
    checks = {}
    for role in ('pool_manager','position_manager','state_view','permit2','zzz','rewards','fees','royalties'):
        def path(root):
            return [(c.get('type'),c.get('from'),c.get('input'),c.get('value'),c.get('output'),c.get('error'))
                    for c in walk(root) if c.get('to')==a[role]]
        observed = path(trace)
        need(observed and observed==path(old_trace), 'External or accounting call delta: '+role)
        checks[role] = len(observed)
    return dict(ordered_events=len(actual), unchanged_calls=checks, trace_gas=number(trace['gasUsed']),
                gross_equals_spent=[str(number(calls[0]['output'][j:j+64])) for j in (2,66)],
                trace_sha256=sha(json.dumps(trace,sort_keys=True,separators=(',',':')).encode()))


def capture(local, folder, name, ctx, overrides):
    case = folder/name
    intent = load(case/'INTENT.json',INTENTS[name])
    receipt = load(case/'RECEIPT_PRIVATE.json',RECEIPTS[name])['receipt']
    raw = (case/'TRACE_PRIVATE.json.gz').read_bytes()
    need(sha(raw)==intent['exact_nonreverting_padded_trace_sha256'], 'Historical trace pin')
    old = json.loads(gzip.decompress(raw))
    src = intent['exact_submitted']
    anchor = local.head()
    a = ctx['contracts']
    need((number(anchor['number']),number(anchor['timestamp']),anchor['stateRoot'])==HEADS[name], 'Predecessor')
    need(local.call('eth_getTransactionCount',src['from'],'latest')==src['nonce']
         and src['to']==a['activation_entry'] and src['data'].startswith('0x6169e438'), 'Entrant or calldata')
    tx = {k:src[k] for k in ('from','to','data','value')}
    tx['gas'] = hex(CAP)
    block = anchor['number']
    estimate = number(local.call('eth_estimateGas',tx,block,overrides))
    padded = (estimate*120+99)//100
    need(21000 <= estimate <= padded <= CAP, '32M budget with 20 percent padding')
    tx['gas'] = hex(padded)
    need(local.call('eth_call',tx,block,overrides)=='0x', 'Exact padded call')
    trace = local.call('debug_traceCall',tx,block,dict(tracer='callTracer',tracerConfig={'withLog':True},
                                                      timeout='45s',stateOverrides=overrides))
    need(local.head()==anchor and local.call('eth_getTransactionCount',src['from'],'latest')==src['nonce'],
         'Read-only anchor or sender drift')
    return dict(name=name, gas_estimate=estimate, padded=padded, margin=CAP-padded, predecessor=HEADS[name],
                previous_estimate=intent['estimate'], delta=estimate-intent['estimate'],
                **inspect(trace,old,receipt,a))


PROJECTION = '28aa7188b9c956215246e0a951582048ddb2ac8b02d854d23eb82779d3ad3a9c'


def verify_projection(document):
    """Pin actual accounts, storage, environment and blocks, independently of CLI map order."""
    genesis, blocks = [], []
    for block in document['blocks']:
        (blocks if number(block['header']['number']) else genesis).append(block)
    need(len(genesis)==4 and len(blocks)==1511, 'Unexpected block population')
    # Keep the effective height-zero record distinct from the three older
    # Anvil load records. All records remain covered by the digest.
    ordered = sorted(genesis[:-1], key=lambda b:b['header']['timestamp'])
    ordered.append(genesis[-1])
    ordered.extend(sorted(blocks,key=lambda b:number(b['header']['number'])))
    raw = json.dumps(dict(document,blocks=ordered),sort_keys=True,separators=(',',':')).encode('ascii')
    need(sha(raw)==PROJECTION, 'Unreviewed predecessor state')


def derive(folder, dest):
    """Keep all accounts and blocks. The CLI's 1.5 GB mined-transaction
    lookup table is unnecessary for current-state calls. Never use this
    projection as history or as an operational recovery artifact.
    """
    import runpy
    meta = json.loads((folder/'summary.json').read_bytes())
    original = folder/'private.json'
    checked(original, meta['snapshot_sha256'])
    need(meta['receipts']==986 and meta['checked_intermediate_roots']==851 and
         meta['state_root']==END, 'Reconstruction evidence')
    with original.open('rb') as f:
        prefix = f.read(32 << 20)
        ix = prefix.find(b'],"transactions":')
        need(ix>0, 'Snapshot layout')
        document = json.loads(prefix[:ix+1]+b'}')
    need(set(document)=={'accounts','blocks','block','best_block_number'}
         and document['best_block_number']==1511 and len(document['accounts'])==125, 'Snapshot shape')
    proof = HERE.parents[1]/'evidence/wallet-concurrency-20261202/verify/build_source10_maximum_manifest_r10.py'
    checked(proof,'1827fe49b5391d651535ebad69422e1f5c6802292430b53dc198b5220765a41d')
    h = runpy.run_path(str(proof))['header_hash']
    blocks = document['blocks']
    zeros = [i for i,b in enumerate(blocks) if number(b['header']['number'])==0]
    positives = {number(b['header']['number']):b['header'] for b in blocks if number(b['header']['number'])}
    need(len(zeros)+len(positives)==len(blocks) and set(positives)==set(range(1,1512)), 'All blocks')
    genesis = positives[1]['parentHash']
    match = [i for i in zeros if h(blocks[i]['header'],keccak256)==genesis]
    # Anvil loads the last height-zero record for numeric header reads.
    need(len(match)==1 and genesis==GENESIS and positives[1511]['stateRoot']==END and
         h(positives[1511],keccak256)=='0xcaefc273d94db801692566c8c1e8ba6083451ae72d03bb5ebaaf6420dcc98b8f',
         'Authenticated terminal and creation headers')
    i,j = match[0],zeros[-1]
    blocks[i],blocks[j] = blocks[j],blocks[i]
    document.update(transactions=[],historical_states=None)
    verify_projection(document)
    with dest.open('xb') as f:
        f.write(json.dumps(document,separators=(',',':')).encode('ascii'))
    return meta


def prepare_growth(local, cases):
    # Rebuild the recorded 1,000-active predecessor with its original
    # already-reviewed ETH input. No behavior changes to the saved chain.
    folder = cases/'opening-ETH'
    tx = load(folder/'INTENT.json',INTENTS['opening-ETH'])['exact_submitted']
    old = load(folder/'RECEIPT_PRIVATE.json',RECEIPTS['opening-ETH'])['receipt']
    need(tx['to'] and tx['data'].startswith('0x6169e438') and local.head()['stateRoot']==END
         and local.call('eth_getTransactionCount',tx['from'],'latest')==tx['nonce'], 'Growth setup')
    local.call('anvil_impersonateAccount',tx['from'])
    local.call('evm_setNextBlockTimestamp',HEADS['growth-ETH'][1])
    record(local.folder/'private-intent.json',dict(only_local=True, never_resend=True,
           pinned_prerequisite_sha256=INTENTS['opening-ETH']))
    txid = local.call('eth_sendTransaction',tx)
    import time
    for _ in range(60):
        receipt = local.call('eth_getTransactionReceipt',txid)
        if receipt:
            break
        time.sleep(.05)
    need(receipt and receipt['transactionHash']==txid and number(receipt['status'])==1
         and logs(receipt['logs'])==logs(old['logs']) and receipt['gasUsed']==old['gasUsed']
         and local.head()['stateRoot']==GROWTH, 'Original growth state')
    record(local.folder/'private-receipt.json',dict(txid=txid, state_root=GROWTH))


def run(args):
    folder = args.output.resolve()
    folder.mkdir(exist_ok=False)
    ctx = load(args.cache/'population-002/CONTINUATION_CONTEXT.json',CONTEXT)
    cases = args.cache/'cases-recovery-001'
    changes, hashes = bind(args.comparison,ctx)
    original = folder/'private-current.json'
    meta = derive(args.reconstruction,original)
    live = load(HERE.parents[1]/'evidence/v12-guard-dependencies-20261213/PINAX.json', LIVE)
    need(live['chain']==4663 and live['canonical_rechecked'], 'Live pin record')
    result = dict(scope='guarded V12 LP pair on prior Q03 activation-bitmap-20261202 state and caller',
                  state_projection='all accounts and blocks, canonical genesis last, no mined transaction lookup',
                  fixture=meta, live_dependency_anchor=live['anchor'], bound_runtime_keccak=hashes,
                  cap=CAP,padding_bps=2000, deployment=False, sealing=False, public_transactions=0,
                  measured_transactions_submitted=0, full_v12_graph=False, production_approved=False)
    with Local(args.anvil.resolve(),original,folder/'node',meta['timestamp']) as local:
        need(local.head()['hash']=='0xcaefc273d94db801692566c8c1e8ba6083451ae72d03bb5ebaaf6420dcc98b8f',
             'Exact 999 predecessor')
        local.reconstruct = True  # only this disposable node, for the two empty blocks and pinned prerequisite
        runtimes = verify_code(local,ctx)
        need(runtimes==meta['dependencies'] and set(runtimes.values())==
             {row['runtime_keccak'] for row in live['runtimes'].values()},'Live code drift')
        for role in TARGETS:
            code = local.call('eth_getCode',ctx['contracts'][role],'latest')
            need(digest(bytes.fromhex(code[2:]))==ctx['runtime_pins'][role], 'Original LP code')
        checks = []
        for name in HEADS:
            if name=='growth-ETH':
                prepare_growth(local,cases)
            elif name!='opening-ZZZ':
                local.call('evm_setNextBlockTimestamp',HEADS[name][1])
                local.call('evm_mine')
            print('Measuring',name,flush=True)
            row = capture(local,cases,name,ctx,changes)
            record(folder/(name+'.json'),row)
            checks.append(row)
            print(name,row['gas_estimate'],row['padded'],row['margin'],flush=True)
        local.identity()
        need(local.head()['stateRoot']==GROWTH and verify_code(local,ctx)==runtimes,'Post-state drift')
    result.update(cases=checks, all_four_bounded=True)
    record(folder/'screen.json',result)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('anvil','cache','reconstruction','comparison','output'):
        cli.add_argument('--'+key,type=Path,required=True)
    run(cli.parse_args())
