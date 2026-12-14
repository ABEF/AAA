"""Rotation-only V12 keeper checks using memory-backed RPC reads and disposable journals.

The mock supplies receipt order and outcomes. It never uses a wallet, chain,
listener or existing journal. No imported rehearsal entry point is executed.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'rehearsal/v12-keeper')]
from keeper import health, monitor, rebalance_confirmation, v12_profile
from zzz_ops.abi import calldata
from replay import Loopback, day, encode, marker, need, sha


PIN = 'e56d75b5fe036492986aaf85025b90c5828d2f454ea04bf08590b7ba8eebe437'
CAPTURE = '31e48d57af210573f3e9623ef7a5bbf6fa8f85527c991dad554bc157ce0df6f8'
OLD, NEW = ('0x' + x * 20 for x in ('17', '28'))
# Simulated revocation has index 1 in block 100. Index 0 precedes it, index 2 follows.
TERMINAL = {'before': (0, 1, 8_041_658), 'after': (2, 0, 77_832),
            'public_harvest': (2, 1, 900_000)}
CASES = (*TERMINAL, 'no_receipt', 'hashless')


def read(path):
    with path.open('rb') as f:
        blob = f.read((1 << 20) + 1)
    need(len(blob) <= 1 << 20, 'bounded file')
    return blob


class Model:
    def __init__(self, dataset, case):
        self.fixture = dataset
        self.case = case
        self.codes = {a: '0x60'+format(i+1, '02x')+'00'
                      for i, a in enumerate(sorted(set(dataset['contracts'].values())))}
        self.stamp = dataset['stamp'] - 11
        self.height = 90
        self.txhash = marker('rotation-' + case)
        self.approved = OLD
        self.nonces = {OLD: (0, 0), NEW: (0, 0)}
        self.poll = 'cold'
        self.calls = Counter()
        self.simulated = []
        self.authority_reads = []
        self.url = 'http://127.0.0.1:1'  # Removed before use. No HTTP client.
        need(not {OLD, NEW}.intersection(set(self.codes) | {dataset['sender']}), 'sender collision')

    def config(self, path, sender):
        cfg = Loopback.config(self)
        cfg.pop('rpc_urls')
        cfg.update(sender=sender, state_path=str(path/'journal.json'),
                   health_path=str(path/'health.json'), lock_path=str(path/'lock'))
        return cfg

    def intent(self):
        p = Loopback.pending(self)
        p['nonce'] = 0
        if self.case == 'public_harvest':
            p.update(key='harvest:'+str(self.fixture['bucket']), to=self.fixture['contracts']['vault'],
                     data=calldata('collectFees(uint256,uint256)', self.fixture['bucket'], self.stamp+180))
        if self.case == 'hashless':
            p['hash'] = None
        return p

    def transaction(self, method):
        if self.poll == 'absent':
            need(method == 'eth_getTransactionReceipt', 'lookup before receipt')
            return None
        index, status, used = TERMINAL[self.case]
        p = self.intent()
        block = dict(blockNumber='0x64', blockHash=marker('block'), transactionIndex=hex(index))
        fields = dict(block, to=p['to'])
        fields['from'] = NEW if self.poll == 'wrong_sender' else OLD
        if method == 'eth_getTransactionByHash':
            return dict(fields, type='0x2', hash=self.txhash, chainId='0x1237', nonce='0x0',
                        input=p['data'], value='0x0', gas=hex(p['fee_review']['gas_limit']),
                        maxFeePerGas='0x9', maxPriorityFeePerGas='0x0')
        logs = []
        if status:
            # Only the matching Vault collection event can coalesce the harvest clock.
            fees = [e for e in self.fixture['logs'] if e['address']==self.fixture['contracts']['vault']
                    and e['topics'][0]==monitor.FEES_COLLECTED_TOPIC]
            need(len(fees)==2, 'guarded event fixture')
            logs.extend(dict(fee, **block, transactionHash=self.txhash, logIndex=hex(i))
                        for i, fee in enumerate(fees))
        return dict(fields, transactionHash=self.txhash, gasUsed=hex(used),
                    effectiveGasPrice='0x7', status=hex(status), logs=logs)

    def call(self, method, params):
        self.calls[method] += 1
        need(self.calls.total() <= 6000, 'RPC budget')
        if method == 'eth_chainId':
            return 4663
        if method == 'eth_getBlockByNumber':
            tag, full = params
            n = self.height if tag == 'latest' else int(tag, 16)
            need(n in (90, 100, 110, 111) and not full and n <= self.height, 'unknown header')
            return dict(number=hex(n), timestamp=hex(self.stamp+n-100), gasLimit=self.fixture['block_gas'],
                        hash=marker('block' if n == 100 else 'head'+str(n)), baseFeePerGas='0x7')
        if method in ('eth_getTransactionReceipt','eth_getTransactionByHash'):
            need(params == [self.txhash], 'unrelated transaction')
            return self.transaction(method)
        if method == 'eth_getTransactionCount':
            sender, tag = params
            return hex(self.nonces[sender][('latest','pending').index(tag)])
        if method == 'eth_gasPrice':
            return '0x7'
        if method == 'eth_getBalance':
            need(params == [NEW, 'latest'], 'unexpected balance')
            return hex(10**18)
        if method == 'eth_getCode':
            return self.codes[params[0]]
        need(method in ('eth_call','eth_estimateGas'), 'unexpected method')
        item = params[0]
        if method == 'eth_call' and item['to'] == self.fixture['contracts']['access']:
            for sender in (OLD, NEW):
                if item['data'] == calldata('keepers(address)', sender):
                    self.authority_reads.append(sender)
                    return '0x'+format(int(self.approved == sender), '064x')
        if 'from' in item:
            need(item['from'] == NEW and self.approved == NEW and
                 int(item['gas'], 16) <= 24_000_000, 'unauthorized or unbounded simulation')
            self.simulated.append((method, item['data'][:10]))
            # Replay a captured getter or dry-run answer for a fresh synthetic
            # identity. This is a scheduling exercise, not contract execution.
            item = dict(item, **{'from':self.fixture['sender']})
        return self.fixture['responses'][sha(encode([method, item]))]

    def eth_call(self, to, data, sender=None, block='latest'):
        need(sender is None, 'unexpected caller')
        return self.call('eth_call', [dict(to=to, data=data), block])


def reader(config, rpc, *, init=False):
    k = monitor.Keeper(config, rpc=rpc, initialize_v12=init)
    need(not k.live and k._v12 and k.sender == config['sender'], 'unsigned V12 sender')
    if init:
        k.initialize_state()
    return k


def check_status(k, expected):
    view = json.loads(read(k.health_path))
    need(view['status']==expected and view['sender']==k.sender and not view['live']
         and view['v12_identity']==k.state['v12_identity'], 'unexpected health '+view['status'])


def reject(call, category):
    try:
        call()
    except ValueError as exc:
        need(category in str(exc), 'wrong refusal category')
        return
    raise AssertionError('missing refusal')


def run_case(model, temp):
    old_folder, new_folder = temp/'old', temp/'new'
    old_folder.mkdir()
    new_folder.mkdir()
    old = model.config(old_folder, OLD)
    new = model.config(new_folder, NEW)
    k = reader(old, model, init=True)
    identity = k.state['v12_identity']
    # Authenticated synthetic prefix only, never a submission or an adopted journal.
    k.state['pending'] = model.intent()
    k.save()
    old_file = k.path
    raw = read(old_file)
    model.approved = None
    model.height = 110
    model.poll = 'absent'
    model.calls.clear()
    del k

    # Restart into the revoked sender identity. Pending reconciliation must be
    # independent of the current role, nonce checks and strategy availability.
    for _ in range(2):
        k = reader(old, model)
        k.run_cycle()
        check_status(k, 'recovery_required' if model.case=='hashless' else 'awaiting_receipt')
        need(raw == read(old_file) and k.state['pending']==model.intent(), 'intent mutated')
        del k
    expected = {} if model.case=='hashless' else {'eth_getTransactionReceipt':2}
    need(dict(model.calls)==expected, 'non-recovery calls while unresolved')
    reject(lambda: reader(dict(old, sender=NEW), model), '[journal_envelope]')
    need(raw == read(old_file), 'cross-sender mutation')
    if model.case not in TERMINAL:
        need(not (new_folder/'journal.json').exists(), 'unresolved cutover')
        return dict(outcome='held', polls=model.calls.total(), cold_restarts=2,
                    alternate_journal_opened=False, prior_spend_unchanged=True)

    k = reader(old, model)
    model.poll = 'wrong_sender'
    k.run_cycle()
    check_status(k, 'error')
    need(raw == read(old_file), 'foreign receipt accepted')
    model.poll = 'included'
    model.height = 110
    k.run_cycle()
    check_status(k, 'awaiting_receipt')
    need(raw == read(old_file), 'accepted at depth 11')
    model.height = 111
    model.nonces[OLD] = (1, 1)
    k.run_cycle()
    check_status(k, 'degraded')
    need(not model.authority_reads and not model.simulated, 'fresh work before recovery')
    state = json.loads(read(old_file))
    index, status, used = TERMINAL[model.case]
    fee = 7 * used
    key = str(model.fixture['bucket'])
    expected_last = {'harvest:'+key:model.stamp} if status else {}
    if model.case == 'before':
        expected_last['compound:'+key] = model.stamp
    need(state['pending'] is None and state['next_nonce']==1 and state['spent']=={day(model.stamp):fee}
         and state['last']==expected_last and state['receipt_anchor']==dict(number=100,
            hash=marker('block'), timestamp=model.stamp, nonce=0), 'incorrect settlement')
    need(state['last_fee_observation']['cost_wei']==fee
         and state['last_fee_observation']['transaction']==model.txhash, 'fee classification')
    retries = {} if status else {'compound:'+key:model.stamp+3600}
    need(state.get('retry_after',{})==retries, 'revert cooldown')
    archived = read(old_file)
    queries = model.calls['eth_getTransactionReceipt']
    for _ in range(2):
        k = reader(old, model)
        k.run_cycle()
        check_status(k, 'error')
        need(model.authority_reads and model.authority_reads[-1] == OLD, 'authority check not reached')
        need(read(old_file)==archived and model.calls['eth_getTransactionReceipt']==queries
             and not model.simulated, 'duplicate receipt or simulation')

    model.approved = NEW
    for nonces in ((1,1), (0,1)):
        model.nonces[NEW] = nonces
        reject(lambda: reader(new, model, init=True), 'Used keeper')
        need(not Path(new['state_path']).exists(), 'used sender initialized')
    model.nonces[NEW] = (0,0)
    replacement = reader(new, model, init=True)
    need(replacement.state['v12_identity'] != identity and replacement.state['next_nonce']==0 and
         replacement.state['pending'] is None and not replacement.state['spent'] and
         not replacement.state['last'] and replacement.state['receipt_anchor'] is None, 'fresh journal')
    replacement.run_cycle()
    check_status(replacement, 'dry_run_v2')
    need(model.authority_reads[-1]==NEW and model.simulated, 'replacement dry run')
    restart = reader(new, model)
    need(not restart.poll_pending() and not restart.state['spent'] and restart.state['next_nonce']==0
         and read(old_file)==archived, 'sender state mixed')
    return dict(order_index=index, receipt_status=status, charged_wei=fee, next_nonce=state['next_nonce'],
                old_clocks=sorted(k.split(':')[0] for k in expected_last),
                old_blocked_after_settlement=True, reverted_cooldown=not status,
                fresh_nonce=restart.state['next_nonce'], fresh_gas_spend=0,
                fresh_simulation_calls=len(model.simulated), old_journal_unchanged_after_rotation=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture', required=True, type=Path)
    args = parser.parse_args()
    raw = read(args.fixture)
    need(sha(raw)==CAPTURE and
         json.loads(read(ROOT/'evidence/v12-continuity-20261214/CAPTURE.json'))['fixture_sha256']==CAPTURE,
         'wrong read fixture')
    data = json.loads(raw)
    need(sha(encode(v12_profile.source_hashes()))==PIN, 'release mismatch')
    results = {}
    for case in CASES:
        model = Model(data, case)
        clock = SimpleNamespace(time=lambda: data['stamp'], monotonic=time.monotonic)
        with tempfile.TemporaryDirectory() as name, patch.object(monitor,'time',clock), \
                patch.object(health,'time',clock), patch.object(rebalance_confirmation,'time',clock), \
                patch.object(monitor,'log',lambda *a,**kw: None):
            results[case] = run_case(model, Path(name))
    print(encode(dict(release=PIN, fixture_sha256=CAPTURE, cases=results)).decode())


if __name__ == '__main__':
    main()
