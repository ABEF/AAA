"""One release, exact guarded positions, actual calls through an immutable lab overlay.

Only in-process projections over the private three-year state. The local header
pins the block environment, not the override trie. No public finality/fee claim.
"""
from pathlib import Path
import json
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from bundle import HERE, admit, sources, need, sha


def snapshot(s):
    """Pin the local header and the exact simulation overlay for one review."""
    from zzz_ops.errors import RemoteRPCError
    from fixture import RPCError, number
    node = s.node
    class Snapshot:
        def __init__(self):
            self.head = node.head()
            self.state = s.state

        def call(self, method, params=None):
            need(self.state is s.state,'Mixed fixture snapshots')
            if method=='eth_chainId':
                return number(node.call(method))
            if method=='eth_blockNumber':
                return self.head['number']
            if method=='eth_getBlockByNumber':
                need(params[0] in ('latest',self.head['number'],s.head['number']) and
                     params[1] is False,'Unexpected anchor')
                return node.call(method,*params)
            if method=='eth_getBlockByHash':
                need(params==[self.head['hash'],False] and node.head()==self.head,'Gas anchor mismatch')
                return self.head.copy()
            if method=='eth_gasPrice':
                return hex(1_000_000_000)  # synthetic network cost only
            arg, block = params
            need(block==dict(blockHash=self.head['hash'],requireCanonical=True),'Unpinned read')
            if method=='eth_getCode':
                return self.state.get(arg,{}).get('code') or node.call(method,arg,'latest')
            if method=='eth_getBalance':
                return hex(s.cash(arg,0))
            need(method in ('eth_call','eth_estimateGas'),'Unexpected method')
            try:
                return s.call(method,arg)
            except RPCError as err:
                raise RemoteRPCError(method,err.args[1]) from None

    return Snapshot()


def claim_config(s):
    from measure import digest
    accounts = s.accounts
    zero = '0x'+'0'*40
    roles = ('access nft vault rewards royalties claim_router handoff vault_canonical principal_exit '
             'pools liquidity strategy budget portfolio_policy rebalance_confirmation balancing_router '
             'lp_balance_math lp_position_executor pool_manager state_view position_manager permit2 '
             'protocol_policy rewards_canonical seadrop_mint seadrop').split()
    def binding(role):
        addr = s.a[role]
        raw = s.state.get(addr,{}).get('code') or accounts[addr]['code']
        return dict(address=addr,code_hash=digest(bytes.fromhex(raw[2:])))
    assets = [dict(address=zero,code_hash=None,decimals=18,symbol='ETH'),
              dict(**binding('zzz'),decimals=18,symbol='ZZZ')]
    for i in range(64):
        assets.append(dict(**binding('currency_'+str(i)),decimals=6,symbol='T'+str(i)))
    cfg = dict(schema=2,chain_id=4663,confirmations=1,deployment_block=1,
               deployment_block_hash=s.head['hash'],rpc_urls=['http://127.0.0.1:1'],
               max_block_age_seconds=120,contracts={k:binding(k) for k in roles},assets=assets,
               accounting_version=7,fee_intake_version=1,protocol_policy_version=2,custody_version=5,
               royalty_reporting=dict(schema=5,converter=None),mint_integration_version=3,
               mint_artwork_profile=3,canonical_schema=12,execution_price_version=1)
    policy = dict(max_gas_limit='12000000',estimate_includes_all_fees=True,review_hash='0x'+'ab'*32,
                  max_gas_price_wei='2000000000',max_network_fee_wei='24000000000000000')
    return cfg, policy


def browser(root, payload):
    res = subprocess.run(['node','--disable-warning=MODULE_TYPELESS_PACKAGE_JSON',str(HERE/'browser.mjs'),str(root)],timeout=15,check=True,
                         input=json.dumps(payload).encode(),stdout=subprocess.PIPE)
    return json.loads(res.stdout)

