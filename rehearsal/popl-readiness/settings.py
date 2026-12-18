"""Paired writes through the actual guarded selectors on a private state overlay.

No deployment, signer, service, network endpoint, or mutation of the input book.
Only numeric lab values. A reversal is a new transaction, never a revision reset.
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-continuity'))
from access_matrix import inventory
from session import run, need, address, number, hash_rows, digest
from authority import CONFIGURE
from session import rights
from audit import merge
from timing import rebalance

proof, found = inventory(Path(sys.argv.pop()).resolve(strict=True))
with run() as s:
    g,v,pool,z = s.get,s.one,s.pool,s.legs[1]
    require = 'rebalance_confirmation'
    port = 'portfolio_policy'
    policy = 'protocol_policy'
    route = 'balancing_router'
    budget = 'migration_budget'
    converter = 'lp_converter'
    need(v('access','isSealed()') and not v('access','paused()') and s.residual,'Expected sealed fixture')
    methods = {(role,sig.split('(')[0]):sig for (_,sig),(role,tag,_,_) in found.items()}
    need(len(methods)==len(found),'Overloaded method')
    status = {}
    values = {}
    def call(role,name,*args,by=None):
        sig = methods[role,name]
        return s.tx(by or s.gov,role,sig,*args)

    def send(role,name,*args,by=None):
        return s.step(role+'.'+name,call(role,name,*args,by=by))[0]

    def review():
        return number(digest(('isolated review '+str(len(s.costs))).encode()))

    def pair(role,name,get,changed,*,prefix=(),reviewed=True):
        prior = list(get())
        after = list(changed(prior))
        need(prior!=after and len(prior)==len(after),'No distinct setting '+name)
        print(role,name,flush=True)
        for arg in (after,prior):
            send(role,name,*prefix,*arg,*([review()] if reviewed else []))
            need(list(get())==arg,'Readback '+name)
        status[role,name] = 'changed and restored'
        values[role+'.'+name] = dict(before=prior,changed=after,restored=prior)

    def scalar(role,name,read,alt,*,pool_arg=False,reviewed=True):
        prefix = (pool,) if pool_arg else ()
        getter = read+('(bytes32)' if pool_arg else '()')
        pair(role,name,lambda:[v(role,getter,*prefix)],lambda x:[alt(x[0])],
             prefix=prefix,reviewed=reviewed)

    def financial():
        main = g('vault','group(uint256)',s.bucket)
        balances = [[s.cash(k,asset) for k in ('fees','vault','rewards','royalties')] for asset in s.legs]
        legs = [[v('position_manager','getPositionLiquidity(uint256)',key),
                 v('position_manager','ownerOf(uint256)',key)] for key in (s.main,s.residual)]
        return hash_rows([main,balances,legs])

    before = financial()
    initial_fp = v(policy,'entryFingerprint()')
    get_policy = lambda key: g(policy,key+'()')[:-1]
    pair(policy,'setEntryPolicy',lambda:get_policy('entryPolicy'),
         lambda a:[a[0]+10**18,a[1]+10**18,a[2]-1])
    need(v(policy,'entryFingerprint()')!=initial_fp,'Stale approval would survive a restore')
    pair(policy,'setMaintenancePolicy',lambda:get_policy('maintenancePolicy'),lambda a:[a[0]-1])
    pair(policy,'setGasPolicy',lambda:get_policy('gasPolicy'),lambda a:[a[0]+1,a[1]+1,a[2]-1])
    scalar(policy,'setRoyaltyBalanceGas','royaltyBalanceGas',lambda x:x+1)
    pair(policy,'setEvolutionThresholds',lambda:get_policy('metadataPolicy'),lambda a:[x+10**18 for x in a])
    pair(policy,'setMintPrice',lambda:g(policy,'salePolicy()')[:1],lambda a:[a[0]+1])
    initial = g(policy,'salePolicy()')
    candidate = number(address(0xa01189))
    need(initial[2]==0 and initial[1]!=candidate,'Existing nomination')
    send(policy,'proposeMintRecipient',candidate,review())
    need(g(policy,'salePolicy()')[:3]==[initial[0],initial[1],candidate],'Nominee')
    send(policy,'proposeMintRecipient',0,review())
    need(g(policy,'salePolicy()')[:3]==initial[:3],'Cancellation')
    status[policy,'proposeMintRecipient']='proposed and cancelled'
    scalar('nft','setMintPaused','mintPaused',lambda x:1-x,reviewed=False)
    scalar(budget,'setCompoundInterval','compoundInterval',lambda x:x+60,pool_arg=True,reviewed=False)
    pair(budget,'setLossLimits',lambda:[v(budget,k+'LossBps()') for k in ('contribution','maintenance')],
         lambda a:[x-1 for x in a],reviewed=False)
    scalar('strategy','setAdditionalLossBps','additionalLossBps',lambda x:x-1)
    scalar('buyback','setMaximumTradeUSD','maxTradeUSD',lambda x:x+10**18)
    scalar('buyback','setOperatingTradeUSD','operatingTradeUSD',lambda x:x-1 if x else 1,reviewed=False)
    scalar(converter,'setConversionLossBps','conversionLossBps',lambda x:x-1,reviewed=False)
    scalar(converter,'setEnabled','enabled',lambda x:1-x,reviewed=False)
    pair(route,'configureSolver',lambda:[v(route,x+'()') for x in ('searchIterations','quoteGasLimit')],
         lambda a:[a[0]+1 if a[0]<12 else 11,a[1]-1 if a[1]>100000 else 100001])
    def venues():
        return [v(route,'executionPoolAt(uint256)',i) for i in range(v(route,'executionPoolCount()'))]
    initial = venues()
    for targets in ([] if initial else [pool],initial):
        send(route,'configureExecutionPools',64,review(),len(targets),*targets)
        need(targets==venues(),'Dynamic venue list')
    status[route,'configureExecutionPools']='changed and restored'
    # These are new append-only admissions, even with identical old settings.
    for coin in s.legs:
        asset = 'activation_assets'
        active = lambda role:v(role,'activePolicy(address)',coin)
        first = active(asset)
        settings = g(asset,'policies(bytes32)',first)
        for enabled in (0,1):
            new, = send(asset,'setAsset',coin,enabled,settings[2],review())
            now = g(asset,'policies(bytes32)',new)
            need(new!=first and active(asset)==new and now[:3]==[coin,enabled,settings[2]]
                 and g(asset,'policies(bytes32)',first)==settings,'Asset history')
        need(v(asset,'validateInput(address)',coin)==18,'Asset disabled')
        first = active('oracle')
        old = g('oracle','policy(bytes32)',first)
        bounds = g('oracle','priceBounds(address)',coin)[:2]
        for agreement in (old[11]-1 if old[11] else 1,old[11]):
            new, = send('oracle','setDualFeed',*old[:11],agreement,review())
            now = g('oracle','policy(bytes32)',new)
            need(new!=first and active('oracle')==new and now[:12]==[*old[:11],agreement] and
                 g('oracle','policy(bytes32)',first)==old and
                 g('oracle','priceBounds(address)',coin)[:2]==bounds,'Oracle history')
    status['activation_assets','setAsset']=status['oracle','setDualFeed']='both restored with new IDs'
    def config():
        return g('pools','accounting(bytes32)',pool)
    original = config()
    need(methods['pools','configureNative']==CONFIGURE,'Registry schema')
    send('pools','disablePool',pool,1,1)
    need(config()[5:7]==[0,0] and v('pools','contributionPool()')==0,'Stopped pool still enabled')
    changed = original[:]
    changed[7:] = [2500 if original[7]==5000 else 5000,original[8]+1,original[9]-1,original[10]-1,
                   original[11]+1,original[12]+1,original[13]-1]
    for next_pool in (changed,original):
        send('pools','configureNative',*next_pool)
        need(config()==next_pool and v('pools','contributionPool()')==pool,'Pool readback')
    values['pools.configureNative'] = dict(before=original[7:],changed=changed[7:],restored=original[7:])
    status['pools','disablePool']=status['pools','configureNative']='stopped, changed and restored'
    scalar(port,'setTriggerBps','thresholdBps',lambda x:x+1)
    pair(require,'configure',lambda:[v(require,'duration()'),v(require,'maxObservationGap()')],
         lambda a:[a[0]+60,a[1]])
    scalar('strategy','setRangeOrientation','rangeOrientation',lambda x:1-x,pool_arg=True,reviewed=False)
    need(before==financial(),'Configuration moved money')
    # Never enter a trade while independent confirmation is disabled. Prove
    # the interlock, then restore both before doing any keeper operation.
    adaptive = ('strategy','setKeeperRangePolicy',pool,1,500,1500,original[11],review())
    need(v(require,'requireReferenceExit()') and not v('strategy','activeKeeperRangePolicies()'),
         'Unexpected initial confirmation setting')
    s.reject('incompatible range control',call(*adaptive),'InvalidConfiguration')
    send(require,'setRequireReferenceExit',0,review())
    send(*adaptive)
    need(g('strategy','keeperRangePolicy(bytes32)',pool)[:4]==list(adaptive[3:7]),'Range control')
    s.reject('incompatible reference',call(require,'setRequireReferenceExit',1,review()),'InvalidConfiguration')
    send('strategy','setKeeperRangePolicy',pool,0,0,0,0,review())
    send(require,'setRequireReferenceExit',1,review())
    need(v(require,'requireReferenceExit()') and not v('strategy','activeKeeperRangePolicies()'),
         'Policy interlock not restored')
    status[require,'setRequireReferenceExit']=status['strategy','setKeeperRangePolicy']='interlock in both directions'
    need(not v(port,'configurationPending(uint256)',s.bucket) and v('access','keeperAuthorized(address)',
         number(s.gov)),'Unexpected geometry change or missing keeper grant')
    # A draft reviewed before change/restore must still fail, including if
    # every visible price, minimum and BPS setting is back at its old value.
    stale = s.tx(s.other,'activation_entry',
                 'executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)',
                 s.ids[999],pool,0,10**17,1,s.until,0,300,initial_fp,gas=32000000)
    s.reject('previous contribution policy',dict(stale,value=hex(10**17)),'InvalidState')
    # Compound only while in range and before any geometry revision.
    need(g('strategy','rebalanceCondition(uint256)',s.bucket)==[0,0],'Unexpected trigger')
    s.step('compound with restored settings',
           s.tx(s.gov,'compounder','compound(uint256,uint128,uint256)',s.bucket,1,s.until))
    need(g('vault','group(uint256)',s.bucket)[1]==s.main and
         v('liquidity','secondaryId(uint256)',s.main)==s.residual,'Compound moved LP')
    after_compound = financial()
    scalar(port,'setMode','enabled',lambda x:1-x,pool_arg=True)
    scalar(port,'configureMainAllocation','minimumMainBps',lambda x:x+1,pool_arg=True)
    scalar(port,'configureResidualGap','residualGapSpacings',lambda x:x+1,pool_arg=True)
    scalar(port,'configureResidualSide','residualSideBps',lambda x:x-1,pool_arg=True)
    need(after_compound==financial() and v(port,'configurationPending(uint256)',s.bucket),'Expected new geometry revision')
    s.step('harvest with pending geometry',s.tx(s.gov,'vault','collectFees(uint256,uint256)',s.bucket,s.until))
    need(v(require,'ready(uint256)',s.bucket) and g('strategy','rebalanceCondition(uint256)',s.bucket)[1],
         'Expected deliberate change after cooldown')
    s.step('apply restored geometry',rebalance(s))
    current = g('vault','group(uint256)',s.bucket)[1]
    secondary = v('liquidity','secondaryId(uint256)',current)
    need(current not in (0,s.main,s.residual) and not v(port,'configurationPending(uint256)',s.bucket) and
         all(v('position_manager','getPositionLiquidity(uint256)',pos)==0 for pos in (s.main,s.residual)) and
         not v(require,'ready(uint256)',s.bucket) and
         all(v('position_manager','ownerOf(uint256)',pos)==number(s.a['vault']) and
             v('position_manager','getPositionLiquidity(uint256)',pos)>0 for pos in (current,secondary) if pos),
         'Pending adjustment did not settle')
    s.reject('immediate repeat',rebalance(s),'InvalidState')
    held = rights.check(merge(s.accounts,s.state),s.ctx,999)
    need(held==rights.check(s.accounts,s.ctx,999),'Ownership, activation or share ledger changed')
    s.results.update(positions_after=1+bool(secondary),rights=held,proof=proof,restored=values,scope='Private paired settings on sealed projection. No launch settings.',
                     actions={role+'.'+name:value for (role,name),value in status.items()})
