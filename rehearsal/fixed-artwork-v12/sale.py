"""Local-only V12 configured sale exercise. No key, external RPC or sealing path."""
import argparse
import json
from pathlib import Path
import runpy
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from zzz_ops import deployment_plan as d, opensea_drop as drop, preseal_plan

local = runpy.run_path(str(ROOT / 'scripts/rehearse-local-deployment.py'))
reader = runpy.run_path(str(ROOT / 'scripts/observe-fixed-artwork-mint.py'))
require = local['require']
# Exact reviewed zero-value lab setup and results. Neither a caller-supplied
# transaction list nor addresses from a new configuration are accepted.
SETUP = '026b8fa35a90192e6c8b209e5ba2462502dd40ac843a1d34a724c4df4d5843c2'
GRAPH = '6f8490f3a40d697c578f931ae56828e0f4a6b73d42566ff282eb52af80372d5b'
ANVIL = 'd438383b871c726407ecc5829279bea44ceac63a712be9e010813ca0a15434b6'
SENDER = local['SENDER']
URI = 'ar://' + 'A'*43 + '/fixture/'


def digest(obj):
    return d.sha(json.dumps(obj, sort_keys=True, separators=(',', ':')).encode())


def saved_inputs(path):
    require(path.is_dir(), 'Use the original constructor capture directory')
    evidence = runpy.run_path(str(ROOT / 'scripts/check-local-deployment-evidence.py'))['Evidence'](path)
    wire,_ = evidence.zipped_json('node/rpc-records.json.gz')
    txs = [x['request']['params'][0] for x in wire if x['request']['method']=='eth_sendTransaction']
    require(len(txs)==44 and digest(txs)==SETUP, 'Unreviewed local bootstrap')
    rows = d.decode(evidence.raw('instances.json'),8*1024**2)
    graph = [{k:row[k] for k in ('role','address','runtime_keccak256')} for row in rows]
    require(digest(graph)==GRAPH, 'Unreviewed instance identities')
    return txs,{row.pop('role'):row for row in graph}


def window(start):
    return dict(start=str(start),end=str(start+999))


def setup_sale(capsule, graph, start):
    art = d.Artifacts(build_profile=d.FIXED_ARTWORK_BUILD_PROFILE, source_capsule=capsule)
    abi = preseal_plan._ABI(art)
    def synthetic(i):
        return f'0x{i:040x}'
    request = dict(schema=1,chain_id='4663',nft_contract=graph['nft']['address'],
                   seadrop=d.SEADROP,seadrop_runtime_keccak256=d.SEADROP_HASH,
                   creator_payout_address=local['PAYEE'],fee_bps='250',fee_recipient=synthetic(103),
                   mint_price_wei=str(5*10**16),public_wallet_limit='4',max_batch='4',
                   allowed_payers=[synthetic(107),synthetic(108)],
                   team=[dict(address=synthetic(105),quantity='20')],
                   allowlist=[synthetic(1000+i) for i in range(500)],
                   team_window=window(start),allowlist_window=window(start+1000),
                   public_window=window(start+2000),release_unused_team_to_public=False,
                   review_notes_sha256=d.sha(b'synthetic V12 pre-sale fixture'),
                   source_sha256=drop.source_identity(source_capsule=capsule))
    m = drop.prepare(request,source_capsule=capsule)
    cmds = [
        ('nft','setMintPaused',[True]),
        ('seadrop_mint','configure',[m['mint_config'],request['mint_price_wei'],m['review_hash']]),
        ('nft','updatePublicDrop',[d.SEADROP,m['public_drop']]),
        ('nft','updateAllowList',[d.SEADROP,dict(merkleRoot=m['allowlist_root'],publicKeyURIs=[],allowListURI=URI)]),
        ('nft','updateDropURI',[d.SEADROP,URI]),
        ('nft','updateCreatorPayoutAddress',[d.SEADROP,local['PAYEE']]),
        ('nft','updateAllowedFeeRecipient',[d.SEADROP,request['fee_recipient'],True]),
        # Confirm upstream payer enumeration may differ from the sorted commitment.
        *[('nft','updatePayer',[d.SEADROP,p,True]) for p in reversed(request['allowed_payers'])],
        ('nft','setMintEnd',[m['mint_config']['publicEnd']]),
        ('access','setPaused',[True])]
    names = {role:name for role,name,_ in d.TOP}
    actions = [(name,graph[role]['address'],abi.encode(names[role],name,args)[1]) for role,name,args in cmds]
    require(len(actions)==11 and all(data[:10]!='0x'+d.keccak256(b'seal()')[:4].hex()
                                     for _,_,data in actions), 'Unexpected configuration')
    return m, actions


