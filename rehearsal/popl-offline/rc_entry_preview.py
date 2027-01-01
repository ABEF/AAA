"""RC1 minimum contribution journeys through the actual unsigned JS and Python readers.

Only the owned local child mines empty blocks. Market, configuration and transaction
effects are synthetic. Use a new private output folder. No submission transport.
"""
import argparse
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TREE = '52a75211ac5e000f73863beab6af5e73ca55f669f467528273f2ede70e9532ba'
CHECK = HERE.parent/'popl-readiness/review.mjs'


def run(args):
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise ValueError('Use isolated Python with -I -B')
    root = args.capsule.resolve(strict=True)
    verify = runpy.run_path(str(ROOT/'rehearsal/popl-complete/rc1.py'))
    files, _, _, _ = verify['inventory'](root)
    if verify['C']['verify_tree'](root, files) != TREE:
        raise ValueError('Expected the published RC1 assembly')
    sys.path[:0] = [str(root), str(ROOT), str(HERE)]
    import keeper, indexer, frontend_api, zzz_ops
    from frontend_api.service import Projection
    from frontend_api.activation import ActivationTransactions, ActivationInputError
    from zzz_ops.errors import RemoteRPCError
    from zzz_ops import range_policy
    from rc_cold_entry import (Case, ColdNode, CAP, UNIT, SEED, ROLES, WALLET, OBSERVATIONS,
                               fingerprint, digest, read, need, number, addr as address, lab, record)
    from fixture import RPCError

    for module in (keeper, indexer, frontend_api, zzz_ops):
        need(Path(module.__file__).resolve().is_relative_to(root), 'Unexpected package')
    read(CHECK,'f36d7335eca3a01bd04f9d4c77c1e6f1723e3436bbe2eece0eca9d88a3c65077')

    class BlockNode(ColdNode):
        def step(self):
            prev = self.head()
            stamp = number(prev['timestamp'])+1
            self.reconstruct = True
            try:
                super(ColdNode, self).call('evm_setNextBlockTimestamp',stamp)
                super(ColdNode, self).call('evm_mine')
            finally:
                self.reconstruct = False
            head = self.head()
            need(head['parentHash']==prev['hash'] and not head['transactions'] and
                 number(head['timestamp'])==stamp,'Expected a new empty local block')
            return head

    seed=json.loads(read(args.fixture/'private-genesis.json',SEED))
    addresses=json.loads(read(args.roles,ROLES))[0]
    prior=json.loads(read(args.observations,OBSERVATIONS))
    need(prior['state']==SEED and prior['roles']==ROLES and prior['actor_fixture']==WALLET,'Prior')
    trader,=re.findall(r'vm.prank\(address\(uint160\((0x[0-9a-fA-F]+)\)\)\);\s+actor.moveTo',
                       read(args.fixture/'test/Maximum.t.sol',WALLET).decode('ascii'))
    args.output.mkdir(exist_ok=False)
    snapshot=args.output/'private-genesis.json'
    with snapshot.open('xb') as f:
        f.write(read(args.fixture/'private-genesis.json',SEED))

    local = BlockNode(args.anvil,snapshot,args.output/'node',lab.FINAL_TIME-1)
    with local:
        s = Case(local,addresses,seed,prior['observed'],address(number(trader)))
        results = journey(root,s,seed['alloc'],Projection,ActivationTransactions,ActivationInputError,
                          range_policy,RemoteRPCError,RPCError,need,number,digest,CAP,UNIT)
        need(local.head()==s.anchor and not local.reconstruct,'Chain state')
    need(local.child.poll() is not None, 'Unclosed node')
    record(args.output/'result.json',dict(tree= TREE,state=SEED,roles=ROLES,runtime_map=s.runtime_sha256,
        actions=results,projection_sha256=fingerprint(s.actions),budget=CAP,padding_percent=20,
        local_calls=local.calls,submitted_transactions=0,deployment=False,sealing=False,
        production_approved=False,scope='Synthetic state and prices, actual JS review and API logic. '
        'No HTTP server, browser DOM, signing, wallet wrapper or public fee proof.'))


def h(n):
    return '0x'+format(n,'064x')


