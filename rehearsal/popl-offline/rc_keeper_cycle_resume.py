"""Only continue the final RC1 maintenance epoch. Unsigned local evidence."""

from argparse import ArgumentParser
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import sys
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]/'cache-popl-release-pub16/vault-rc1'
PARENT = LAB/'kcycle40a'
CHECKS = {
    'result.json':'c8039d6e8faccb009039dcd00547dd06d581233c0f22d8b6392c160444d0d60b',
    'unsigned.json':'f479577530fe580fe61416205cc974adb6266e0eb7e297c4322b0fbde3a58713',
    '5/done/manifest.json':'2e3e04183c3804fb972efc45dc202eaf3b8f28f4e38067e36246a888de4a8a0b',
    '5/done/journal.json':'94f554a7c7a3efff0c6a046bd7c655a43d183b06cdd3879f2383951317d112da',
}
GENESIS = '97b86c679521ca88a28d020366a17902e060ff2c2a2204f3250bac6f5fc0ef03'


def need(valid, reason):
    if not valid:
        raise ValueError(reason)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def run(out):
    def parent_files():
        return {p:sha(p) for p in PARENT.rglob('*') if p.is_file()}

    preserved = parent_files()
    need(all(preserved[PARENT/p] == pin for p,pin in CHECKS.items()), 'prior evidence')
    prior = json.loads((PARENT/'result.json').read_bytes())
    cycle = HERE/'rc_keeper_cycle.py'
    need(sha(cycle) == prior['script'] and prior['final_active_incidents'] == 3, 'prior cycle')
    ctx = runpy.run_path(str(cycle))
    load = ctx['checked']
    need(prior['helpers'] == ctx['PINS'], 'helper pins')
    setup = load('rc_kept.py')
    compare = load('rc_alert_reconcile.py')['compare']
    deliver = load('rc_alert_checks.py')['observe_delivery']
    decoded, write = ctx['decoded'], setup['write']
    capsule = setup['CAPSULE']
    loader = HERE/'vault_rc_review.py'
    need(sha(loader) == prior['loader'] and sha(capsule/'release/popl.json') == prior['manifest'], 'loader')
    runpy.run_path(str(loader))['load'](capsule)
    from keeper import alerts, monitor, recovery_bundle as backups, sidecar_recovery as side, v12_profile
    from zzz_ops.abi import calldata, keccak256
    from zzz_ops.rpc import RpcError

    cfgfile = PARENT/'unsigned.json'
    cfg = decoded(cfgfile)
    need(alerts._digest(v12_profile.source_hashes()) == prior['keeper_sources'], 'keeper release')
    genesis = LAB/'coldentry33d/private-genesis.json'
    need(sha(genesis) == GENESIS, 'genesis')
    roles = dict(cfg['contracts'], idle_compounding_budget=cfg['idle_compounding_budget'])
    codes = {adr:spec['code'] for adr,spec in decoded(genesis)['alloc'].items() if adr in roles.values()}
    package = PARENT/'5/done'
    stamp = decoded(package/'manifest.json')['created_at']
    restored = out/'restored'
    plan, plan_pin = backups.restore(package, CHECKS['5/done/manifest.json'], cfgfile, restored,
                                    max_age_seconds=3600, minimum_created_at=stamp, minimum_next_nonce=14,
                                    now=stamp+5)
    raw = restored/'keeper-state.json'
    need(sha(raw) == CHECKS['5/done/journal.json'] and sha(restored/'RESTORE_PLAN.json') == plan_pin,
         'wrong continuation')
    state = decoded(raw)
    anchor = state['receipt_anchor']
    need(state['confirmation_clear_v1']['7'] == dict(anchor, awaiting_healthy_read=True)
         and anchor['nonce']==13 and state['next_nonce']==14 and not state['confirmation_reset_v1']
         and state['pending'] is None and anchor['timestamp']+3617==stamp
         and plan['identity']['v12_identity'] == state['v12_identity'], 'wrong checkpoint')
    counts = Counter()

    def word(*values):
        return '0x'+''.join(format(n,'064x') for n in values)

    def number(data):
        return int.from_bytes(keccak256(bytes.fromhex(data[2:])), 'big')

    class Chain:
        # ABI replies model a still-triggered market and an old enough main.
        # Code is from the independently pinned full RC1 fixture.
        def __init__(self, now, fault):
            self.now, self.fault = now, fault
            self.number = anchor['number']+now-anchor['timestamp']
            self.data = {}
            self.seen = set()

            def put(role, sig, *values, args=()):
                self.data[roles[role], calldata(sig,*args)] = word(*values)

            def addr(role):
                return int(roles[role],16)

            s,h,b,v = 'strategy','rebalance_confirmation','idle_compounding_budget','vault'
            p,a,g = 'portfolio_policy','access','protocol_policy'
            for role in (s,h,b):
                put(role,'REBALANCE_CONFIRMATION_VERSION()',3)
            for role in (s,h,b,p,g):
                put(role,'access()',addr(a))
            for role in (h,p):
                put(role,'strategy()',addr(s))
            put(s,'rebalanceConfirmation()',addr(h))
            put(s,'portfolioPolicy()',addr(p))
            put(b,'vault()',addr(v))
            put(v,'migrationBudget()',addr(b))
            for tag,role in [('ZZZVault',v),('ZZZStrategy',s),('ZZZPoolRegistry','pools')]:
                put(a,'module(bytes32)',addr(role),args=('0x'+keccak256(tag.encode()).hex(),))
            put(a,'protocolPolicy()',addr(g))
            put(g,'PROTOCOL_POLICY_VERSION()',2)
            put(g,'maintenancePolicy()',500,1)
            put(g,'maintenanceFingerprint()',number(word(addr(g),500,1)))
            put(s,'MAINTENANCE_POLICY_VERSION()',3)
            put(b,'IDLE_COMPOUNDING_VERSION()',4)
            put(v,'ACCOUNTING_VERSION()',7)
            for method,val in [('duration',600),('maxObservationGap',300),('policyRevision',1),
                               ('reviewHash',22),('MAX_DURATION',604800),('requireReferenceExit',1),
                               ('referenceReviewHash',23)]:
                put(h,method+'()',val)
            put(p,'PORTFOLIO_VERSION()',2)
            put(p,'thresholdBps()',8500)
            put(p,'revision()',1)
            assets = (0,0x7abc,3000,60,0)
            pool = number(word(*assets))
            put(v,'group(uint256)',pool,987,0,0,0,12345,stamp-45000,1,args=(7,))
            put('pools','accounting(bytes32)',*assets,1,1,0,0,0,0,43200,0,0,args=(word(pool),))
            for method,val in [('minimumMainBps',6000),('maximumResidualBps',4000),('residualGapSpacings',1),
                               ('enabled',1),('geometryRevision',3),('residualSideBps',5000),
                               ('controlFingerprint',99)]:
                put(p,method+'(bytes32)',val,args=(word(pool),))
            put(p,'appliedRevision(uint256)',3,args=(987,))
            put(p,'configurationPending(uint256)',0,args=(7,))
            put(s,'rangeUpdatePending(uint256)',0,args=(7,))
            put(s,'needsRebalance(uint256)',1,args=(7,))
            put(h,'condition(uint256)',1,71,0,args=(7,))
            put(h,'marketSides(uint256)',1,1,args=(7,))
            record = (71,now-20,now-20,1) if fault=='foreign' else (0,0,0,0)
            put(h,'observations(uint256)',*record,args=(7,))
            put(h,'ready(uint256)',0,args=(7,))
            put(s,'rebalanceReady(uint256)',0,args=(7,))

        def eth_call(self, target, data):
            need(target == roles['strategy'] and data == calldata('rangeUpdatePending(uint256)',7), 'getter')
            counts['range_pending'] += 1
            return word(0)

        def call(self, method, params):
            counts[method] += 1
            if method == 'eth_getBlockByNumber':
                need(params[1] is False and params[0] in ('latest',hex(anchor['number']),hex(self.number)),
                     'unexpected block read')
                n = self.number if params[0]=='latest' else int(params[0],16)
                return dict(number=hex(n), hash=word(n), timestamp=hex(self.now-(self.number-n)))
            need(method in ('eth_call','eth_getCode') and
                 params[1] == dict(blockHash=word(self.number), requireCanonical=True), 'unexpected RPC')
            if method == 'eth_getCode':
                self.seen.add(params[0])
                return codes[params[0]]
            target,data = params[0]['to'],params[0]['data']
            if self.fault=='outage' and data==calldata('observations(uint256)',7):
                raise RpcError('Observation outage')
            return self.data[target,data]

    def start(name, at, fault=''):
        folder = out/name
        journal = folder/'state.json'
        if not folder.exists():
            folder.mkdir(mode=0o700)
            with journal.open('xb') as f:
                f.write(raw.read_bytes())
            journal.chmod(0o600)
        profile = dict(cfg,state_path=str(journal),lock_path=str(folder/'lock'),health_path=str(folder/'health'))
        keeper = monitor.Keeper(profile, rpc=Chain(at,fault))
        need(keeper._v12 and not keeper.live and not keeper.poll_pending(), 'unsigned empty state')
        return journal, keeper

    def due(keeper):
        result = keeper._confirmed_rebalance_due(7,'ordinary',keeper.rpc.now,force=True)
        need(not result and len(keeper.rpc.seen)==7, 'unexpected rebalance')

    with patch.object(time,'time',return_value=stamp+8):
        journal, stopped = start('restart',stamp+8,'outage')
        try:
            due(stopped)
        except RpcError as exc:
            need('Observation outage' in str(exc) and stopped.state == state
                 and sha(journal) == sha(raw), 'unhealthy status accepted')
        else:
            raise ValueError('missing refusal')
    # A distinct retained control branch models an unrecognized new observation.
    with patch.object(time,'time',return_value=stamp+9):
        _, foreign = start('foreign',stamp+9,'foreign')
        due(foreign)
        need(foreign._rebalance_reset_due==7 and foreign.state['confirmation_reset_v1']=={'7':True}
             and foreign.state['confirmation_clear_v1']['7']['awaiting_healthy_read'], 'foreign trusted')
    at = stamp+10
    with patch.object(time,'time',return_value=at):
        journal, keeper = start('restart',at)
        due(keeper)
        need(keeper._rebalance_reset_due is None and keeper._rebalance_observation_due == 7
             and keeper.rebalance_confirmation.last_observation['status']=='waiting_first_observation',
             'expected fresh observation')
        record = keeper.state['observed_adjustment_v3']['7']
        need(record['execute_after']==0 and record['observed_at']==record['last_checked_at']==at
             and record['next_check_at']==at+240, 'old schedule')
        expected = deepcopy(state)
        expected['confirmation_clear_v1']['7']['awaiting_healthy_read'] = False
        expected['observed_adjustment_v3'] = {'7':record}
        need(decoded(journal)==keeper.state==expected, 'unexpected financial change')
    with patch.object(time,'time',return_value=at+1):
        _, reopened = start('restart',at+1)
        need(reopened.state==expected, 'acknowledgment not durable')
    new_bundle = out/'new-backup'
    fresh, digest = backups.backup(cfgfile,new_bundle,working_directory=journal.parent,now=at+2)
    need(sha(new_bundle/'journal.json')==sha(journal) and digest==sha(new_bundle/'manifest.json')
         and fresh['identity']==plan['identity'], 'fresh backup')
    backups.verify(new_bundle,digest,cfgfile,minimum_created_at=at+2,minimum_next_nonce=14,
                   max_age_seconds=3600,now=at+3)

    # The earlier exercise intentionally retained no private receiver logs.
    # Reconstruct the synthetic incident set exactly from its pinned model.
    # New recovery events below assume independent healthy host observations.
    scope = alerts._digest(['rc1-recovery-synthetic',sha(cfgfile)])
    seq = prior['distinct_alerts']
    codes_open = ('pending_ambiguous','backup_stale','pending_prolonged')
    need(seq==33 and seq==prior['incident_events']*2-len(codes_open),'incident lineage')

    def make(n, kind, reason):
        return alerts._digest([1,scope,n,kind,reason])

    def observer(n, when, active, queue):
        obj = dict(schema=1, sequence=n, last_observed_at=when, scope_sha256=scope, pending=None,
                   v12_identity=state['v12_identity'], active=active, outbox=queue)
        return side._observer(alerts._json(obj), v12_identity=state['v12_identity'])

    active = {code:make(seq-2+i,'incident',code) for i,code in enumerate(codes_open)}
    before = observer(seq,stamp+2,active,[])
    events = [dict(schema=1,sequence=i,type='recovery',reason_code=reason,observed_at=at+4,
                   unsigned=True,readiness_approved=False,scope_sha256=scope,event_id=make(i,'recovery',reason))
              for i,reason in enumerate(sorted(active),seq+1)]
    ack = deliver(alerts,events)
    need(len(ack)==4 and ack[0]==ack[1],'retry changed')
    partial = observer(seq+3,at+4,{},events)
    deferred = compare(before,partial,dict(accepted_before=seq,accepted_through=seq+1,deliveries=ack[:1]))
    need(deferred['result']=='acknowledgement_uncommitted','premature release')
    after = observer(seq+3,at+5,{},[])
    complete = compare(before,after,dict(accepted_before=seq,accepted_through=seq+3,deliveries=ack))
    need(complete['result']=='records_match' and complete['exact_retries']==1 and complete['accepted']==3
         and complete['active']==complete['queued']==0, 'unresolved receiver')
    need(parent_files()==preserved and sha(raw)==CHECKS['5/done/journal.json'], 'retained evidence changed')
    need(all(Path(mod.__file__).resolve().is_relative_to(capsule) for name,mod in sys.modules.items()
             if name.split('.')[0] in ('keeper','zzz_ops')), 'unexpected source')
    write(out/'result.json',dict(script=sha(Path(__file__)), parent=prior['script'],
          parent_result=CHECKS['result.json'], prior_files_preserved=len(preserved),
          retained_journal=sha(raw), restored_byte_exact=True, new_backup_verified=True,
          genesis=GENESIS, manifest=prior['manifest'], keeper_sources=prior['keeper_sources'],
          nonce=14, spend_unchanged=True, no_pending=True, fresh_schedule_seconds=240,
          runtime_pins_checked=7, outage_preserved=True, foreign_requires_reset=True,
          healthy_empty_read_persisted=True, first_observation_required=True,
          final_alerts=complete, uncommitted_reply_held=True, attempts=len(ack), read_calls=dict(counts),
          production_approved=False, deployment=False, sealing=False, submitted_transactions=0,
          scope='Only the final retained RC1 backup. Synthetic canonical responses with real pinned code. '
                'Three prior incidents reconstructed from the pinned model. Three modeled recoveries assume '
                'healthy independent monitoring. Local receiver only. No live chain, signer, service, physical '
                'restart, host health or authorization proof.'))


if __name__ == '__main__':
    cli = ArgumentParser(allow_abbrev=False)
    cli.add_argument('--output', type=Path, required=True)
    target = cli.parse_args().output
    need(sys.flags.isolated and sys.dont_write_bytecode and target.absolute()==target.resolve() and
         target.resolve().parent==LAB and re.fullmatch('kcycle40b[a-z0-9-]*',target.name),'scratch only')
    target.mkdir(mode=0o700)
    with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
        run(target.resolve())
    print('RC1 final reset and three modeled alert recoveries checked.')