def run(root, state, compiler):
    result = admit(root)
    from frontend_api.service import Projection
    from frontend_api.transactions import Transactions
    from keeper import monitor, rebalance_confirmation
    from keeper.operation_review import review
    sys.path[:0] = [str(HERE.parent/p) for p in ('v12-cohorts','v12-ops-review','v12-claims-delivery')]
    from cohorts import Books, screen, STAMP, number, trade_owner, record, hash_rows
    from ledger import YEAR_THREE
    from measure import digest
    from graph import configuration
    cli = screen.parser()
    cli.add_argument('--remaining',type=Path,help='Resume from the two reviewed private payment envelopes')
    args = cli.parse_args(sys.argv[4:])
    args.output.mkdir(exist_ok=False)
    ctx, info, accounts, owned = screen.restart(args,args.output)
    snap = screen.load(state,YEAR_THREE)
    with owned as node:
        s = Books(node,ctx,info,accounts,args.output)
        s.start()
        s.advance(snap['stamp']-STAMP,False)
        s.state, s.active = snap['overlay'], 1000
        s.current = s.legs_now()
        s.events_private = []
        need(s.full_rights()==snap['rights'] and s.current==tuple(snap['positions'][-1]['ids']),
             'Restored rights or positions differ')
        result.update(prefix=YEAR_THREE)
        # No daemon startup. The ordinary decision must respect missing journal clocks.
        clock = SimpleNamespace(time=lambda:s.stamp, monotonic=time.monotonic)
        operator = configuration(ctx,info,s.gov,args.output)
        with patch.object(monitor,'time',clock), patch.object(rebalance_confirmation,'time',clock):
            view = review(operator,[s.bucket],rpc=snapshot(s),now=clock.time)
        checks = {x['operation']:x for x in view['operations']}
        print('review',view['ok'],[(k,v['state'],v['reasons']) for k,v in checks.items()])
        need(view['ok'] and view['scope']=='v12_read_only_no_journal' and
             not view['keeper_service_approved'] and view['journal']==dict(available=False,sha256=None),
             'Unexpected journal or service approval')
        legs = checks['harvest']['checks']['physical_custody']['value']['physical_legs']
        need(len(legs)==2 and {int(x['lp_token_id']) for x in legs}==set(s.current)
             and all(x['owner']==s.a['vault'] for x in legs),'Keeper custody mismatch')
        need(all(checks[k]['reasons']==['journal_unavailable'] for k in ('compound','harvest')),
             'No journal available')
        result.update(keeper_legs=len(legs), keeper_actions={k:v['state'] for k,v in checks.items()})
        trade_owner(s,s.ids[0],s.gov,s.other)
        ids = [str(s.ids[0]),str(s.ids[-1])]
        s.results['receipts']=[]
        s.assets = {i:number(s.a['currency_'+str(i)]) for i in (61,62,63)}
        for i,units in [(61,3000000000),(62,3000),(63,3000000000)]:
            s.receipt(i,units,1000)
            s.sync(i,units)
        token = s.a['currency_63']
        ledger = s.a['royalties']
        coin = number(token)
        balances = {a:s.cash(a,coin) for a in (s.gov,s.other,ledger)}
        need(balances[ledger]==s.one('royalties','liabilities(address)',coin),'Existing backing')
        # Only the external ERC20 transfer behaviour is varied. Preserve all cash and
        # six decimals in the replacement fixture, never change protocol runtimes.
        from payments import COMPILER
        need(sha(compiler)==COMPILER,'Different fixture compiler')
        src = (HERE.parent/'v12-claims-delivery/PaymentFixtures.sol').read_text('utf-8')
        src += '\ncontract Six is FlagTransfer { uint8 public constant decimals = 6; }\n'
        spec = dict(language='Solidity',sources={'Six.sol':dict(content=src)},settings=dict(
            evmVersion='cancun',outputSelection={'*':{'*':['evm.deployedBytecode.object']}}))
        out = subprocess.run([str(compiler),'--standard-json'],input=json.dumps(spec).encode(),
                             capture_output=True,timeout=30,check=True)
        runtime = '0x'+json.loads(out.stdout)['contracts']['Six.sol']['Six']['evm']['deployedBytecode']['object']
        word = lambda n: '0x'+format(n,'064x')
        slot = lambda a: digest(number(a).to_bytes(32,'big')+(2).to_bytes(32,'big'))
        s.state[token] = dict(code=runtime,stateDiff={word(0):word(0),word(1):word(0),
                              **{slot(a):word(n) for a,n in balances.items()}})
        need(all(n==s.cash(a,coin) for a,n in balances.items()),'Lost prior holdings')
        def freeze(flag):
            s.step('external transfer switch',s.tx(s.gov,'currency_63','fixtureMode(uint256,address)',flag,0))
        freeze(1)
        s.advance(s.stamp-STAMP+1,False)
        cfg, policy = claim_config(s)
        assets = cfg['assets']
        zero = assets[0]['address']
        def read_view(name):
            rpc = snapshot(s)
            p = Projection(cfg,rpc,clock=clock.time)
            planner = Transactions(p,dict(schema=2,chain_id=p.chain,projection_sha256=p.identity,fee_policy=policy))
            items = [p.nft(i) for i in ids]
            app = dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,owner=s.other,
                       configuration=p.identity,assets=assets,nft=s.a['nft'],vault=s.a['vault'],access=s.a['access'],
                       review=dict(claim=dict(target=s.a['claim_router'],identity=planner.config.identity,fees=policy)))
            view = dict(p=app,items=items,ids=ids,prices={zero:'2000',s.a['zzz']:'1',s.a['currency_61']:'1',
                       s.a['currency_62']:'1',token:'1'})
            record(args.output/('private-'+name+'.json'),view)
            print(name,'cards',node.calls)
            return planner,view
        if args.remaining:
            # Reconstruct the verified prefix offline by calldata only. Never
            # broadcast archived or expired drafts, even on a private chain.
            pins = ('20d8c500a9629989d42b630ca2afebab30b24c5c61056ea376ea7f786f395776',
                    'f45dc53f37388a755714d71b1707b8e8c2372601a0d8c57dc0e0089398fc4511')
            for i,pin in enumerate(pins):
                previous = screen.load(args.remaining/('private-batch'+str(i)+'.json'),pin)
                batch = previous['plan']['next_batch']
                tx = batch['transaction']
                units = [int(x['simulated_raw']) for x in batch['claim_operations']]
                call = {k:tx[k] for k in ('from','to','data')}
                value,_ = s.step('offline prefix',call,claim=True)
                need(value==[32,len(units),*units],'Prefix settlement mismatch')
                if i==0:
                    freeze(0)
                s.advance(s.stamp-STAMP+1,False)
            # Stress a stricter local fee ceiling. Never raise gas, padding or
            # fee limits to make the large selection fit.
            policy['max_network_fee_wei']='3800000000000000'
            result.update(prefix_drafts=pins, fee_cap_wei=policy['max_network_fee_wei'])
        planner,view=read_view('before')
        sources(root)
        def rights(view):
            return {(item['token_id'],row['asset'],kind=='royalties'):int(row['raw'])
                    for item in view['items'] for kind in ('lp','royalties')
                    for row in item['claimable'][kind]}

        def key(row):
            return (row['token_id'],row['asset'],row['royalty'])

        opening = rights(view)
        left = opening.copy()
        positions = [item['position'] for item in view['items']]
        report = []
        if args.remaining:
            need(hash_rows(sorted(opening.items()))=='448d1dc3435639f4aa0c0adc1d7c81a4a062b8ce1f0a7039b760b67a7588992a' and
                 sum(v>0 for v in opening.values())==61,'Remaining balances differ')
            need(not browser(root, view)['body']['claims'],'Missing prices must stay optional')
            wide=browser(root, dict(view,options=dict(unpriced=True)))
            need(wide['more'] and len(wide['body']['claims'])==32,'Selection bound')
        else:
            first = browser(root, view)
            need(first['missing']==0 and first['scanned']==2 and
                 ('T62','small','6') in map(tuple,first['held']) and
                 sum(x[1]=='unpriced' for x in first['held'])>0,'Missing dust or unknown price')
            both = dict(small=True,unpriced=True)
            wide = browser(root, dict(view,options=both))
            need(wide['more'] and len(wide['body']['claims'])==32,'Selection bound')
            need(len(first['body']['claims'])==9,'Mixed starting claims')
            cells = lambda rows: [v for row in rows for v in (int(row['token_id']),number(row['asset']),int(row['royalty']))]
            rows = first['body']['claims']
            s.reject('atomic transfer failure',s.tx(s.other,'claim_router','claimBatch((uint256,address,bool)[])',
                     32,len(rows),*cells(rows),gas=12000000),'Frozen')
        for step in range(5):
            name = 'batch'+str(step)
            payload = dict(view,options=dict(unpriced=True) if args.remaining else dict(small=step>0))
            group = browser(root, payload)
            body = group['body']
            if not body['claims']:
                need(step>1,'Expected a recovery pass')
                break
            plan = planner.plan_claims(body)
            payload['plan'] = plan
            record(args.output/('private-'+name+'.json'),payload)
            checked = browser(root, payload)
            pay = checked['accepted']
            print('planned',step,len(body['claims']),len(pay),node.calls,flush=True)
            need(pay and checked['body']==body and not group['missing'] and
                 all(x in body['claims'] for x in pay),'Unusable group')
            need(len(set(map(key,pay)))==len(pay),'Duplicate payout')
            if args.remaining:
                need(checked['gross'] is None and checked['net'] is None and
                     all(x['asset'] not in view['prices'] for x in pay),'Unpriced total')
            elif step==0:
                need(all(x['asset']!=token for x in pay) and
                     any(x['asset']==token for x in checked['deferred']) and
                     any(x['outcome']=='unresolved' for x in plan['planning']['attempts']),
                     'Failed transfer was not isolated')
            draft = plan['next_batch']
            tx = draft['transaction']
            need(tx['value']=='0x0' and tx['from']==s.other and tx['to']==s.a['claim_router'],
                 'Wrong payment envelope')
            call = {k:tx[k] for k in ('from','to','data')}
            totals = {}
            units = []
            for row in pay:
                due = left[key(row)]
                need(due>0,'Missing payment')
                units.append(due)
                left[key(row)] = 0
                asset = number(row['asset'])
                totals[asset] = totals.get(asset,0)+due
            wallet = {asset:s.cash(s.other,asset) for asset in totals}
            value,_ = s.step('approved payout',call,claim=True)
            cost = s.costs[-1]
            need(value==[32,len(pay),*units] and cost['padded']==int(draft['network_gas']['suggested_limit']),
                 'Wrong simulated amount or limit')
            repeat,_ = s.step('duplicate payout',call,claim=True)
            need(repeat==[32,len(pay),*([0]*len(pay))] and
                 all(s.cash(s.other,k)==wallet[k]+v for k,v in totals.items()),'Repeat or missing cash')
            paid_coins = {number(row['asset']) for row in pay if row['royalty'] and row['asset']!=zero}
            for asset in set(s.assets.values()) | paid_coins:
                need(s.cash(ledger,asset)==s.one('royalties','liabilities(address)',asset)==
                     s.one('royalties','accounted(address)',asset),'Lost backing')
            report.append(dict(selected=len(body['claims']),accepted=len(pay),trials=plan['planning']['trial_count'],
                               outcomes=[x['outcome'] for x in plan['planning']['attempts']],
                               repeated_nonzero=0,estimate=cost['estimate'],padded=cost['padded'],
                               paid_units={next(x['symbol'] for x in assets if number(x['address'])==k):
                                           str(v) for k,v in totals.items()}))
            if step==0 and not args.remaining:
                freeze(0)
            s.advance(s.stamp-STAMP+1,False)
            planner,view = read_view('after'+str(step))
            need(rights(view)==left and [item['position'] for item in view['items']]==positions and
                 s.current==s.legs_now(),'Incorrect remaining debt, LP or entitlement')
        else:
            raise ValueError('Unfinished plan')
        if args.remaining:
            need('over_budget' in report[0]['outcomes'] and report[0]['accepted']<32,'Expected a bounded split')
            need(not any(left.values()),'Outstanding wallet funds')
        priced = set(view['prices']) if not args.remaining else {a['address'] for a in assets}
        need(all((amt==0 if k[1] in priced else amt==opening[k]) for k,amt in left.items()),
             'Incorrect remaining currencies')
        need(all(left[(j,token,True)]==0 for j in ids) and
             s.one('nft','ownerOf(uint256)',int(ids[0]))==number(s.other),'Lost transferred rights')
        result.update(batches=report, refused_mixed_atomic=not args.remaining, priced_debt_remaining=0,
                      unpriced_entries_preserved=sum(amt>0 for amt in left.values()),
                      max_selection=len(wide['body']['claims']), remaining_sha256=hash_rows(sorted(left.items())),
                      calls=node.calls, cards=2, balances_per_snapshot=len(left))
        sources(root)
        record(args.output/'result.json',result)
        print('Reconciled',node.calls,flush=True)

if __name__=='__main__':
    run(*(Path(v).resolve(strict=True) for v in sys.argv[1:4]))