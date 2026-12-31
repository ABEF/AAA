"""Paired ordinary adjustments with distinct roles and real, synthetic-chain gas debits.

Uses only the digest-bound local V12 checkpoint on a new PID-checked Anvil.
No caller-supplied RPC, signer, deployment, sealing or operator configuration.
"""
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent/'v12-turnover'), str(HERE.parent/'v12-market-risk')]
from ordinary import (Market, prices, STAMP, DAY, SCHEDULE, SWAP, REOPENED, step_price,
                      _trader, screen, need, signed, number, regular, record, CONF)
from economics import TURNS, PIN, marks, show, usd, sub, add, equity, principal
from journey import request
from series import merge, selector, accounting

KEEPER = '0x'+format(0xa01100,'040x')
CONTROL = '0x'+format(0xa01101,'040x')
GAS_PRICE = 10**9
GROW = '0x6169e438'


class Paid(Market):
    def begin(self, node, ctx, folder, prefix):
        self.node, self.a, self.ids, self.folder = node, ctx['contracts'], ctx['ids'], folder
        self.state, self.series, self.receipts = {}, [], []
        self.stamp = prefix['stamp']
        self.until = self.stamp+300
        self.active = self.one('membership','totalEligible()')
        self.bucket = self.one('vault','bucketAt(uint256)',0)
        self.pool = self.group_now()[0]
        self.current = self.legs_now()
        self.legs = [0, number(self.a['zzz'])]
        self.scales = [10**self.one('oracle','tokenDecimals(address)',a) for a in self.legs]
        self.trader = _trader(self)
        # The synthetic feed setter and the external fixture actor have the
        # same immutable owner. Charge feed maintenance separately from trading.
        self.gov, self.other = self.trader, ctx['extra']['entrant']
        self.wallets = dict(trader=self.trader, keeper=KEEPER, entrant=self.other, governance=CONTROL)
        self.actors = dict(self.wallets, actor_contract=self.a['external_actor'],pool_manager=self.a['pool_manager'])
        need(len(set(self.wallets.values()))==4 and self.current==(8,9) and self.active==1000
             and self.one('access','governance()')==number(self.trader)
             and self.one('access','keeperAuthorized(address)',number(self.trader))
             and self.one('vault','bucketTotalShares(uint256)',self.bucket)==int(prefix['rights']['shares'])
             and self.stamp==STAMP+10*DAY, 'Original seed')
        for wallet in self.wallets.values():
            need(node.call('eth_getCode',wallet,'latest')=='0x','Expected lab EOA')
            node.call('anvil_impersonateAccount',wallet)
        self.allowed = {
            'grant':(self.trader,'access',selector('setKeeper(address,bool)')),
            'revoke':(self.trader,'access',selector('setKeeper(address,bool)')),
            'guardian':(self.trader,'access',selector('setGuardian(address,bool)')),
            'nominate':(self.trader,'access',selector('proposeGovernance(address)')),
            'accept':(CONTROL,'access',selector('acceptGovernance()')),
            'test trader allowance':(self.trader,'zzz',selector('approve(address,uint256)')),
            'market movement':(self.trader,'external_actor',selector('moveTo(uint160,uint256)')),
            'observe':(KEEPER,CONF,selector('observe(uint256)')),
            'replace':(KEEPER,'vault',selector('rebalance(uint256,uint128,uint256)')),
            'harvest':(KEEPER,'vault',selector('collectFees(uint256,uint256)')),
            'entry':(self.other,'activation_entry',GROW),
            'approve exact ZZZ':(self.other,'zzz',selector('approve(address,uint256)'))}
        for label,sig,args in [
                ('grant','setKeeper(address,bool)',[number(KEEPER),1]),
                ('revoke','setKeeper(address,bool)',[number(self.trader),0]),
                ('guardian','setGuardian(address,bool)',[number(self.trader),0]),
                ('nominate','proposeGovernance(address)',[number(CONTROL)]),
                ('accept','acceptGovernance()',[])]:
            self.step(label,self.tx(self.allowed[label][0],'access',sig,*args))
        for who in self.wallets.values():
            need(self.one('access','keeperAuthorized(address)',number(who))==int(who==KEEPER)
                 and self.one('access','canConfigure(address)',number(who))==int(who==CONTROL),
                 'Wallet permissions')
        need(not self.one('access','guardians(address)',number(self.trader)) and
             not self.one('access','guardians(address)',number(KEEPER)), 'Guardian')
        self.setup = self.receipts
        self.receipts = []

    def advance_to(self, stamp):
        need(stamp>self.stamp, 'Clock went backwards')
        self.node.call('evm_setNextBlockTimestamp',stamp)
        self.node.call('evm_mine')
        h = self.node.head()
        need(number(h['timestamp'])==stamp and not h['transactions'], 'Clock')
        self.stamp, self.until = stamp, stamp+300

    def step(self, label, tx):
        sender, target = tx['from'], tx['to']
        role, = [name for name, wallet in self.wallets.items() if wallet==sender]
        if label=='simulated round':
            need(sender==self.trader and target in {self.a[key+'_feed_'+letter] for key in ('eth','zzz')
                 for letter in ('a','b')} and tx['data'][:10]=='0xc5d227fb', 'Lab feed')
        else:
            actor, key, method = self.allowed[label]
            need(sender==actor and target==self.a[key] and tx['data'][:10]==method,'Unexpected call')
        need(not number(tx.get('value','0x0')) or label in ('entry','market movement'), 'Unexpected value')
        budget, factor = (32_000_000,120) if label=='entry' else (24_000_000,125)
        need(number(tx['gas'])==budget and self.node.child.poll() is None, 'Call envelope')
        tx = dict(tx,gasPrice=hex(GAS_PRICE))
        estimate = number(self.call('eth_estimateGas',tx))
        padded = (estimate*factor+99)//100
        need(21_000<=padded<=budget, 'Estimated cost '+label)
        tx['gas'] = hex(padded)
        self.call('eth_call',tx)
        balance = self.cash(sender,0)
        r = screen.lab.submit(self.node,tx,self.stamp+1)
        self.stamp += 1
        self.until = self.stamp+300
        h = self.node.head()
        used = number(r['gasUsed'])
        need(r['status']=='0x1' and h['hash']==r['blockHash'] and h['transactions']==[r['transactionHash']] and
             number(h['timestamp'])==self.stamp and r['from']==sender and r['to']==target and
             number(r['effectiveGasPrice'])==GAS_PRICE and 21000<=used<=padded,'Receipt '+label)
        paid = used*GAS_PRICE
        transfers = []
        for log in r['logs']:
            if log['address']==self.a['pool_manager'] and log['topics'][0]==SWAP:
                zero,one,spot,depth,tick,fee=accounting._words(log['data'])
                need(number(log['topics'][1])==self.pool,'Unexpected route')
                transfers.append(dict(delta=[str(signed(zero)),str(signed(one))],
                    spot_after_x96=str(spot),liquidity_after=str(depth),fee_ppm=fee))
        trade = int(transfers[0]['delta'][0]) if label=='market movement' else 0
        sent = number(tx.get('value','0x0')) if label=='entry' else 0
        need(self.cash(sender,0)==balance-paid+trade-sent, 'Unreconciled gas debit '+label)
        self.receipts.append(dict(action=label, role=role, timestamp=self.stamp, gas=used,
            padded=padded, estimate=estimate, swaps=transfers))
        if label=='observe':
            print('Observed', self.stamp-STAMP, estimate, padded, used, flush=True)
        return transfers

    def cut(self, old):
        row = self.point('measured cut')
        row['ids'] = list(row['ids'])
        for key in old.keys()-{'elapsed','keeper','trader','entrant'}:
            need(row[key]==old[key], 'Changed portfolio '+key)
        need(row['actor_contract']==['0','0'], 'Actor cash')
        return row

    def turn(self, prior, day, side, jitter, work):
        start = STAMP + day*DAY
        self.advance_to(start-30)
        prices(self,self.spot())
        before = self.cut(prior['move_before'])
        need(regular(self) and self.stamp-self.group_now()[6]>=43200 and 60<=jitter<=300, 'Timing')
        _, spot = step_price(self,side)
        prices(self,spot)
        moved = self.cut(prior['move_after'])
        identity = None
        for offset in (0,240,480,600):
            if offset:
                self.advance_to(start+offset-18)
                prices(self,self.spot())
            if offset==240:
                mid = prior['intervening']
                interim = self.cut(mid['before'])
                if work=='harvest':
                    self.step(work,self.tx(KEEPER,'vault','collectFees(uint256,uint256)',self.bucket,self.until))
                else:
                    tx, growth = request(self,999,work=='ZZZ',27 if work=='ETH' else 41)
                    need(growth==1,'Growth')
                    self.step('entry',tx)
                settled = self.cut(mid['after'])
            # The maturity branch calls needsRebalance. A 599s preflight
            # cannot price a 600s inclusion. Estimate at maturity, mine one
            # second later. The previously sampled state is already ready.
            self.advance_to(start+offset-int(offset!=600))
            if offset==600:
                need(self.one(CONF,'ready(uint256)',self.bucket)==1,'Maturity')
            need(self.get(CONF,'marketSides(uint256)',self.bucket)==[side,side] and
                 regular(self),'Market or policy')
            self.step('observe',self.tx(KEEPER,CONF,'observe(uint256)',self.bucket))
            sample = self.get(CONF,'observations(uint256)',self.bucket)
            identity = identity or sample[0]
            need(identity and sample==[identity,start,self.stamp,side] and
                 self.one(CONF,'ready(uint256)',self.bucket)==int(offset==600),'Sample')
        target = start+600+jitter
        self.advance_to(target-12)
        prices(self,self.spot())
        self.advance_to(target-1)
        need(regular(self) and self.one(CONF,'ready(uint256)',self.bucket) and
             self.get(CONF,'marketSides(uint256)',self.bucket)==[side,side], 'Stale adjustment')
        pre = self.cut(prior['before'])
        swaps = self.step('replace', self.tx(KEEPER,'vault','rebalance(uint256,uint128,uint256)',
                                            self.bucket,1,self.until))
        need(self.stamp==target and len(swaps)==1 and
             all(prior['swaps'][0][k]==v for k,v in swaps[0].items()), 'Swap execution')
        self.current = self.legs_now()
        post = self.cut(prior['after'])
        print('Matched day',day,len(self.receipts),flush=True)
        return before,moved,interim,settled,pre,post

