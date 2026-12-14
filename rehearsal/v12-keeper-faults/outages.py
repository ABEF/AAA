"""V12 unsigned fault rehearsal. Uses only synthetic blocks and new private temporary journals."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from keeper import monitor, v12_profile
from tests_python.test_keeper_v12_writer import make_release_config
from zzz_ops import state
from zzz_ops.abi import calldata, keccak256
from zzz_ops.rpc import RpcError


def check(ok, label):
    if not ok:
        raise AssertionError(label)


def word(i):
    return f'0x{i:064x}'


def day(stamp):
    return dt.datetime.fromtimestamp(stamp, dt.timezone.utc).date().isoformat()


class Model:
    """One block per second. Submit/sign/send methods are never available."""
    def __init__(self, path):
        self.cfg = make_release_config(path)
        self.file = Path(self.cfg['state_path'])
        self.health = Path(self.cfg['health_path'])
        self.now = int(dt.datetime(2026, 12, 14, 23, 59, tzinfo=dt.timezone.utc).timestamp())
        self.offline = False
        self.hidden = False
        self.header_reads = 0
        self.wrong_header = False
        self.calls = {}
        self.expected = {}
        self.receipts = 0

    def restart(self, init=False):
        self.k = monitor.Keeper(self.cfg, rpc=self, initialize_v12=init)
        check(not self.k.live, 'read-only only')
        if init:
            self.k.state['next_nonce'] = 0
            self.k.save()
        check(self.file.exists(), 'journal written')

    def seed(self, action, after, used, *, paid_revert=False, unknown=False):
        """Generate a fresh synthetic journal prefix with the real release writer."""
        k = self.k
        nonce = k.state['next_nonce']
        check(not k.state['pending'] and nonce == self.receipts, 'occupied slot or wrong nonce')
        until = self.now + 180
        target, data = {
            'harvest': ('vault', calldata('collectFees(uint256,uint256)', 7, until)),
            'rebalance': ('vault', calldata('rebalance(uint256,uint128,uint256)', 7, 1, until)),
            'compound': ('compounder', calldata('compound(uint256,uint128,uint256)', 7, 1, until)),
            'rebalance_observation': ('rebalance_confirmation', calldata('observe(uint256)', 7))
        }[action]
        self.included = self.now + after
        self.header_reads = 0
        gas, price = self.cfg['max_gas_limit'], self.cfg['max_gas_price_wei']
        maximum = gas * price
        check(maximum == self.cfg['max_transaction_cost_wei'] and used <= gas, 'fee fixture')
        self.cost = used * price
        self.tx_hash = word(100 + nonce)
        self.key = action + ':7'
        self.intent = dict(key=self.key, nonce=nonce, value=0, hash=None if unknown else self.tx_hash,
            day=day(self.now), to=k.contracts[target], data=data, fee_review=dict(
                schema=1, gas_limit=gas, max_fee_per_gas=price, l1_fee_allowance_wei=0,
                maximum_cost_wei=maximum, receipt_fee_policy='included'))
        k.state['pending'] = self.intent.copy()
        k.save()
        self.pending_bytes = self.file.read_bytes()
        fields = dict(blockNumber=hex(self.included), blockHash=word(self.included),
                      transactionIndex='0x0')
        events = []
        if not paid_revert and action != 'rebalance_observation':
            events.append(dict(fields, address=k.contracts['vault'], transactionHash=self.tx_hash,
                logIndex='0x0', topics=[monitor.FEES_COLLECTED_TOPIC, word(7)], data=word(19)+word(17)[2:]))
        fields.update({'from': k.sender, 'to': self.intent['to']})
        self.tx = dict(fields, hash=self.tx_hash, chainId=hex(k.chain), nonce=hex(nonce), input=data,
                       gas=hex(gas), gasPrice=hex(price), value='0x0')
        self.receipt = dict(fields, transactionHash=self.tx_hash, logs=events, gasUsed=hex(used),
                            effectiveGasPrice=hex(price), status='0x0' if paid_revert else '0x1')

    def call(self, method, params):
        self.calls[method] = self.calls.get(method, 0) + 1
        if method in ('eth_getTransactionByHash', 'eth_getTransactionReceipt'):
            check(params == [self.tx_hash], 'only original pending hash')
            if method == 'eth_getTransactionReceipt':
                if self.offline:
                    raise RpcError('synthetic outage')
                return None if self.hidden or self.now < self.included else self.receipt
            return self.tx
        if method == 'eth_getBlockByNumber':
            at = self.now if params[0] == 'latest' else int(params[0], 16)
            check(at <= self.now and params[1] is False, 'future or malformed block read')
            if at == self.included and params[0] != 'latest':
                self.header_reads += 1
            changed = self.wrong_header and at == self.included and self.header_reads == 2
            return dict(number=hex(at), timestamp=hex(at), hash=word(at + int(changed)))
        if method == 'eth_getCode' and params[0] in self.k.contracts.values() and params[1] == 'latest':
            return '0x78'
        if method in ('eth_call', 'eth_estimateGas'):
            tx = params[0]
            check(tx == {'from': self.k.sender, 'to': self.k.contracts['vault'],
                         'gas': hex(24_000_000), 'value': '0x0',
                         'data': calldata('collectFees(uint256,uint256)', 7, self.now + 180)},
                  'unexpected proposed action')
            return '0x' if method == 'eth_call' else hex(self.estimate)
        if method == 'eth_gasPrice':
            return hex(30)
        raise AssertionError('unexpected RPC '+method)

    def eth_call(self, target, data):
        roles = self.k.contracts
        reads = {
            ('vault', calldata('ACCOUNTING_VERSION()')): 7,
            ('rewards', calldata('LP_ALLOCATION_VERSION()')): 1,
            ('strategy', calldata('MAINTENANCE_POLICY_VERSION()')): 3,
            ('principal_exit', calldata('CUSTODY_VERSION()')): 5,
            ('fees', calldata('FEE_INTAKE_VERSION()')): 1,
            ('principal_exit', calldata('exitPhase()')): 0,
            ('access', calldata('canonicalState()')): 0,
            ('access', calldata('preparationActive()')): 0,
            ('access', calldata('lpExitStarted()')): 0,
        }
        for module, name in ((b'ZZZMigration', 'principal_exit'), (b'ZZZRewards', 'rewards'),
                             (b'ZZZStrategy', 'strategy'), (b'ZZZPoolRegistry', 'pools')):
            reads[(name, calldata('access()'))] = int(roles['access'], 16)
            key = calldata('module(bytes32)', '0x'+keccak256(module).hex())
            reads[('access', key)] = int(roles[name], 16)
        role, = (r for r, value in roles.items() if value == target)
        return word(reads[role, data])

    def poll(self, status, *, unchanged=True):
        self.k.run_cycle()
        health = json.loads(self.health.read_bytes())
        check(health['status'] == status, 'unexpected status: ' + health['status'])
        if unchanged:
            check(self.pending_bytes == self.file.read_bytes(), 'pending journal changed')
            check(self.intent == self.k.state['pending'], 'pending intent changed')
            check(self.expected == self.k.state['spent'], 'unconfirmed spend booked')
        return self.k.poll_delay(self.cfg['interval_seconds'])

    def booked(self):
        k = self.k
        self.receipts += 1
        date = day(self.included)
        self.expected[date] = self.expected.get(date, 0) + self.cost
        check(self.expected == k.state['spent'], 'UTC spend divergence')
        check(self.receipts == k.state['next_nonce'] and k.state['pending'] is None, 'intent not cleared')
        a = dict(number=self.included, timestamp=self.included, hash=word(self.included), nonce=self.receipts-1)
        check(a == k.state['receipt_anchor'], 'bad checkpoint')
        check(self.cost == k.state['last_fee_observation']['cost_wei'], 'wrong receipt cost')
        check(json.loads(self.file.read_bytes()) == k.state, 'journal diverged')
        self.restart()
        check(not self.k.poll_pending() and self.k.state['spent'] == self.expected, 'duplicate cost on restart')

    def interrupt(self, after_replace):
        # Interrupt only the private keeper journal, never a health-file write.
        original = state.atomic_json

        def write(path, *args, **kwargs):
            check(Path(path) == self.file, 'unexpected path')
            if after_replace:
                original(path, *args, **kwargs)
            raise OSError('synthetic interruption')

        with patch.object(state, 'atomic_json', write):
            try:
                self.k.run_cycle()
            except OSError as exc:
                check(str(exc) == 'synthetic interruption', 'unexpected storage error')
            else:
                raise AssertionError('storage failure should halt')
        check(json.loads(self.health.read_bytes())['status'] == 'halted', 'no halt')
        check((self.file.read_bytes() != self.pending_bytes) == after_replace, 'atomic journal boundary')
        self.restart()
        if not after_replace:
            check(self.intent == self.k.state['pending'], 'restart lost pending')

    def budget(self):
        before = self.file.read_bytes()
        checks = []
        for estimate, reason in ((16_000_000, None), (16_000_001, 'cost_cap'),
                                 (19_200_001, 'gas_limit_cap')):
            self.estimate = estimate
            check(not self.k.live and not self.k.submit('vault', 'collectFees(uint256,uint256)',
                (7, self.now + 180), 'harvest:7'), 'dry run required')
            review = self.k.gas_review_health['last_review']
            check(review['state'] == ('blocked' if reason else 'within_configured_caps')
                  and review['reason'] == reason and review['estimated_gas'] == estimate, 'budget decision')
            padded = estimate + (estimate+3)//4
            check(review['padded_gas_required'] == padded, 'gas padding changed')
            checks.append(dict(estimate=estimate, padded=padded, result=reason or 'fits'))
            check(not self.k.state['pending'] and self.file.read_bytes() == before, 'dry run wrote journal')
        return checks


def fault_run(m):
    m.restart(init=True)
    m.seed('compound', 90, 8_000_000)
    check(m.intent['day'] != day(m.included), 'cross-midnight receipt required')
    m.offline = True
    waits = []
    for expected in [480, 960, 1920, 1920, 1920, 1920]:
        wait = m.poll('error')
        check(wait == expected, 'RPC failure backoff')
        waits.append(wait)
        m.now += wait

    # A provider recovers before its receipt index. Do not retry the action.
    m.offline, m.hidden = False, True
    healthy = []
    for _ in range(2):
        wait = m.poll('awaiting_receipt')
        check(wait == 240 and m.k.cycle_failures == len(waits), 'stale failure backoff after recovery')
        healthy.append(wait)
        m.now += wait
    m.hidden, m.wrong_header = False, True
    check(m.poll('error') == 1920 and m.header_reads == 2, 'final header must be rechecked')
    m.wrong_header = False
    m.now += 1920
    m.interrupt(after_replace=False)
    m.poll('degraded', unchanged=False)
    m.booked()
    check(m.k.state['last'] == {'compound:7': m.included, 'harvest:7': m.included}, 'harvest clock')
    previous = m.k.state['last'].copy()

    m.now += 43_200
    m.seed('rebalance', 200, 8_000_000, paid_revert=True)
    m.now = m.included + 10
    check(m.poll('awaiting_receipt') == 240, '11 confirmations cannot settle')
    m.now += 1
    m.interrupt(after_replace=True)
    m.booked()
    check(m.k.state['retry_after'][m.key] == m.included + 3600, 'paid-revert retry deadline')
    check(m.k.state['last'] == previous, 'revert advanced clock')
    check(m.k.state[monitor.CONFIRMATION_RESETS] == {'7': True}, 'rebalance needs confirmation reset')

    m.now += 3600
    m.seed('harvest', 13, 12_000_000)
    m.now = m.included + 10
    check(m.poll('awaiting_receipt') == 60, 'missed tighter pending deadline')
    m.now += 1
    check(m.poll('degraded', unchanged=False) == 1, 'missed reset after receipt')
    m.booked()
    check(m.k.state['last']['harvest:7'] == m.included, 'subsequent harvest not booked')
    check(m.k.state['last']['compound:7'] == previous['compound:7'], 'changed compound clock')
    check(m.expected == {'2026-12-15': 840_000_000}, 'wrong day or cumulative spend')
    m.now += 3600
    return dict(outage_seconds=sum(waits), failed_delays=waits, healthy_waits=healthy, final_header_rejected=True,
                replay_after_interrupt=['pending_before_write', 'settled_after_replace'],
                confirmed_receipts=m.receipts, included_gas=28_000_000, spend_wei_by_inclusion_day=m.expected,
                unsigned_budget=m.budget())


def ambiguous(m):
    m.restart(init=True)
    m.seed('rebalance_observation', 12, 100_000, unknown=True)
    m.restart()
    m.k.cycle_failures = 3
    check(m.poll('recovery_required') == 1920, 'unknown hash backoff changed')
    check(not m.calls, 'should not ask RPC for unknown hash')
    return 'operator_recovery_required'


def main():
    result = {}
    for case in (fault_run, ambiguous):
        with tempfile.TemporaryDirectory() as tmp:
            lab = Model(Path(tmp))
            clock = SimpleNamespace(time=lambda: lab.now, monotonic=lambda: lab.now)
            with patch.object(monitor, 'time', clock), patch.object(monitor, 'log', lambda *a, **k: None):
                result[case.__name__] = case(lab)
    pins = v12_profile.source_hashes()
    result['keeper_digest'] = hashlib.sha256(json.dumps(pins, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    print(json.dumps(result, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
