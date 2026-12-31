"""One unchanged external model from activation to final payout. Simulated calls only."""
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'popl-integration'))
from bundle import admit, need, sources, sha
from joined import snapshot, browser, claim_config

root = Path(sys.argv.pop()).resolve(strict=True)
release = admit(root)
from frontend_api.service import Projection
from frontend_api.transactions import Transactions
import keeper, zzz_ops, indexer
sys.path[:0] = [str(HERE.parent/p) for p in ('v12-rights','v12-claims-delivery')]
from outages import independent, Books, number, trade_owner, batch, Aging, DAY, screen, RECEIPT, STAMP
from payments import COMPILER
from audit import merge, rights
from series import crosses, prices
from measure import digest
sources(root)


def model(compiler, name='RoyaltyFault'):
    need(sha(compiler)==COMPILER, 'Expected reviewed fixture compiler')
    file = HERE/(name+'.sol')
    spec = dict(language='Solidity', sources={file.name:dict(content=file.read_text('utf-8'))},
                settings=dict(evmVersion='cancun',outputSelection={'*':{'*':['evm.deployedBytecode.object']}}))
    run = subprocess.run([str(compiler.resolve()),'--standard-json'], input=json.dumps(spec).encode(),
                         capture_output=True, timeout=30, check=True)
    obj = json.loads(run.stdout)
    need(not obj.get('errors'), 'Mock compilation')
    return '0x'+obj['contracts'][file.name][name]['evm']['deployedBytecode']['object']


def read_all(s,coin):
    # No reader installed in the graph. Use only a temporary view on the final state.
    helper = '0x'+'fc'*20
    head = s.node.head()
    need(helper not in s.accounts and helper not in s.state and
         s.node.call('eth_getCode',helper,'latest')=='0x','Occupied reader address')
    overlay = {**s.state,helper:dict(code=s.reader)}
    selector = digest(b'read(address,address,uint256[20])')[:10]
    rows = []
    for offset in range(0,len(s.ids),20):
        ids = s.ids[offset:offset+20]
        need(len(ids)==20, 'Incomplete verification group')
        data = selector+''.join(f'{v:064x}' for v in [number(s.a['royalties']),coin,*ids])
        tx = dict(to=helper,data=data,gas=hex(24_000_000))
        raw = s.node.call('eth_call',tx,'latest',overlay)
        need(raw.startswith('0x') and len(raw)==2+64*20,'Malformed group')
        values = [int(raw[i:i+64],16) for i in range(2,len(raw),64)]
        for i in (0,-1):
            need(values[i]==s.one('royalties','claimable(uint256,address)',ids[i],coin),
                 'Grouped and direct claims differ')
        rows.extend(values)
    need(s.node.head()==head, 'Read anchor changed')
    return rows


class Combined(Books):
    def full_rights(self):
        # The independent storage oracle permits no changes to project runtimes.
        # Only the external mock has a code overlay. Keep its actual storage.
        external = self.a['currency_63']
        delta = dict(self.state)
        if external in delta:
            row = delta[external] = dict(delta[external])
            need(row.pop('code')==self.runtime, 'External model changed')
        return rights.check(merge(self.accounts,delta), self.ctx, self.active)