def raw(row,key):
    return tuple(map(int,row[key]))


def spend(rows):
    costs = Counter()
    for r in rows:
        costs[r['role']] += r['gas']*GAS_PRICE
    return costs


def run(args):
    prior = screen.load(TURNS,PIN)
    prefix = screen.load(args.checkpoint,REOPENED)
    ctx, _, genesis, original = screen.state(args)
    accounts = merge(original,prefix['overlay'])
    for who in (CONTROL,KEEPER):
        need(who not in accounts,'Fixture collision')
        accounts[who]=dict(balance=hex(10**18),nonce=0,storage={},code='0x')
    args.output.mkdir(exist_ok=False)
    initial = args.output/'private-genesis.json'
    genesis.update(timestamp=hex(prefix['stamp']),baseFeePerGas='0x7',
                   alloc={k:dict(v,nonce=hex(v['nonce'])) for k,v in accounts.items()})
    record(initial,genesis)
    with screen.lab.Lab(args.anvil,initial,args.output/'node',prefix['stamp']) as node:
        s = Paid.__new__(Paid)
        s.begin(node,ctx,args.output,prefix)
        need([s.one(CONF,k+'()') for k in ('duration','maxObservationGap','requireReferenceExit')]==[600,300,1]
             and s.get('pools','accounting(bytes32)',s.pool)[11]==43200 and
             s.one('portfolio_policy','minimumMainBps(bytes32)',s.pool)==6000, 'Policy')
        prices0 = marks(prior['cycles'][0]['move_before'])
        start_cash = {role:(s.cash(w,0),s.cash(w,s.legs[1])) for role,w in s.wallets.items()}
        totals = dict.fromkeys(('market','interim_net','replacement','deposits','trader'),(0,0))
        reports = []
        last = 0
        for prev,scenario in zip(prior['cycles'],SCHEDULE,strict=True):
            day,side,jitter,work = scenario
            a,b,c,d,e,f = s.turn(prev,*scenario)
            if not last:origin=a
            period = s.receipts[last:]
            last = len(s.receipts)
            fees = spend(period)
            paid = sub(raw(prev['intervening']['before'],'entrant'),raw(prev['intervening']['after'],'entrant'))
            trade = sub(raw(prev['move_after'],'trader'),raw(prev['move_before'],'trader'))
            parts = dict(market=sub(equity(b),equity(a)), interim_net=sub(sub(equity(d),equity(c)),paid),
                         replacement=sub(equity(f),equity(e)), deposits=paid,trader=trade)
            totals = {k:add(v,parts[k]) for k,v in totals.items()}
            reports.append(dict(day=day,side=side,work=work,jitter=jitter,gas_wei=dict(fees),
                holder_change_usd=show(usd(sub(sub(equity(f),equity(a)),paid),prices0)),
                replacement_cost_bps=show(-10000*usd(parts['replacement'],marks(e))/usd(principal(e),marks(e)))))
        costs = spend(s.receipts)
        for role, wallet in s.wallets.items():
            delta = sub((s.cash(wallet,0),s.cash(wallet,s.legs[1])),start_cash[role])
            expected = totals['trader'] if role=='trader' else (
                sub((0,0),totals['deposits']) if role=='entrant' else (0,0))
            need(add(delta,(costs[role],0))==expected, 'Wallet delta '+role)
        totals['holder_net'] = sub(sub(equity(f),equity(origin)),totals['deposits'])
        need(totals['holder_net']==add(totals['market'],totals['interim_net'],totals['replacement']),
             'Holder continuity')
        feeds = sum(r['gas']*GAS_PRICE for r in s.receipts if r['action']=='simulated round')
        totals.update(trader_net=sub(totals['trader'],(costs['trader']-feeds,0)),
                      trader_wallet_net=sub(totals['trader'],(costs['trader'],0)),
                      keeper_net=(-costs['keeper'],0))
        costs_by_job = Counter()
        for row in s.receipts:costs_by_job[row['action']]+=row['gas']
        result = dict(operations=len(s.receipts), gas_by_job=dict(costs_by_job), synthetic_feed_wei=feeds,
                      gas_price_wei=GAS_PRICE,setup_gas_wei=dict(spend(s.setup)), periods=reports,
                      gas_wei=dict(costs),gas_usd={k:show(v*prices0[0]) for k,v in costs.items()},
                      initial_marks_usd18=origin['prices_lo'], calls=node.calls,
                      totals={k:dict(raw=list(map(str,v)),usd=show(usd(v,prices0))) for k,v in totals.items()})
        record(args.output/'receipts.json',dict(setup=s.setup,period=s.receipts))
        record(args.output/'summary.json',result)
        print('Reconciled',node.calls,flush=True)


if __name__ == '__main__':
    cli=screen.parser()
    cli.add_argument('--checkpoint',type=Path,required=True)
    run(cli.parse_args())