def journey(root,s,accounts,Projection,ActivationTransactions,ActivationInputError,range_policy,
            RemoteRPCError,RPCError,need,number,digest,CAP,UNIT):
    node = s.node
    deployment = s.anchor

    def browser(payload):
        reply = subprocess.run(['node',str(CHECK),str(root)],input=json.dumps(payload).encode(),
                               capture_output=True,timeout=15,check=False)
        need(reply.returncode==0,'Website rejected review')
        return json.loads(reply.stdout)

    # The block pins the local environment, not the projected storage trie.
    class Snapshot:
        def __init__(self):
            self.head = node.head()
            need(self.head == s.anchor,'Anchor drift')
            self.state = s.state

        def call(self, method, params=None):
            need(self.head is not None and self.head == s.anchor and self.state is s.state,'Mixed fixture snapshots')
            if method=='eth_chainId':
                return number(node.call(method))
            if method=='eth_blockNumber':
                return self.head['number']
            if method=='eth_getBlockByNumber':
                need(params[0] in ('latest',self.head['number'],deployment['number']) and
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
                return hex(s.native(arg))
            need(method in ('eth_call','eth_estimateGas'),'Unexpected method')
            try:
                return s.request(method,arg)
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
               deployment_block_hash=deployment['hash'],rpc_urls=['http://127.0.0.1:1'],
               max_block_age_seconds=120,contracts={k:binding(k) for k in roles},assets=assets,
               accounting_version=7,fee_intake_version=1,protocol_policy_version=2,custody_version=5,
               royalty_reporting=dict(schema=5,converter=None),mint_integration_version=3,
               mint_artwork_profile=3,canonical_schema=12,execution_price_version=1)
    policy = dict(max_gas_limit='32000000',estimate_includes_all_fees=True,review_hash='0x'+'ab'*32,
                  max_gas_price_wei='2000000000',max_network_fee_wei='64000000000000000')
    pool = h(s.pool)
    r = range_policy.observe(lambda method,*args,count:[h(x)[2:] for x in
                              s.view('strategy',method,*[number(y) for y in args])],pool)
    tokens = []
    for asset in assets[:2]:
        coin = number(asset['address'])
        a = s.one('oracle','activePolicy(address)',coin)
        ordinal = next(i for i in range(s.one('oracle','policyCount()'))
                       if s.one('oracle','policyAt(uint256)',i)==a)
        w = s.view('oracle','policy(bytes32)',a)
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

    def view():
        p = Projection(cfg,Snapshot(),clock=lambda:number(s.anchor['timestamp']))
        api = ActivationTransactions(p,dict(config,projection_sha256=p.identity))
        app = dict(chain=p.chain,confirmations=1,maxAgeSeconds=120,owner=s.owner,configuration=p.identity,
                   assets=assets,nft=s.a['nft'],vault=s.a['vault'],access=s.a['access'],
                   review=dict(entry=dict(target=addr,identity=api.config.identity,fees=policy),
                               pool=pool,lossBps=300,fingerprint=fp))
        token = str(s.id)
        return api,dict(p=app,item=p.nft(token),id=token)

    def prepare(coin,amount,below=False):
        api,payload = view()
        payload.update(asset='0x'+format(coin,'040x'), decimal=f'{amount//UNIT}.{amount%UNIT:018d}')
        card = browser(payload)
        start = time.monotonic()
        try:
            draft = api.prepare(card['body'])
        except ActivationInputError as exc:
            if below and str(exc)=='Contribution is outside the original-source value limits':
                return
            raise
        need(not below, 'Below-minimum intent accepted')
        need(time.monotonic()-start <= 25, 'Local preview budget exceeded')
        need(draft['source']['amount_raw']==str(amount) and
             draft['provenance']['block_hash']==s.anchor['hash'],'Amount or anchor changed')
        need(browser(dict(payload,draft=draft))==card,'Review or card mutated')
        return draft,card

    def request(draft):
        tx = dict(draft['transaction'])
        need(number(tx.pop('chainId'))==4663 and tx['from']==s.owner,'Sender or chain')
        gas = draft['network_gas']
        estimate = number(s.request('eth_estimateGas',tx))
        limit = int(gas['suggested_limit'])
        need(estimate==int(gas['estimated_units']) and
             (estimate*120+99)//100<=limit<=CAP,'Gas mismatch')
        return dict(tx,gas=hex(limit)),dict(estimate=estimate,padded=limit)

    def portfolio():
        group = s.group()
        need(group[:2]==[s.pool,s.main] and group[5:]==s.initial[5:] and
             s.one('liquidity','secondaryId(uint256)',s.main)==s.residual,'Unexpected adjustment')
        result = []
        for n in (s.main,s.residual):
            need(s.one('position_manager','ownerOf(uint256)',n)==number(s.a['vault']),'Lost custody')
            result.append(s.one('position_manager','getPositionLiquidity(uint256)',n))
        return result

    def evaluate(grow):
        coin,usd = (s.zzz_token,5) if grow else (0,100)
        low,high = s.view('oracle','priceBounds(address)',coin)[:2]
        amount = (usd*UNIT**2+low-1)//low
        need((amount-1)*low//UNIT < usd*UNIT <= amount*low//UNIT,'Minimum boundary')
        if grow:
            s.prepare_growth()
            s.anchor = node.step()
        prepare(coin,amount-1,below=True)
        draft,card = prepare(coin,amount)
        output = dict(asset='ZZZ' if grow else 'ETH',minimum_usd=usd,amount_raw=str(amount),
                      one_unit_below_rejected=True)
        if grow:
            tx,gas = request(draft)
            need(draft['kind']=='approval_required' and draft['contribution'] is None and
                 tx==dict(s.tx(s.owner,'zzz','approve(address,uint256)',s.entry,amount),gas=tx['gas']),
                 'Approval differs from exact contribution')
            initial = (portfolio(),s.group(),s.zzz(s.owner))
            s.advance('approve',tx,True)
            s.anchor = node.step()
            need(initial==(portfolio(),s.group(),s.zzz(s.owner)) and s.allowance()==amount,
                 'Approval changed LP or balances')
            approved = draft['provenance']['block_hash']
            draft,again = prepare(coin,amount)
            need(again==card and draft['provenance']['block_hash']!=approved,'Stale approval review')
            output['approval'] = gas
        need(draft['kind']=='activation_transaction' and not draft['approval_steps'] and
             draft['execution_limit_bps']==300 and int(draft['source']['value_usd_18'])==amount*low//UNIT,
             'Entry review')
        tx,output['gas'] = request(draft)
        need(tx['to']==addr and number(tx['value'])==(0 if grow else amount),'Entry value')
        s.count(1000 if grow else 999)
        main,residual = portfolio()
        supply = s.one('vault','bucketTotalShares(uint256)',s.bucket)
        balance = s.native(s.owner),s.zzz(s.owner),s.allowance()
        s.advance('increase' if grow else 'activate',tx)
        s.anchor = node.step()
        s.count(1000)
        c = draft['contribution']
        shares = int(c['shares_added_raw'])
        added = int(c['lp_liquidity_added_raw'])
        need(added>=int(draft['minimum_liquidity_raw'])>0 and
             int(c['marginal_deployed_usd_18'])>=int(draft['minimum_deployed_usd_18'])>=
             amount*high//UNIT*97//100 and portfolio()==[main+added,residual],'LP deployment')
        need(s.native(s.owner)==balance[0]-(0 if grow else amount) and
             s.zzz(s.owner)==balance[1]-(amount if grow else 0) and
             s.allowance()==(0 if grow else balance[2]),'Net payment')
        current = browser(view()[1])
        need(s.one('vault','bucketTotalShares(uint256)',s.bucket)-supply==shares>0 and
             int(current['shares'])-int(card['shares'])==shares and
             int(current['value'])>int(card['value']) and current['stage']!='dormant' and
             (current['image']==card['image'])==(current['stage']==card['stage']),
             'Display after confirmation differs from actual shares or artwork')
        return dict(output,stage_before=card['stage'],stage_after=current['stage'],shares_added=str(shares),
                    main_liquidity_added=str(added),marginal_usd18=c['marginal_deployed_usd_18'],
                    residual_liquidity_unchanged=True,altered_value_and_calldata_rejected=True)

    return [evaluate(False),evaluate(True)]


if __name__=='__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('capsule','anvil','fixture','roles','observations','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    run(parser.parse_args())