def preview(s, cfg, fees, ids, blocked):
    p = Projection(cfg, snapshot(s), clock=lambda:s.stamp)
    planner = Transactions(p,dict(schema=2,chain_id=p.chain,projection_sha256=p.identity,fee_policy=fees))
    app = dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,owner=s.other,
               configuration=p.identity,assets=cfg['assets'],nft=s.a['nft'],vault=s.a['vault'],access=s.a['access'],
               review=dict(claim=dict(target=s.a['claim_router'],identity=planner.config.identity,fees=fees)))
    selected = (0,1,64,65)
    price = {cfg['assets'][i]['address']:'1' for i in selected}
    payload = dict(p=app,items=[p.nft(str(i)) for i in ids],ids=list(map(str,ids)),prices=price,
                   options=dict(small=True))
    group = browser(root,payload)
    body = group['body']
    need(not group['missing'] and group['scanned']==2 and
         {int(r['token_id']) for r in body['claims']}==set(ids), 'Incomplete Claim all')
    plan = planner.plan_claims(body)
    result = browser(root, dict(payload,plan=plan))
    accepted, deferred = result['accepted'], result['deferred']
    fault = s.a['currency_63']
    need(all(r['asset'] in price for r in accepted) and
         len(accepted)+len(deferred)==len(body['claims']), 'Selection mismatch')
    if blocked:
        need(all(r['asset']!=fault for r in accepted) and
             any(r['asset']==fault for r in deferred), 'Restricted payout leaked')
        if not accepted:
            need(plan['next_batch'] is None and len(deferred)==2 and
                 all(r['asset']==fault for r in deferred), 'Healthy selection stranded')
            s.results['no_draft_remaining']=len(deferred)
            return False
    else:
        need(not deferred and sum(r['asset']==fault for r in accepted)==2,'Missing recovered rights')
    draft = plan['next_batch']
    tx = draft['transaction']
    units, before, totals = [], {}, {}
    for row in accepted:
        i = s.ids.index(int(row['token_id']))
        asset = number(row['asset'])
        royalty = row['royalty']
        amount = s.one('royalties' if royalty else 'rewards','claimable(uint256,address)',s.ids[i],asset)
        need(amount>0, 'Empty new claim')
        units.append(amount)
        before[asset] = s.cash(s.other,asset)
        totals[asset] = totals.get(asset,0)+amount
        if royalty and asset in s.assets.values():
            key = next(k for k in s.assets if s.assets[k]==asset)
            s.results['repayments'].append([key,i,str(amount)])
    need(tx['value']=='0x0' and tx['from']==s.other and tx['to']==s.a['claim_router'] and
         [int(x['simulated_raw']) for x in draft['claim_operations']]==units,'Changed payment')
    call = {k:tx[k] for k in ('from','to','data')}
    out,_ = s.step('verified browser selection',call,claim=True)
    need(out==[32,len(units),*units] and s.costs[-1]['padded']==int(draft['network_gas']['suggested_limit']),
         'Payout or gas mismatch')
    repeated,_ = s.step('repeat selection',call,claim=True)
    need(repeated==[32,len(units),*([0]*len(units))] and
         all(s.cash(s.other,k)==before[k]+v for k,v in totals.items()),'Repeat or missing transfer')
    s.results['claims'].append(dict(blocked=blocked,selected=len(body['claims']),paid=len(units),
           deferred=len(deferred),lp=sum(not x['royalty'] for x in accepted),
           trials=plan['planning']['trial_count'],repeat_nonzero=0))
    print('planned',s.results['claims'][-1],flush=True)
    return True


