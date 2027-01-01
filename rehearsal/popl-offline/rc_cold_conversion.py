"""Cold LP conversion and owner claims on one private RC1 Anvil child.

The only block mined is empty. State changes are read-only RPC overrides.
No contract deployment, transaction submission, signing or external provider.
"""
import argparse
import copy
import json
from pathlib import Path
import re

from rc_cold_entry import (Case, ColdNode, number, need, read, sha, addr, lab,
    fingerprint, data, project, words, record, keccak256, UNIT, ANVIL, SEED,
    ROLES, WALLET, OBSERVATIONS, GRAPH, BOUND_VAULT)

PRIOR = 'dfed064eb20a2be3a6f444da55ee0b810a6dd6dfd4b729a46489611f6296ae98'
ADD = 'addV4Route((address,address,(address,address,uint24,int24,address),address,address,bytes32,bytes32,bytes32,bytes32,bytes32))'
CONVERT = 'convertBatch(address,uint256[],bytes32,uint256,uint256)'
CLAIM = 'claim(uint256,address)'
HOLDER = addr(0xa51099)
DEADLINE = lab.FINAL_TIME+100


def hashed(buffer):
    return int.from_bytes(keccak256(buffer), 'big')


def packed(fields):
    return b''.join(v.to_bytes(32, 'big') for v in fields)


