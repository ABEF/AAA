"""Unsigned RC1 keeper observation restart. No network, signer, deployment or live state.

Run with python -I -B and a new private --output directory named
cache-popl-release-pub16/vault-rc1/interrupt36-confirm-<suffix>.
All addresses, bytecode, intents, receipts and market snapshots are synthetic.
"""
import argparse
import ast
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / 'cache-popl-release-pub16/vault-rc1'
PIN = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
SCHEDULE = 'observed_adjustment_v3'
RESET = 'confirmation_reset_v1'
CLEAR = 'confirmation_clear_v1'


def check(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, obj):
    with path.open('xb') as f:
        f.write((json.dumps(obj, indent=2, sort_keys=True)+'\n').encode())
    path.chmod(0o600)


def release():
    path = ROOT/'release/vault-rc1/popl.json'
    check(sha(path) == PIN, 'RC1 manifest')
    spec = json.loads(path.read_bytes())
    profile = ROOT/'keeper/v12_profile.py'
    check(sha(profile) == spec['service_sha256']['keeper/v12_profile.py'], 'RC1 profile')
    names = next(ast.literal_eval(n.value) for n in ast.parse(profile.read_bytes()).body
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'SOURCE_FILES')
    sources = {n: sha(ROOT/n) for n in names}
    digest = hashlib.sha256(json.dumps(sources, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    check(len(sources) == 38 and digest == spec['keeper_sha256'] and
          all(spec['service_sha256'][n] == s for n, s in sources.items()), 'RC1 keeper source closure')
    sys.path.insert(0, str(ROOT))
    return sources, digest


def run(out):
    sources, identity = release()
    from keeper import monitor, v12_profile
    from zzz_ops.abi import calldata, keccak256
    from zzz_ops.rpc import RpcError

    def word(*values):
        return '0x'+''.join(format(v, '064x') for v in values)

    def number(data):
        return int.from_bytes(keccak256(bytes.fromhex(data[2:])), 'big')

    def day(t):
        return datetime.fromtimestamp(t, timezone.utc).date().isoformat()

    # Epoch offset keeps all simulated header timestamps within the keeper's
    # standard clock bounds. All observed deltas below are in chain seconds.
    epoch = int(time.time()) - 420
    roles = (*v12_profile.ROLES, 'idle_compounding_budget')
    targets = {role: '0x'+format(i, '040x') for i, role in enumerate(roles, 4096)}
    codes = {a: '0x60'+format(i, '02x')+'00' for i, a in enumerate(targets.values(), 1)}
    contracts = {r: targets[r] for r in v12_profile.ROLES}
    cfg = dict(v12_profile.REQUIRED, chain_id=4663, confirmations=12, interval_seconds=240,
               sender='0x'+'91'*20, reviewed_for_live_use=False, contracts=contracts,
               code_hashes={r: word(number(codes[a])) for r, a in targets.items()},
               idle_compounding_budget=targets['idle_compounding_budget'], maintenance={'compound':False},
               submission_fee_profile=2, receipt_fee_policy='included')
    check(v12_profile.source_hashes() == sources, 'Loaded keeper differs')
    sample = 'rebalance_observation:7'
    reset = 'rebalance_reset:7'
    action = {8: (sample, 'observe(uint256)'), 9: (reset, 'resetObservation(uint256)')}
    inclusion = {8:301, 9:313}
    header = lambda height: word(10000+height)
    timestamp = lambda height: epoch+height-324

    def intent(nonce):
        key, method = action[nonce]
        return dict(key=key, nonce=nonce, day=day(timestamp(inclusion[nonce]-1)), hash=word(20000+nonce),
                    to=contracts['rebalance_confirmation'], data=calldata(method, 7), value=0,
                    fee_review=dict(schema=2, gas_limit=150000, max_fee_per_gas=100,
                                    maximum_cost_wei=15000000, l1_fee_allowance_wei=0,
                                    execution_fee_model='eip1559_zero_tip', receipt_fee_policy='included'))

    initial = dict(chain_id=4663, sender=cfg['sender'], contracts=contracts, accounting_model='shared-pools-v2',
                   accounting_version=7, fee_intake_version=1, execution_price_version=1,
                   bucket_cursor=1, last={}, spent={},
                   next_nonce=8, receipt_anchor=dict(number=300, hash=header(300), timestamp=timestamp(300), nonce=7),
                   pending=intent(8), adjustment_jitter_last_v3={'7':237}, confirmation_reset_v1={},
                   observed_adjustment_v3={'7':dict(identity=word(71), observed_at=epoch-300,
                       last_checked_at=epoch-60, next_check_at=epoch+180, execute_after=epoch-63)})

    class Chain:
        height = 312
        nonce = 8
        outage = True
        status_fault = False

        def eth_call(self, target, data):
            check(target == targets['strategy'] and data == calldata('rangeUpdatePending(uint256)', 7), 'Getter')
            return word(0)

        def market(self, seconds, record, ready):
            # Real RC1 status decoder, synthetic ABI return words. The prior
            # main has completed the 12-hour wait. Both sides agree throughout.
            self.height = 324+seconds
            self.replies = {}

            def put(role, sig, *values, args=()):
                self.replies[targets[role], calldata(sig, *args)] = word(*values)

            def addr(role):
                return int(targets[role], 16)

            s, h, v, b = 'strategy', 'rebalance_confirmation', 'vault', 'idle_compounding_budget'
            p, a, g = 'portfolio_policy', 'access', 'protocol_policy'
            for role in (s, h, b):
                put(role, 'REBALANCE_CONFIRMATION_VERSION()', 3)
            for role in (s, h, b, p, g):
                put(role, 'access()', addr(a))
            for role in (h, p):
                put(role, 'strategy()', addr(s))
            put(s, 'rebalanceConfirmation()', addr(h))
            put(s, 'portfolioPolicy()', addr(p))
            put(b, 'vault()', addr(v))
            put(v, 'migrationBudget()', addr(b))
            for tag, role in (('ZZZVault', v), ('ZZZStrategy', s), ('ZZZPoolRegistry', 'pools')):
                put(a, 'module(bytes32)', addr(role), args=('0x'+keccak256(tag.encode()).hex(),))
            put(a, 'protocolPolicy()', addr(g))
            put(g, 'PROTOCOL_POLICY_VERSION()', 2)
            put(g, 'maintenancePolicy()', 500, 1)
            put(g, 'maintenanceFingerprint()', number(word(addr(g), 500, 1)))
            put(s, 'MAINTENANCE_POLICY_VERSION()', 3)
            put(b, 'IDLE_COMPOUNDING_VERSION()', 4)
            put(v, 'ACCOUNTING_VERSION()', 7)
            for method, val in [('duration', 600), ('maxObservationGap', 300), ('policyRevision', 1),
                                ('reviewHash', 22), ('MAX_DURATION', 604800), ('requireReferenceExit', 1),
                                ('referenceReviewHash', 23)]:
                put(h, method+'()', val)
            put(p, 'PORTFOLIO_VERSION()', 2)
            put(p, 'thresholdBps()', 8500)
            put(p, 'revision()', 1)
            assets = (0, 0x7abc, 3000, 60, 0)
            pool = number(word(*assets))
            put(v, 'group(uint256)', pool, 987, 0, 0, 0, 12345, epoch-45000, 1, args=(7,))
            put('pools', 'accounting(bytes32)', *assets, 1, 1, 0, 0, 0, 0, 43200, 0, 0, args=(word(pool),))
            for method, val in [('minimumMainBps', 6000), ('maximumResidualBps', 4000), ('residualGapSpacings', 1),
                                ('enabled', 1), ('geometryRevision', 3), ('residualSideBps', 5000),
                                ('controlFingerprint', 99)]:
                put(p, method+'(bytes32)', val, args=(word(pool),))
            put(p, 'appliedRevision(uint256)', 3, args=(987,))
            put(p, 'configurationPending(uint256)', 0, args=(7,))
            put(s, 'rangeUpdatePending(uint256)', 0, args=(7,))
            put(s, 'needsRebalance(uint256)', 1, args=(7,))
            put(h, 'condition(uint256)', 1, 71, 0, args=(7,))
            put(h, 'marketSides(uint256)', 1, 1, args=(7,))
            put(h, 'observations(uint256)', *record, args=(7,))
            put(h, 'ready(uint256)', int(ready), args=(7,))
            put(s, 'rebalanceReady(uint256)', int(ready), args=(7,))

        def call(self, method, params):
            if method == 'eth_getBlockByNumber':
                height = self.height if params[0]=='latest' else int(params[0], 16)
                check(params[1] is False and 300 <= height <= self.height, 'Block read')
                return dict(number=hex(height), timestamp=hex(timestamp(height)),
                            hash=header(height), baseFeePerGas=hex(40))
            if method in ('eth_getCode', 'eth_call'):
                check(params[1] == dict(blockHash=header(self.height), requireCanonical=True), 'Canonical read')
                if method == 'eth_getCode':
                    return codes[params[0]]
                target, data = params[0]['to'], params[0]['data']
                if self.status_fault and data == calldata('observations(uint256)', 7):
                    raise RpcError('Synthetic observation read outage')
                return self.replies[target, data]
            txn, height = intent(self.nonce), inclusion[self.nonce]
            check(params == [txn['hash']], 'Wrong receipt hash')
            if method == 'eth_getTransactionReceipt' and self.outage:
                raise RpcError('Synthetic pending receipt timeout')
            fields = {'from':cfg['sender'], 'to':txn['to'], 'blockHash':header(height),
                      'blockNumber':hex(height), 'transactionIndex':'0x0', 'type':'0x2'}
            if method == 'eth_getTransactionByHash':
                return dict(fields, hash=txn['hash'], input=txn['data'], value='0x0', nonce=hex(self.nonce),
                            gas=hex(150000), chainId=hex(4663), maxFeePerGas=hex(100), maxPriorityFeePerGas='0x0')
            check(method == 'eth_getTransactionReceipt', 'Non-read request')
            return dict(fields, transactionHash=txn['hash'], status='0x1', effectiveGasPrice=hex(40),
                        gasUsed=hex(80000), logs=[])

    def branch(restart):
        folder = out/('reopened' if restart else 'retained')
        folder.mkdir(mode=0o700)
        journal = folder/'state.json'
        health = folder/'health.json'
        config = dict(cfg, state_path=str(journal), lock_path=str(folder/'lock'), health_path=str(health))
        rpc = Chain()
        write(journal, dict(deepcopy(initial), v12_identity=v12_profile.keeper_identity(config)))

        def open_keeper():
            loaded = monitor.Keeper(config, rpc=rpc)
            check(not loaded.live and loaded.state == json.loads(journal.read_bytes()), 'Reload')
            return loaded

        k = open_keeper()
        first = sha(journal)
        check(not k.run_cycle() and json.loads(health.read_bytes())['status']=='error' and
              first == sha(journal) and k._confirmation_recovery_interrupted == {7}, 'Receipt interruption')
        if restart:
            k = open_keeper()
        rpc.outage = False
        k.run_cycle()
        check(k.state['next_nonce']==9 and k.state['pending'] is None and
              k.state['last']=={sample:timestamp(301)} and not k.state[RESET] and
              k.state['spent']=={day(timestamp(301)):3200000} and
              k.state[SCHEDULE]==initial[SCHEDULE] and json.loads(journal.read_bytes())==k.state,
              'Observed receipt')
        check(k._confirmation_recovery_interrupted == (set() if restart else {7}), 'Deferred queue')
        comparison = dict(before=first, settled=sha(journal), deferred=bool(k._confirmation_recovery_interrupted))
        return comparison, k, rpc, journal, open_keeper

    control = branch(False)[0]
    resumed, k, rpc, journal, reopen = branch(True)
    check(resumed['before']==control['before'] and resumed['settled']==control['settled'], 'Restart mismatch')

    def check_due():
        return k._confirmed_rebalance_due(7, 'ordinary', timestamp(rpc.height), force=True)

    # Model a mature, still qualifying observation. Even a forced eligibility
    # read at this stage must discard the previous executable schedule.
    rpc.market(-12, (71, epoch-643, timestamp(301), 1), True)
    check(not check_due() and k.rebalance_confirmation.last_observation['ready'] and
          k._rebalance_reset_due==7 and k.state[RESET]=={'7':True} and not k.state[SCHEDULE],
          'First-seen safeguard')
    before_reset = sha(journal)
    k = reopen()
    check(not check_due() and k._rebalance_reset_due==7, 'Reset obligation lost')

    # Inject a previously saved reset intent as a separate fixture input.
    # No key, transaction construction or broadcast. The keeper must verify
    # the exact call, sender, nonce, fee, headers and inclusion depth.
    rpc.nonce, rpc.height = 9, 324
    k.state['pending'] = intent(9)
    k.save()
    k = reopen()
    k.run_cycle()
    expected_spend = {}
    for h in (301, 313):
        d = day(timestamp(h))
        expected_spend[d] = expected_spend.get(d, 0) + 3200000
    clear = dict(number=313, hash=header(313), timestamp=timestamp(313), nonce=9, awaiting_healthy_read=True)
    check(k.state[CLEAR]=={'7':clear} and not k.state[RESET] and not k.state[SCHEDULE] and
          k.state['pending'] is None and k.state['next_nonce']==10 and k.state['spent']==expected_spend and
          k.state['last']=={sample:timestamp(301), reset:timestamp(313)}, 'Reset receipt checkpoint')
    after_reset = sha(journal)
    k = reopen()
    rpc.market(0, (0, 0, 0, 0), False)
    rpc.status_fault = True
    try:
        check_due()
    except RpcError as exc:
        check('Synthetic observation read outage' in str(exc) and sha(journal)==after_reset and
              k.state[CLEAR]['7']['awaiting_healthy_read'], 'Failed read cleared barrier')
    else:
        raise ValueError('Missing post-reset outage')
    rpc.status_fault = False
    k = reopen()
    check(not check_due() and not k.state[CLEAR]['7']['awaiting_healthy_read'] and
          k._rebalance_observation_due==7 and k._rebalance_reset_due is None and
          k.rebalance_confirmation.last_observation['status']=='waiting_first_observation',
          'Healthy reset acknowledgment')
    fresh = k.state[SCHEDULE]['7']
    check(fresh['execute_after']==0 and fresh['observed_at']==epoch and fresh['last_checked_at']==epoch and
          fresh['next_check_at']==epoch+240 and fresh['identity']!=initial[SCHEDULE]['7']['identity'] and
          k.state['adjustment_jitter_last_v3']=={'7':237}, 'Stale timer reused')
    healthy = sha(journal)
    k = reopen()
    check(not k.state[CLEAR]['7']['awaiting_healthy_read'], 'Healthy read not persisted')

    # Independent status projections only. No observation is actually sent.
    # The final recorded sample is still fresh at 600s, then expires at 781s.
    statuses = []
    for seconds, expected in ((599,'confirming'), (600,'ready'), (781,'observation_stale')):
        rpc.market(1+seconds, (71, epoch+1, epoch+481, 1), expected=='ready')
        status = k.rebalance_confirmation.status(7)
        check(status['status']==expected and status['maximum_gap_seconds']==300 and
              status['duration_seconds']==600 and status['ready']==(expected=='ready'), 'Sample duration')
        statuses.append([seconds, expected])
    check(sha(journal)==healthy, 'Reads changed journal')
    # A new nonempty record before our next observe intent is foreign, even
    # after one successful empty read. It must not be used for execution.
    check(not check_due() and k._rebalance_reset_due==7 and k.state[RESET]=={'7':True} and
          not k.state[SCHEDULE] and k.state['spent']==expected_spend and k.state['next_nonce']==10 and
          reopen().state==k.state, 'Foreign observation accepted')
    for name, module in sys.modules.items():
        if name.split('.')[0] in ('keeper','zzz_ops'):
            file = Path(module.__file__).resolve()
            check(sources[file.relative_to(ROOT).as_posix()]==sha(file), 'Unreviewed source import')
    write(out/'result.json', dict(script=sha(Path(__file__)), manifest=PIN, keeper_sources=identity,
        source_count=len(sources), control=control, restarted=resumed, mature_first_seen_refused=True,
        pending_reset=before_reset, reset_checkpoint=after_reset, healthy_read=healthy, final=sha(journal),
        next_nonce=10, booked_wei=sum(expected_spend.values()), prior_timer_removed=True,
        outage_preserved_barrier=True, healthy_empty_read_persisted=True, check_seconds=240,
        execute_after=0, fresh_sample_due=True, status_seconds=statuses, foreign_sample_refused=True,
        production_approved=False, submitted_transactions=0,
        scope='Actual RC1 unsigned keeper. Synthetic identities, bytecode, intents, receipts and market snapshots. '
              'Status projections only after healthy read. No signer, reset log verification, chain execution, '
              'live provider, host restart or production qualification.'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    path = parser.parse_args().output
    check(sys.flags.isolated and sys.dont_write_bytecode and path.absolute() == path.resolve() and
          path.resolve().parent == LAB and re.fullmatch(r'interrupt36-confirm-[a-z0-9-]+', path.name),
          'Private lab only')
    path.mkdir(mode=0o700, parents=True)
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        run(path.resolve())
    print('RC1 observation restart and reset verified.')