def check(s, runtime, prolonged):
    Aging.begin(s)
    s.events_private = []
    s.visited = set(s.current)
    s.assets = {i:number(s.a['currency_'+str(i)]) for i in (62,63)}
    s.results.update(receipts=[],repayments=[],recovery=[],release=release)
    s.runtime = runtime
    role, coin, owner, buyer = 'currency_63', s.assets[63], s.gov, s.other
    s.state[s.a[role]] = dict(code=runtime)
    need(s.cash('royalties',coin)==s.one(role,'totalSupply()')==RECEIPT and
         s.one(role,'failingReader()')==s.one(role,'blockedRecipient()')==0, 'Bad initial balances')
    cfg, fees = claim_config(s)
    s.advance(DAY)
    s.fault_on(63,True)
    s.receipt(63,1498,999)
    s.receipt(62,1501,999)
    s.entry(prolonged,125)
    s.advance(3*DAY)
    s.receipt(63,1501,999)
    s.entry(not prolonged,57)
    crosses(s)
    prices(s,s.spot())
    s.upkeep('harvest')
    need(s.active==1000 and s.one('royalties','eligibleCount(address)',coin)==999 and
         len(s.current)==2,'Incorrect activation or growth during outage')
    first, last = s.ids[0], s.ids[-1]
    if prolonged:
        first = next(n for n,v in zip(s.ids,rights._order(),strict=True) if v>>11==2)
        need(s.one('royalties','weightOf(uint256)',first)==3,'Missing Legendary weight')
    trade_owner(s,first,owner,buyer)
    s.step('restrict buyer',s.tx(owner,role,'restrict(address)',number(buyer)))
    s.recover(63,2999)
    s.receipt(63,1501,1000)
    s.sync(63,1501)
    s.receipt(62,3001,1000)
    s.sync(62,3001)
    need(s.one('royalties','claimable(uint256,address)',last,coin)==1,'Old receipt to entrant')
    s.reject('previous holder',batch(s,first,owner,[(coin,1)]),'Unauthorized')
    mixed = batch(s,first,buyer,[(0,0),(s.assets[62],1),(coin,1)])
    tr = s.trace(mixed)
    payouts = [row for row in tr['calls'] if row['to'] in (s.a['rewards'],s.a['royalties'])]
    need(len(payouts)==3 and payouts[2].get('error') and all(not row.get('error') and
         number(row['output'])>0 for row in payouts[:2]),'Missing successful inner payments')
    s.reject('LP and royalty followed by restriction',mixed,'Restricted')
    s.advance(3*DAY+1,False)
    before = s.group_now()
    need(preview(s,cfg,fees,[first,last],True),'No healthy subset')
    if prolonged:
        for day in range(4,12):
            s.advance(day*DAY,False)
            if not preview(s,cfg,fees,[first,last],True):
                break
        else:
            raise ValueError('Healthy entries failed to drain')
        need(sum(row['paid'] for row in s.results['claims'])+2==
             s.results['claims'][0]['selected'],'Missing healthy entries')
    need(s.cash(buyer,coin)==0 and s.cash('royalties',coin)==RECEIPT+4500,'Lost restricted units')
    s.advance(33*DAY,False)
    s.step('restore transfers',s.tx(owner,role,'restrict(address)',0))
    s.receipt(63,1500,1000)
    s.sync(63,1500)
    s.advance(33*DAY+1,False)
    need(preview(s,cfg,fees,[first,last],False),'No recovered subset')
    need(s.group_now()==before and s.legs_now()==s.current, 'Claim changed principal')
    trade_owner(s,first,buyer,owner)
    need(not s.one('royalties','claimable(uint256,address)',first,coin),'Returned NFT paid twice')
    for asset in [0]+[number(s.a['currency_'+str(i)]) for i in range(64)]:
        need(s.cash('royalties',asset)==s.one('royalties','liabilities(address)',asset)==
             s.one('royalties','accounted(address)',asset) and
             s.one('royalties','eligibleCount(address)',asset)==1000 and
             s.one('royalties','eligibleWeight(address)',asset)==1500 and
             not s.one('royalties','pending(address)',asset), 'Outstanding royalty discrepancy')
    for asset in s.legs:
        need(s.cash('rewards',asset)==s.one('rewards','liabilities(address)',asset),'LP funding')
    if prolonged:
        s.results.update(reader=digest(bytes.fromhex(s.reader[2:])),group_size=20,scalar_checks=200)
    s.results.update(oracle=[independent(s,i,read_all=read_all if prolonged else None) for i in s.assets],backed_currencies=65,
        external_code=digest(bytes.fromhex(runtime[2:])),scope='Synthetic ERC20 and simulated time. No production token.')
    sources(root)
    s.finish()


if __name__ == '__main__':
    parser = screen.parser()
    parser.add_argument('--compiler',required=True,type=Path)
    parser.add_argument('--prolonged',action='store_true')
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    code = model(args.compiler)
    reader = model(args.compiler,'TicketRead') if args.prolonged else None
    ctx, info, accounts, lab = screen.restart(args,args.output)
    with lab as node:
        lab_case = Combined(node,ctx,info,accounts,args.output)
        lab_case.reader = reader
        check(lab_case,code,args.prolonged)