class Reader:
    def __init__(self,node):
        self.node = node

    def call(self,method,params):
        require(method in ('eth_chainId','eth_getBlockByNumber','eth_getCode','eth_call'),'Read-only scope')
        return self.node.wire(method,params)


def include(node, tx):
    require(node.pending is None and int(tx['gas'],16)<=local['CAP'], 'Unresolved or oversized')
    node.pending = 'unresolved'
    h = node.mutate('eth_sendTransaction',[tx])
    node.pending = h
    deadline = time.monotonic()+20
    receipt = None
    while time.monotonic()<deadline:
        receipt = node.wire('eth_getTransactionReceipt',[h])
        if receipt is not None:
            break
        time.sleep(0.05)
    require(receipt and receipt['transactionHash']==h and receipt['status']=='0x1', 'Local inclusion failed')
    node.pending = None
    return receipt


def configure(node, graph, actions):
    gas = []
    for i,(name,target,data) in enumerate(actions,44):
        nonce = node.wire('eth_getTransactionCount',[SENDER,'latest'])
        require(int(nonce,16)==i, 'Lab nonce changed')
        tx = dict(to=target,data=data,value='0x0',gas=hex(local['CAP']))
        tx['from'] = SENDER
        estimate = int(node.wire('eth_estimateGas',[tx]),16)
        padded = (estimate*local['PADDING']+9999)//10000
        require(padded<=local['CAP'], 'Configuration exceeds budget')
        tx.update(nonce=nonce,gas=hex(padded),gasPrice=node.wire('eth_gasPrice'))
        require(node.wire('eth_call',[tx,'latest'])=='0x','Configuration simulation failed')
        receipt = include(node,tx)
        gas.append(dict(step=name,used=int(receipt['gasUsed'],16),limit=padded))
    return gas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('anvil','evidence','source-capsule','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args = parser.parse_args()
    require(d.sha(args.anvil.read_bytes())==ANVIL, 'Use the reviewed local node')
    txs, graph = saved_inputs(args.evidence)
    initial,_ = local['genesis']()
    m,actions = setup_sale(args.source_capsule,graph,int(initial['timestamp'],16)+86400)
    args.output.mkdir(exist_ok=False)
    with local['Node'](args.anvil,args.output/'node',initial) as node:
        for tx in txs:
            include(node,tx)
        gas = configure(node,graph,actions)
        results = []
        # 53 configured without an end, 54 after setting it, then separate
        # protocol pause at 55 to leave both target snapshots confirmed.
        for n in (53,54):
            h = node.wire('eth_getBlockByNumber',[hex(n),False])
            p = reader['template']()
            p.update(contracts={r:graph[r] for r in p['contracts']},governance=SENDER,bootstrap=SENDER,
                     genesis_hash=node.anchor,minimum_confirmations=1,content_uri=URI,
                     mint_paused=True,protocol_paused=False,manifest_review_hash=m['review_hash'],
                     sale_revision=1,helper_revision=8,mint_end_revision=int(n==54),
                     observed_block=dict(number=n,hash=h['hash'],timestamp=int(h['timestamp'],16)))
            node.guard()
            result = reader['observe'](p,m,args.source_capsule,Reader(node))
            require(result['interim_without_deadline']==(n==53) and result['final_head']['number']==55,
                    'Unexpected observation')
            results.append(result)
    summary = dict(schema=1,profile=d.FIXED_ARTWORK_BUILD_PROFILE,bootstrap_sha256=SETUP,
                   graph_sha256=GRAPH,anvil_sha256=ANVIL,fixture_sha256=d.sha(Path(__file__).read_bytes()),
                   reader_sha256=d.sha(Path(reader['__file__']).read_bytes()),
                   synthetic_team=20,allowlist_count=500,public_base=480,payers=2,
                   scope='PID-owned Anvil. Real unsealed sale getters and archived SeaDrop bytecode. Synthetic inputs, no platform checkout.',
                   local_configuration=gas,observations=results,public_transactions=0,sealing_calls=0,
                   production_approved=False)
    local['save'](args.output/'SALE.json',summary)
    print('V12 configured local sale readback:',[(r['anchor']['number'],r['getter_count']) for r in results])


if __name__=='__main__':
    main()