class Conversion(Case):
    def apply_one(self, tag, tx, budget=None):
        before = fingerprint(self.state)
        entry = dict(step=tag, before=before)
        if budget:
            cap, percent = budget
            tx['gas'] = hex(cap)
            estimate = number(self.request('eth_estimateGas', tx))
            padded = (estimate*(100+percent)+99)//100
            print(tag, estimate, padded, flush=True)
            need(21000 <= estimate <= padded <= cap, tag+' gas budget')
            tx['gas'] = hex(padded)
            entry.update(cap=cap, padding_percent=percent, estimate=estimate,
                         padded=padded, margin=cap-padded)
        result = self.request('eth_call', tx)
        value, = words(result)
        trace = self.trace(tx, False)
        need(not trace.get('error') and trace.get('output') == result, tag+' trace')
        diff = self.trace(tx, True)
        self.state = project(self.node, self.state, diff)
        need(self.node.head() == self.anchor, 'Anchor moved')
        self.actions.append(dict(**entry, request_sha256=fingerprint(tx),
            trace_gas=number(trace['gasUsed']), effects_sha256=fingerprint(diff),
            after=fingerprint(self.state)))
        return value

    def refuse(self, tag, tx, error):
        tx['gas'] = hex(12_000_000 if tx['data'].startswith(data(CLAIM)) else 24_000_000)
        trace = self.trace(tx, False)
        diff = self.trace(tx, True)
        sender = tx['from']
        need(trace.get('error') and trace.get('output') == data(error), tag+' cause')
        need(set(diff['post']) <= {sender} and set(diff['pre']) <= {sender}
             and set(diff['post'].get(sender, {})) <= {'nonce'}, tag+' rollback')
        self.actions.append(dict(step=tag, refused=error, request_sha256=fingerprint(tx),
                                 before=fingerprint(self.state), effects_sha256=fingerprint(diff)))
        self.clean()

    def register(self):
        need(self.one('access','keeperAuthorized(address)',number(self.gov)) == 1
             and self.one('lp_converter','conversionLossBps()') == 100, 'Keeper and loss cap')
        key = self.view('pools','accounting(bytes32)',self.pool)[:5]
        need(key[:2] == [0,self.zzz_token] and hashed(packed(key)) == self.pool, 'Pool key')

        def code(role):
            return hashed(bytes.fromhex(self.node.call('eth_getCode',self.a[role],'latest')[2:]))

        policy = [self.zzz_token,0,*key,number(self.a['pool_manager']),number(self.a['state_view']),
                  code('zzz'),hashed(b'ZZZ_NATIVE_ETH_V1'),code('pool_manager'),code('state_view'),
                  hashed(b'RC1 scratch route')]
        self.route = self.apply_one('lab route', self.tx(self.gov,'lp_converter',ADD,*policy))
        need(self.route == hashed(packed([hashed(b'ZZZ_TYPED_V4_ROUTE_V1'),4663,
             number(self.a['lp_v4_executor']),number(self.a['lp_converter']),*policy])), 'Route')
        self.advance('enable', self.tx(self.gov,'lp_converter','setEnabled(bool)',1))

    def clean(self):
        for src, dst in [('rewards','lp_converter'),('lp_converter','lp_v4_executor')]:
            need(not self.one('zzz','allowance(address,address)',number(self.a[src]),number(self.a[dst]))
                 and not self.zzz(self.a[dst]) and not self.native(self.a[dst]), 'Conversion residue')

    def book(self):
        personal = self.view('rewards','allocationTree(uint256)',self.bucket)
        shared = self.view('rewards','allocationTree(uint256)',0)
        need(personal[0] == self.one('vault','bucketTotalShares(uint256)',self.bucket)
             and shared[0] == 999, 'Allocation denominators')
        amounts = []
        reserves = []
        for j, (asset, balance) in enumerate([(0,self.native),(self.zzz_token,self.zzz)], 1):
            direct = self.one('rewards','directLiabilities(address)',asset)
            debt = self.one('rewards','liabilities(address)',asset)
            need(personal[j]+shared[j]+direct == debt == balance(self.a['rewards']), 'Reward backing')
            amounts.append((debt,direct,personal[j],shared[j]))
            reserves.append((self.one('fees','compoundBalance(uint256,address)',self.bucket,asset),
                             self.one('fees','buybackBalance(address)',asset),
                             self.one('fees','dust(uint256,address)',self.bucket,asset)))
            need(balance(self.a['fees']) == sum(reserves[-1]), 'Fee backing')
        return amounts, reserves

    def rights(self, ids):
        self.count(999)
        need(self.group() == self.initial and
             self.one('liquidity','secondaryId(uint256)',self.main) == self.residual, 'Changed principal')
        legs = []
        for leg in [self.main,self.residual]:
            need(self.one('position_manager','ownerOf(uint256)',leg)==number(self.a['vault']), 'Custody')
            legs.append(self.one('position_manager','getPositionLiquidity(uint256)',leg))
        token = self.one('royalty_rewards','assets(uint256)',1)
        need(token and all(legs), 'Rights fixture')
        holds = self.native(self.a['royalty_rewards'])
        # A zero caller matches the synthetic currency's unset failingReader.
        # Read as the actual ledger whose sampled balance backs these rights.
        token_hold = self.request('eth_call',{'to':addr(token),'gas':hex(200_000),
              'from':self.a['royalty_rewards'],
              'data':data('balanceOf(address)',number(self.a['royalty_rewards']))})
        words(token_hold)  # Ensure the read returned ABI data.
        accounts = [self.one('royalty_rewards','accounted(address)',x) for x in (0, token)]
        rows = [(self.one('vault','sharesOf(uint256)',i),
                 self.one('royalty_rewards','weightOf(uint256)',i),
                 self.one('royalty_rewards','claimable(uint256,address)',i,0),
                 self.one('royalty_rewards','claimable(uint256,address)',i,token)) for i in ids]
        return fingerprint([legs,holds,token,token_hold,accounts,rows])

    def components(self, i, asset):
        return self.view('rewards','claimableComponents(uint256,address)',i,asset)

    def floor(self, ids):
        amount = sum(sum(self.components(i,self.zzz_token)) for i in ids)
        quote = self.one('oracle','quote(address,address,uint256)',self.zzz_token,0,amount)
        need(amount and quote and self.one('lp_converter','conversionLossBps()') == 100, 'Price terms')
        return amount, (quote*99+99)//100

    def batch(self, ids, floor):
        need(ids == sorted(set(ids)) and 0 < len(ids) <= 32, 'Selection')
        return self.tx(self.gov,'rewards',CONVERT,self.zzz_token,160,self.route,floor,DEADLINE,len(ids),*ids)

    def convert(self, ids):
        amount, floor = self.floor(ids)
        old, reserves = self.book()
        rows = [(self.components(i,self.zzz_token), self.components(i,0)) for i in ids]
        out = self.apply_one(f'convert {len(ids)}',self.batch(ids,floor),(24_000_000,25))
        self.clean()
        new, after = self.book()
        need(out >= floor and reserves == after and new[1][0]+amount == old[1][0]
             and new[0] == (old[0][0]+out, old[0][1]+out,*old[0][2:]), 'Settlement')
        cumulative = paid = 0
        for i,(coin,eth) in zip(ids,rows):
            need(len(coin)==2 and all(coin) and self.components(i,self.zzz_token)==[0,0], 'Source debit')
            received = self.components(i,0)
            for n in range(2):
                cumulative += coin[n]
                end = cumulative*out//amount
                need(received[n] == eth[n]+end-paid, 'Cumulative ETH credit')
                paid = end
        need(paid == out and cumulative == amount, 'Whole-unit allocation')
        return dict(source=amount, minimum=floor, output=out, ids=len(ids))

    def transfer_claim(self, i, asset):
        index, balance, tag = (1,self.zzz,'raw ZZZ') if asset else (0,self.native,'ETH after conversion')
        sender = self.one('nft','ownerOf(uint256)',i)
        components = self.components(i,asset)
        amount = sum(components)
        old, reserves = self.book()
        self.advance('transfer '+tag, self.tx(addr(sender),'nft','transferFrom(address,address,uint256)',
                                              sender,number(HOLDER),i))
        need(sender != number(HOLDER) == self.one('nft','ownerOf(uint256)',i)
             and self.components(i,asset) == components and amount, 'Transferred rights')
        self.refuse('former owner '+tag, self.tx(addr(sender),'rewards',CLAIM,i,asset), 'Unauthorized()')
        before = balance(HOLDER)
        received = self.apply_one('claim '+tag,self.tx(HOLDER,'rewards',CLAIM,i,asset),(12_000_000,20))
        new, after = self.book()
        need(received == amount == balance(HOLDER)-before == old[index][0]-new[index][0]
             and old[1-index]==new[1-index] and after == reserves
             and self.components(i,asset) == [0,0], 'Claim settlement')
        return amount

    def exercise(self, prior):
        ids = sorted(self.one('nft','tokenAtOrdinal(uint256)',j) for j in (1,6,337,999))
        rights = self.rights(ids)
        self.register()
        price = self.spot()
        self.advance('trader approval', self.tx(self.trader,'zzz','approve(address,uint256)',
                     number(self.a['external_actor']),100000*UNIT),True)
        self.advance('adverse trade', self.tx(self.trader,'external_actor','moveTo(uint160,uint256)',
                     price*1001//1000,100000*UNIT))
        need(self.spot()==price*1001//1000, 'Adverse price')
        self.advance('harvest',self.tx(self.gov,'vault','collectFees(uint256,uint256)',self.bucket,DEADLINE))
        _, stale = self.floor(ids)
        need(stale == prior['stale minimum wei'], 'Original floor')
        old_batch = self.batch(ids,stale)
        self.refuse('adverse price',old_batch,'Slippage()')
        self.advance('return trade',self.tx(self.trader,'external_actor','moveTo(uint160,uint256)',
                     price*999//1000,8000*UNIT,value=8000*UNIT))
        need(self.spot()==price*999//1000, 'New price')
        self.advance('stop route',self.tx(self.gov,'lp_converter','setRouteEnabled(bytes32,bool)',self.route,0))
        self.refuse('disabled route',old_batch,'InvalidConfiguration()')
        need(HOLDER not in self.state and self.native(HOLDER)==0, 'Holder override')
        self.state[HOLDER] = dict(balance=hex(UNIT))
        raw = self.transfer_claim(ids[0],self.zzz_token)
        self.advance('restore route',self.tx(self.gov,'lp_converter','setRouteEnabled(bytes32,bool)',self.route,1))
        self.refuse('stale minimum after holder claim',old_batch,'Slippage()')
        keep = self.components(ids[0],0)
        branch = copy.deepcopy(self.state)
        short = self.convert(ids[1:])
        need(self.components(ids[0],0)==keep and self.components(ids[0],self.zzz_token)==[0,0], 'Skipped row')
        self.refuse('exhausted rows', self.batch(ids[1:],1), 'InvalidAmount()')
        paid = self.transfer_claim(ids[1],0)
        need(self.rights(ids)==rights, 'LP or royalty rights changed')
        need([raw,short['source'],short['minimum'],short['output'],paid] ==
             [prior[k] for k in ('source paid','input ZZZ','minimum wei','output wei','converted claim wei')],
             'Prior conversion mismatch')
        self.state = branch
        full = sorted(self.one('nft','tokenAtOrdinal(uint256)',j) for j in range(10,42))
        need(not set(full).intersection(ids), 'Overlapping branch')
        initial = self.rights(full)
        larger = self.convert(full)
        need(self.rights(full)==initial, 'Full branch rights changed')
        return dict(small=short,full=larger,stale_minimum=stale,source_paid=raw,paid_wei=paid)


def run(args):
    seed = json.loads(read(args.fixture/'private-genesis.json',SEED))
    roles = json.loads(read(args.roles,ROLES))[0]
    prior = json.loads(read(args.observations,OBSERVATIONS))
    check = json.loads(read(args.prior,PRIOR))
    need(prior['state']==check['state']==SEED and prior['roles']==check['roles']==ROLES
         and prior['actor_fixture']==WALLET, 'Fixture pins')
    trader, = re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                        read(args.fixture/'test/Maximum.t.sol',WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot = args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(read(args.fixture/'private-genesis.json',SEED))
    local = ColdNode(args.anvil,snapshot,args.output/'node',lab.FINAL_TIME-1)
    with local:
        case = Conversion(local,roles,seed,prior['observed'],addr(number(trader)))
        results = case.exercise({k:int(v) for k,v in check['observed'].items()})
        need(local.head()==case.anchor and not local.reconstruct, 'Chain state')
    need(local.child.poll() is not None, 'Unclosed node')
    record(args.output/'result.json',dict(observed=results,calls=local.calls,
           graph=GRAPH,seed=SEED,roles=ROLES,vault=BOUND_VAULT,anvil=ANVIL,
           prior=PRIOR,marks=OBSERVATIONS,script=sha(Path(__file__).read_bytes()),actions=case.actions,
           timestamp=lab.FINAL_TIME,anchor=case.anchor['hash'],runtime_map=case.runtime_sha256,
           submitted_transactions=0,deployment=False,sealing=False,production_approved=False,
           scope='Cold local Anvil estimates and padded calls. Synthetic two-leg 999-active RC1. '
           'Read overrides only, one test ETH holder funding. Independent 3 and 32 ID branches '
           'after stale four-ID refusal. Direct holder claims. No live market, provider, keeper '
           'gas-to-output economics, wallet wrapper or fee qualification.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('anvil','fixture','roles','observations','prior','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
