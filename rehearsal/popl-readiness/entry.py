"""Unsigned website and API against a pinned two-position projection. No broadcast."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, sources, need

branch = sys.argv.pop()
need(branch in ('native','token','market'),'Invalid test case')
root = Path(sys.argv.pop()).resolve(strict=True)
result = admit(root)
import keeper, indexer
from frontend_api.service import Projection
from frontend_api.activation import ActivationTransactions
from zzz_ops.errors import RemoteRPCError
from zzz_ops import range_policy
sys.path.insert(0,str(HERE.parent/'v12-continuity'))
from series import Sequence, screen, STAMP, number, accounting, project, hash_rows
from measure import digest
from fixture import RPCError


def h(n):
    return '0x'+format(n,'064x')


def browser(payload):
    reply = subprocess.run(['node',str(HERE/'review.mjs'),str(root)],input=json.dumps(payload).encode(),
                           capture_output=True,timeout=15,check=False)
    need(reply.returncode==0,reply.stderr.decode()[-900:])
    return json.loads(reply.stdout)


args = screen.parser().parse_args()
args.output.mkdir(exist_ok=False)
ctx,info,accounts,owned = screen.restart(args,args.output)
with owned as node:
    s = Sequence(node,ctx,info,accounts,args.output)
    s.stamp, s.active = STAMP, 999
    s.advance(1,False)
    # The block pins the local environment, not the projected storage trie.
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
            if method=='debug_traceCall':
                tx,block,opts = params
                need(block==dict(blockHash=self.head['hash'],requireCanonical=True) and
                     opts==dict(tracer='callTracer',timeout='5s',tracerConfig={'withLog':True}),
                     'Unexpected trace')
                return node.call(method,tx,'latest',dict(opts,stateOverrides=self.state))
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
    policy = dict(max_gas_limit='32000000',estimate_includes_all_fees=True,review_hash='0x'+'ab'*32,
                  max_gas_price_wei='2000000000',max_network_fee_wei='64000000000000000')
    pool = h(s.pool)
    r = range_policy.observe(lambda method,*args,count:[h(x)[2:] for x in
                              s.get('strategy',method,*[number(y) for y in args])],pool)
    tokens = []
    for asset in assets[:2]:
        coin = number(asset['address'])
        a = s.one('oracle','activePolicy(address)',coin)
        ordinal = next(i for i in range(s.one('oracle','policyCount()'))
                       if s.one('oracle','policyAt(uint256)',i)==a)
        w = s.get('oracle','policy(bytes32)',a)
        def src(n):
            return dict(source='0x'+format(w[n],'040x'),expectedCodeHash=h(w[n+1]),
                        independenceId=h(w[n+2]),maxAge=w[n+3],feedDecimals=w[n+4])
        tokens.append(dict(address=asset['address'],code_hash=asset['code_hash'],decimals=18,
                           price_policy=dict(policy_id=h(a),ordinal=ordinal,policy=dict(token=asset['address'],
                           primary=src(1),secondary=src(6),maxDeviationBps=w[11],assetDecimals=w[12],
                           reviewHash=h(w[13])))))
    entry_roles = ('pools oracle liquidity strategy fees membership migration entry activation_assets budget '
                   'balancing_router portfolio_policy lp_balance_math lp_position_executor protocol_policy '
                   'rebalance_confirmation contribution_pricing').split()
    config = dict(schema=2,routing_version=3,pricing_version=2,review_policy_version=2,lp_routing_version=3,
                  execution_price_version=1,portfolio_version=2,execution_quality_version=1,
                  maintenance_policy_version=3,rebalance_confirmation_version=3,range_policy_version=1,
                  range_policies=[dict(pool_id=pool,orientation=r['orientation'],keeper=r['keeper'])],
                  contracts={k:binding(k) for k in entry_roles},tokens=tokens,dependencies=[binding(k) for k in
                             ['pool_manager','position_manager','state_view','permit2']],
                  sources=[dict(pool_id=pool,source_asset=a['address'],asset_policy_id=h(
                      s.one('activation_assets','activePolicy(address)',number(a['address'])))) for a in assets[:2]],
                  sequencer=dict(address=zero,policy_id=h(0)),call_pins=[],storage_pins=[],fee_policy=policy)
    fp = h(s.one('protocol_policy','entryFingerprint()'))
    addr = s.a['activation_entry']

    def view(index,owner):
        p = Projection(cfg,Snapshot(),clock=lambda:s.stamp)
        api = ActivationTransactions(p,dict(config,projection_sha256=p.identity))
        app = dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,owner=owner,configuration=p.identity,
                   assets=assets,nft=s.a['nft'],vault=s.a['vault'],access=s.a['access'],
                   review=dict(entry=dict(target=addr,identity=api.config.identity,fees=policy),
                               pool=pool,lossBps=300,fingerprint=fp))
        token = str(s.ids[index])
        return api,dict(p=app,item=p.nft(token),id=token)

    def prepare(index,owner,coin,dollars):
        api,payload = view(index,owner)
        low = s.get('oracle','priceBounds(address)',coin)[0]
        amount = (dollars*10**36+low-1)//low
        payload.update(asset='0x'+format(coin,'040x'),decimal=f'{amount//10**18}.{amount%10**18:018d}')
        card = browser(payload)
        draft = api.prepare(card['body'])
        need(browser(dict(payload,draft=draft))==card,'Review or card mutated')
        print(node.calls,index,draft['kind'],draft['network_gas']['suggested_limit'],card['stage'])
        return draft,card

    def advance():
        s.advance(s.stamp-STAMP+1,False)

    def tx(d):
        out = dict(d['transaction'])
        need(number(out.pop('chainId'))==4663,'Wrong chain')
        return out

    def allowance(owner):
        return s.one('zzz','allowance(address,address)',number(owner),number(addr))

    def card(index,owner):
        return browser(view(index,owner)[1])

    def review(index,owner,coin,dollars):
        if coin and allowance(owner):
            s.step('clear fixture allowance',s.tx(owner,'zzz','approve(address,uint256)',number(addr),0))
            advance()
        draft,old = prepare(index,owner,coin,dollars)
        if coin:
            allowed = int(draft['source']['amount_raw'])
            need(draft['kind']=='approval_required' and tx(draft)==dict(
                to=s.a['zzz'],value='0x0',data=s.tx(owner,'zzz','approve(address,uint256)',
                number(addr),allowed)['data'],**{'from':owner}),'Approval mismatch')
            before = s.group_now()
            s.step('exact approval',tx(draft))
            advance()
            need(allowance(owner)==allowed and s.group_now()==before,'Approval changed LP')
            draft,unchanged = prepare(index,owner,coin,dollars)
            need(unchanged==old and int(draft['source']['amount_raw'])==allowed,'Approval changed intent')
        need(draft['kind']=='activation_transaction','Expected reviewed contribution')
        return draft,old

    observations = []
    def execute(index,owner,choice):
        draft,old = choice
        request = tx(draft)
        before = s.state
        earlier = s.legs_now()
        stats,tr,diff = screen.entry(node,request,before)
        need(stats['padded']==int(draft['network_gas']['suggested_limit']),'Review estimate mismatch')
        s.state = project(node,before,diff)
        proof = accounting.audit_entry(node,ctx,before,s.state,request,tr,s.ids[1],expected_legs=2)
        c = draft['contribution']
        for field,key in [('marginal_lp_usd','marginal_deployed_usd_18'),('net_usd','net_contribution_usd_18'),
                          ('issued_shares','shares_added_raw'),('added_liquidity','lp_liquidity_added_raw')]:
            need(proof[field]==c[key],field+' differs from preview')
        if not number(request['value']):
            need(not allowance(owner),'ZZZ still approved')
        advance()
        current = card(index,owner)
        need(int(current['shares'])-int(old['shares'])==int(proof['issued_shares'])>0 and
             int(current['value'])>int(old['value']) and current['stage']!='dormant' and
             (current['image']==old['image'])==(current['stage']==old['stage']) and
             earlier==s.legs_now()==(s.main,s.residual),'Wrong stage, amount, shares or positions')
        observations.append(dict(action=draft['action'],asset='ETH' if number(request['value']) else 'ZZZ',
                                 amount=draft['source']['amount_raw'],old=old['stage'],new=current['stage'],
                                 gas=stats,shares=proof['issued_shares'],deployed_usd_18=proof['marginal_lp_usd'],
                                 net_usd_18=proof['net_usd'],liquidity=proof['added_liquidity']))
        print('reconciled',index,current['stage'])

    sources(root)
    need(s.legs_now()==(s.main,s.residual) and s.residual,'Two legs required')
    if branch=='native':
        one = review(999,s.other,0,100)
        two = review(0,s.gov,s.legs[1],5)
        execute(0,s.gov,two)
        # Interleaved drafts must be recalculated, even if a stale minimum would still clear.
        fresh = review(999,s.other,0,100)
        need(fresh[0]['provenance']['block_hash']!=one[0]['provenance']['block_hash'],'Reused anchor')
        execute(999,s.other,fresh)
        # A sizable change now crosses the enhanced artwork boundary.
        execute(999,s.other,review(999,s.other,s.legs[1],1050))
    elif branch=='token':
        token = review(999,s.other,s.legs[1],100)
        initial = s.state
        s.step('transfer between review and activation',s.tx(s.other,'nft','transferFrom(address,address,uint256)',
                                                             number(s.other),number(s.gov),s.ids[999]))
        s.reject('previous owner',tx(token[0]),'Unauthorized')
        need(allowance(s.other)==int(token[0]['source']['amount_raw']),'Approval consumed on refusal')
        s.state = initial
        execute(999,s.other,token)
        execute(999,s.other,review(999,s.other,0,1000))
    else:
        from fixture import PLAN
        from series import prices,step_price
        # The supplied references remain at the old price during a genuine pool trade.
        old = review(0,s.gov,0,5)
        spot0 = s.get('state_view','getSlot0(bytes32)',s.pool)[0]
        _,spot = step_price(s,1)
        advance()
        need(spot!=spot0,'Missing price movement')
        s.reject('market diverged',tx(old[0]),'InvalidState','Slippage','InvalidPrice')
        # A smaller, independent market change with both feeds refreshed.
        s.state = {}
        advance()
        src = screen.load(Path('cache-q03-fullgraph-20261203/RECONSTRUCTION_PLAN_PRIVATE.json'),PLAN)
        trade, = [r for r in src['actions'] if r['number']==1367]
        target = spot0*9999//10000
        limit = 8000*10**18
        move = s.tx(trade['row']['submitted']['from'],'external_actor','moveTo(uint160,uint256)',target,limit)
        s.step('new price',dict(move,value=hex(limit)))
        need(s.get('state_view','getSlot0(bytes32)',s.pool)[0]==target,'Trade did not fill')
        prices(s,target)
        advance()
        new = review(0,s.gov,0,5)
        need(old[0]['minimum_liquidity_raw']!=new[0]['minimum_liquidity_raw'],'Stale liquidity')
        execute(0,s.gov,new)
        result.update(prices_x96=list(map(str,[spot0,spot,target])))
    result.update(branch=branch,requests=node.calls)
    sources(root)
    result.update(observations=observations,refusals=s.rejections,
                  scope='Unsigned website modules and API. Private Anvil projected execution with synthetic feeds and gas price.',
                  positions=2,assets=66,submission=False)
    (args.output/'result.json').write_bytes(screen.canonical(result))
