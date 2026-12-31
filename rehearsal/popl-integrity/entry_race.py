"""Unsigned website and API against a pinned two-position projection. No broadcast."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, sources, need

from joined import snapshot, claim_config
branch = sys.argv.pop()
need(branch in ('terms','overlap'), 'Expected terms or overlap')
root = Path(sys.argv.pop()).resolve(strict=True)
result = admit(root)
import keeper, indexer
from frontend_api.service import Projection
from frontend_api.activation import ActivationTransactions, ActivationInputError
from zzz_ops import range_policy
sys.path.insert(0,str(HERE.parent/'v12-continuity'))
from series import Sequence, screen, STAMP, number, accounting, project
from measure import digest


def h(n):
    return '0x'+format(n,'064x')


def browser(payload):
    reply = subprocess.run(['node',str(HERE.parent/'popl-readiness/review.mjs'),str(root)],input=json.dumps(payload).encode(),
                           capture_output=True,timeout=15,check=False)
    if reply.returncode!=0:
        messages = reply.stderr.decode(errors='replace').splitlines()
        reason = next((v for v in messages if v.startswith('Error: V12 read refused: ')), 'website review failed')
        raise ValueError(reason[:160])
    return json.loads(reply.stdout)


args = screen.parser().parse_args()
args.output.mkdir(exist_ok=False)
ctx,info,accounts,owned = screen.restart(args,args.output)
with owned as node:
    s = Sequence(node,ctx,info,accounts,args.output)
    s.stamp, s.active = STAMP, 999
    s.advance(1,False)

    cfg, _ = claim_config(s)
    assets = cfg['assets']
    zero = assets[0]['address']

    def Snapshot():
        snap = snapshot(s)
        original = snap.call
        def call(method, params=None):
            if method == 'debug_traceCall':
                tx,block,opts = params
                need(snap.state is s.state and block==dict(blockHash=snap.head['hash'],requireCanonical=True) and
                     opts==dict(tracer='callTracer',timeout='5s',tracerConfig={'withLog':True}),
                     'Unexpected trace')
                return node.call(method,tx,'latest',dict(opts,stateOverrides=s.state))
            return original(method,params)
        snap.call=call
        return snap

    def binding(role):
        addr = s.a[role]
        raw = s.state.get(addr,{}).get('code') or accounts[addr]['code']
        return dict(address=addr,code_hash=digest(bytes.fromhex(raw[2:])))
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
    addr = s.a['activation_entry']

    def view(index,owner):
        fp = h(s.one('protocol_policy','entryFingerprint()'))
        p = Projection(cfg,Snapshot(),clock=lambda:s.stamp)
        api = ActivationTransactions(p,dict(config,projection_sha256=p.identity))
        app = dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,owner=owner,configuration=p.identity,
                   assets=assets,nft=s.a['nft'],vault=s.a['vault'],access=s.a['access'],
                   review=dict(entry=dict(target=addr,identity=api.config.identity,fees=policy),
                               pool=pool,lossBps=300,fingerprint=fp))
        token = str(s.ids[index])
        return api,dict(p=app,item=p.nft(token),id=token)

    def prepare(index,owner,coin,dollars,stale_fp=None):
        api,payload = view(index,owner)
        low = s.get('oracle','priceBounds(address)',coin)[0]
        amount = (dollars*10**36+low-1)//low
        payload.update(asset='0x'+format(coin,'040x'),decimal=f'{amount//10**18}.{amount%10**18:018d}')
        card = browser(payload)
        draft = api.prepare(card['body'])
        need(browser(dict(payload,draft=draft))==card,'Review or card mutated')
        if stale_fp is not None:
            payload['p']['review']['fingerprint'] = h(stale_fp)
            try:
                browser(dict(payload,draft=draft))
            except ValueError as exc:
                need(str(exc)=='Error: V12 read refused: contribution policy','Unexpected website refusal: '+str(exc))
            else:
                raise AssertionError('Previous entry policy accepted')
            result.update(stale_browser_pin_refused=True)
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

    observations = []
    def execute(index,owner,choice):
        draft,old = choice
        request = tx(draft)
        before = s.state
        earlier = s.legs_now()
        funds,allowed = s.cash(owner,s.legs[1]),allowance(owner)
        stats,tr,diff = screen.entry(node,request,before)
        need(stats['padded']==int(draft['network_gas']['suggested_limit']),'Review estimate mismatch')
        s.state = project(node,before,diff)
        proof = accounting.audit_entry(node,ctx,before,s.state,request,tr,s.ids[1],expected_legs=2)
        c = draft['contribution']
        for field,key in [('marginal_lp_usd','marginal_deployed_usd_18'),('net_usd','net_contribution_usd_18'),
                          ('issued_shares','shares_added_raw'),('added_liquidity','lp_liquidity_added_raw')]:
            need(proof[field]==c[key],field+' differs from preview')
        if not number(request['value']):
            amount = int(draft['source']['amount_raw'])
            need(allowed-allowance(owner)==funds-s.cash(owner,s.legs[1])==amount,'Incorrect ZZZ debit')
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

    idx,owner = (999,s.other) if branch=='terms' else (0,s.gov)
    coin = s.legs[1]
    approvals = []
    def exact(dollars):
        earlier = allowance(owner)
        before = (s.group_now(),s.legs_now(),s.cash(owner,coin))
        d,original = prepare(idx,owner,coin,dollars)
        amount = int(d['source']['amount_raw'])
        need(0 < earlier < amount and d['kind']=='approval_required' and tx(d)==dict(
            to=s.a['zzz'],value='0x0',data=s.tx(owner,'zzz','approve(address,uint256)',
            number(addr),amount)['data'],**{'from':owner}),'Approval must set full exact input')
        s.step('exact approval',tx(d))
        advance()
        need(allowance(owner)==amount and before==(s.group_now(),s.legs_now(),s.cash(owner,coin)),
             'Approval changed positions or funds')
        choice = prepare(idx,owner,coin,dollars)
        need(choice[0]['kind']=='activation_transaction' and choice[1]==original and
             int(choice[0]['source']['amount_raw'])==amount,'Approval changed intent')
        approvals.append(dict(prior=str(earlier),approved=str(amount),stage=original['stage']))
        return choice

    def denied(current,request,reason):
        try:
            view(idx,current)[0].prepare(request['body'])
        except ActivationInputError as exc:
            need(str(exc)==reason,'Unexpected API error: '+str(exc))
        else:
            raise AssertionError('Expected API rejection: '+reason)

    if branch=='terms':
        low = s.get('oracle','priceBounds(address)',coin)[0]
        amount = (100*10**36+low-1)//low
        s.step('partial allowance',s.tx(owner,'zzz','approve(address,uint256)',number(addr),amount-1))
        advance()
        draft,intent = exact(100)
        need(allowance(owner)==amount and intent['stage']=='dormant','Wrong fixture')
        def transfer(src,dst):
            s.step('transfer',s.tx(src,'nft','transferFrom(address,address,uint256)',number(src),number(dst),s.ids[idx]))
            advance()
        transfer(owner,s.gov)
        s.reject('previous owner',tx(draft),'Unauthorized')
        denied(s.gov,intent,'Only the current NFT owner can contribute')
        transfer(s.gov,owner)
        a,g,m,revision = s.get('protocol_policy','entryPolicy()')
        fp0 = s.one('protocol_policy','entryFingerprint()')
        def terms(value,review):
            s.step('entry policy',s.tx(s.gov,'protocol_policy','setEntryPolicy(uint128,uint128,uint16,bytes32)',
                                       value,g,m,review))
            advance()
        terms(a+10**18,123)
        s.reject('minimum changed',tx(draft),'InvalidState')
        denied(owner,intent,'Contribution is outside the original-source value limits')
        terms(a,124)
        need(tuple(s.get('protocol_policy','entryPolicy()'))==(a,g,m,revision+2) and
             s.one('protocol_policy','entryFingerprint()')!=fp0 and allowance(owner)==amount,'Stale revision')
        s.reject('terms restored with new revision',tx(draft),'InvalidState')
        fresh = prepare(idx,owner,coin,100,stale_fp=fp0)
        need(fresh[0]['kind']=='activation_transaction' and fresh[1]==intent and
             tx(fresh[0])['data']!=tx(draft)['data'],'Failed to refresh reviewed transaction')
        execute(idx,owner,fresh)
        need(not allowance(owner),'Activation approval left over')
    else:
        s.step('tiny prior allowance',s.tx(owner,'zzz','approve(address,uint256)',number(addr),1))
        advance()
        eight = exact(8)
        five = prepare(idx,owner,coin,5)
        need(five[0]['kind']=='activation_transaction','Sufficient approval not used')
        execute(idx,owner,five)
        stale = tx(eight[0])
        rev,diff = s.trace(stale),s.trace(stale,True)
        amount8 = int(eight[0]['source']['amount_raw'])
        debit = s.tx(addr,'zzz','transferFrom(address,address,uint256)',number(owner),number(addr),amount8)
        need(rev.get('error') and any(c.get('to')==debit['to'] and c.get('error') and
             c.get('input')==debit['data'] and c.get('from')==addr for c in rev.get('calls',[])),
             'Missing exact stale debit refusal')
        need(set(diff['post']) <= {owner} and set(diff['pre']) <= {owner}
             and set(diff['post'].get(owner, {})) <= {'nonce'},'Stale debit persisted')
        s.rejections.append(['overlapping growth','transferFrom refused'])
        execute(idx,owner,exact(8))
        need(not allowance(owner),'Growth approval left over')
    result.update(branch=branch,requests=node.calls,approvals=approvals,initial_active=999,positions=2,assets=66,
                  observations=observations,refusals=s.rejections,submission=False,
                  scope='Projected synthetic Anvil state, actual unsigned API and JS reviews. No wallet, provider fee or finality proof.')
    sources(root)
    (args.output/'result.json').write_bytes(screen.canonical(result))
