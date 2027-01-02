"""Offline V12 reset reads. The isolated caller supplies the keeper and fixtures.

Each run() branch opens its own copy of this process's synthetic settlements.
A restart always reopens the just-written branch without edits.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile


def _need(condition, reason):
    if not condition:
        raise AssertionError(reason)


def fixture_class():
    """Supply the same synthetic transport to the separate interruption runner."""
    from keeper import monitor
    from tests_python.test_keeper_deadline_recovery import DeadlineRecovery
    from zzz_ops.abi import calldata

    read = calldata('observations(uint256)', 7)
    sample = calldata('observe(uint256)', 7)
    ready = calldata('compoundReady(uint256)', 7)
    reset = calldata('resetObservation(uint256)', 7)
    empty = (0, 0, 0, 0)
    newest = 131  # 12 confirmations including the later receipt at 120.

    class Trial(DeadlineRecovery):
        height = 100
        nonce = 0
        mode = ''
        active = False

        def block(self, tag):
            if self.active and tag == 'latest':
                if self.mode == 'foreign_quote' and len(self.reads) == 1:
                    self.foreign()
                if self.mode == 'quote_lag' and len(self.reads) == 1 and not self.injected:
                    self.quote_heads += 1
                    if self.quote_heads == 2:
                        # The newest receipt still has full depth at 131.
                        self.height = newest
                        self.injected = True
                if self.mode == 'late_quote_head' and len(self.reads) == 2 and not self.injected:
                    # The first tip rechecks the quote itself. The second is
                    # submit's separate head check immediately before simulation.
                    self.quote_heads += 1
                    if self.quote_heads == 2:
                        self.height -= 1
                        self.injected = True
            number = self.height if tag == 'latest' else int(tag, 16)
            _need(0 < number <= self.height, 'invalid synthetic height')
            conflict = self.active and (
                self.mode == 'changed_checkpoint' and number == 120 or
                self.mode == 'final_changed_reset' and self.estimated and number == 101 or
                self.mode == 'compound_changed_reset' and self.compound and number == 101)
            if conflict:
                self.injected = True
            return dict(number=hex(number), timestamp=hex(self.start),
                        hash=f'0x{number + 10000 * int(conflict):064x}', baseFeePerGas='0x7')

        def foreign(self):
            self.height = newest + 1
            self.rpc.record = (1, self.start, self.start, self.rpc.physical_side)
            if not self.compound:
                self.injected = True

        def call(self, method, params):
            if method == 'eth_getBlockByNumber':
                _need(params[1:] == [False], 'unexpected block query')
                return self.block(params[0])
            if method == 'eth_getTransactionCount':
                if self.mode and params[1] == 'pending':
                    self.active = True
                    if self.mode == 'quote_lag':
                        self.height = newest + 1
                    if self.mode in ('checkpoint_lag', 'lost_checkpoint_depth'):
                        # The older reset still has at least 12 confirmations.
                        self.height = 112 if self.mode == 'checkpoint_lag' else 130
                        self.injected = True
                return hex(self.nonce)
            if method in ('eth_getTransactionReceipt', 'eth_getTransactionByHash'):
                pending = self.k.state['pending']
                _need(params == [pending['hash']] and not self.mode, 'unexpected receipt')
                tx = {'from': self.k.sender, 'to': pending['to'], 'blockNumber': hex(self.inclusion),
                      'blockHash': f'0x{self.inclusion:064x}', 'transactionIndex': '0x0', 'type': '0x2'}
                if method == 'eth_getTransactionByHash':
                    return dict(tx, hash=pending['hash'], nonce=hex(pending['nonce']), chainId=hex(4663),
                                value='0x0', input=pending['data'], gas=hex(150000),
                                maxFeePerGas='0x7', maxPriorityFeePerGas='0x0')
                return dict(tx, transactionHash=pending['hash'], status='0x1', logs=[],
                            gasUsed=hex(80000), effectiveGasPrice='0x7')
            _need(method in ('eth_chainId', 'eth_gasPrice', 'eth_getCode', 'eth_call',
                             'eth_estimateGas', 'eth_getBalance'), 'unexpected RPC method')
            if method in ('eth_call', 'eth_estimateGas'):
                tx = params[0]
                if tx['data'] == ready and self.mode.startswith('compound_'):
                    self.compound = True
                    if self.mode == 'compound_changed_reset':
                        self.foreign()
                if tx['data'] == read:
                    _need(self.active and params[1] == dict(blockHash=f'0x{self.height:064x}',
                                                            requireCanonical=True), 'unpinned read')
                    self.reads.append(self.height)
                if tx['data'] == sample:
                    _need(tx['from'] == self.k.sender and tx['to'] == self.k.contracts['rebalance_confirmation']
                          and int(tx['gas'], 16) == 24000000, 'incorrect observation simulation')
                    if method == 'eth_call':
                        _need(params[1] == dict(blockHash=f'0x{self.height:064x}', requireCanonical=True),
                              'unpinned simulation')
                        return '0x' + '0' * 64
                    _need(params[1:] == [hex(self.height)], 'incorrect estimate height')
                    self.estimates.append('observe')
                    self.estimated = True
                    if self.mode == 'progress':
                        self.height += 1
                    if self.mode == 'foreign_final':
                        self.foreign()
                    return hex(845301)
            return super().call(method, params)

        def settle(self):
            k = self.k
            # Settle the reset, then a different bucket's sample. Both pass
            # through the ordinary receipt path so the journal carries two
            # genuine fixture anchors and a single charge for each nonce.
            for idx, (block, key, payload) in enumerate((
                    (101, 'rebalance_reset:7', reset),
                    (120, 'rebalance_observation:8', calldata('observe(uint256)', 8)))):
                self.inclusion = block
                self.height = block + 11
                if idx == 0:
                    k.state[monitor.CONFIRMATION_RESETS] = {'7': True}
                k.state['pending'] = dict(
                    key=key, nonce=idx, value=0, hash=f'0x{idx + 900:064x}',
                    day=datetime.fromtimestamp(self.start, timezone.utc).date().isoformat(),
                    to=k.contracts['rebalance_confirmation'], data=payload,
                    fee_review=dict(schema=2, gas_limit=150000, max_fee_per_gas=7, l1_fee_allowance_wei=0,
                                    maximum_cost_wei=1050000, receipt_fee_policy='included',
                                    execution_fee_model='eip1559_zero_tip'))
                k.save()
                self.nonce += 1
                k.run_cycle()
                _need(k.state['pending'] is None and k.state['next_nonce'] == self.nonce and
                      k.state['receipt_anchor']['number'] == block and k.poll_delay(240) == 1 and
                      k.state[monitor.CONFIRMATION_CLEARS]['7']['awaiting_healthy_read'] and
                      sum(k.state['spent'].values()) == self.nonce * 560000, 'incorrect settlement')
            return k.path.read_bytes()

        def cycle_result(self, cfg, mode):
            self.height, self.mode, self.quote_heads = newest, mode, 0
            self.active = self.compound = self.injected = self.estimated = False
            self.reads = []
            self.estimates.clear()
            self.rpc.record = empty
            self.k = k = monitor.Keeper(cfg, rpc=self.rpc)
            _need(not k.live and k.confirmations == 12, 'incorrect keeper profile')
            k.run_cycle()
            state = json.loads(k.path.read_bytes())
            pulse = json.loads(k.health_path.read_bytes())
            clear = state[monitor.CONFIRMATION_CLEARS]['7']
            _need(self.active and state == k.state and state['pending'] is None and
                  state['next_nonce'] == 2 and sum(state['spent'].values()) == 1120000 and
                  state['receipt_anchor']['number'] == 120 and clear['number'] == 101 and
                  clear['nonce'] == 0 and clear['timestamp'] == self.start, 'journal drift')
            return dict(health=pulse['status'], estimates=list(self.estimates),
                        observation_failure=pulse['gas_review'].get('observation_failure'),
                        read_heights=list(self.reads), awaiting=clear['awaiting_healthy_read'],
                        reset=bool(state.get(monitor.CONFIRMATION_RESETS, {}).get('7')),
                        scheduled='7' in state.get(monitor.PORTFOLIO_STATE_NAMESPACE, {}))

        def branch(self, journal, mode):
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                cfg = dict(self.cfg, state_path=str(root/'journal.json'),
                           health_path=str(root/'health.json'), lock_path=str(root/'lock'))
                compound = mode.startswith('compound_')
                if compound:
                    cfg['maintenance'] = dict(compound=True, compound_thresholds={
                        monitor.NATIVE_ASSET: 1, self.rpc.zzz: 1})
                path = Path(cfg['state_path'])
                with path.open('xb') as f:
                    f.write(journal)
                path.chmod(0o600)
                row = self.cycle_result(cfg, mode)
                good = mode in ('normal', 'progress', 'compound_normal')
                foreign = mode in ('foreign_quote', 'foreign_final')
                final = mode in ('foreign_final', 'final_changed_reset')
                expected = (['observe'] if good or final or compound else []) + ['harvest']
                _need(row['health'] == ('dry_run_v2' if good else 'degraded') and
                      row['estimates'] == expected and row['scheduled'] == good and
                      row['reset'] == foreign and (good or self.injected) and
                      self.compound == compound, mode + ' disposition')
                _need(row['observation_failure'] == ('observation_recheck_unavailable' if final else None)
                      and (foreign or row['awaiting'] != good), mode + ' recovery')
                if good:
                    _need(row['read_heights'] == [131, 131, 132 if mode == 'progress' else 131] +
                          ([131] if compound else []), mode + ' control heights')
                else:
                    heights = {'checkpoint_lag': [112], 'lost_checkpoint_depth': [130],
                               'changed_checkpoint': [131], 'quote_lag': [132, 131],
                               'late_quote_head': [131, 131], 'foreign_quote': [131, 132],
                               'foreign_final': [131, 131, 132], 'final_changed_reset': [131, 131, 131],
                               'compound_changed_reset': [131, 131, 131, 132]}
                    _need(row['read_heights'] == heights[mode], mode + ' injection timing')
                    after = self.cycle_result(cfg, 'compound_normal' if compound else 'normal')
                    _need(after['health'] == 'dry_run_v2' and after['reset'] == foreign and
                          after['scheduled'] != foreign and after['estimates'] ==
                          ['reset' if foreign else 'observe', 'harvest'] and
                          (foreign or not after['awaiting']), mode + ' restart')
                    row['restart'] = after
                return row

    return Trial


def run():
    from keeper import monitor
    trial = fixture_class()()
    try:
        trial.setUp()
        journal = trial.settle()
        names = ('normal', 'progress', 'checkpoint_lag', 'lost_checkpoint_depth', 'changed_checkpoint',
                 'quote_lag', 'late_quote_head',
                 'foreign_quote', 'foreign_final', 'final_changed_reset', 'compound_normal',
                 'compound_changed_reset')
        cases = {name: trial.branch(journal, name) for name in names}
        monitor.run_cast.assert_not_called()
        return dict(scope='Unsigned V12 run_cycle with synthetic RPC, same-second headers and two '
                          'synthetic receipts. Restarts reopen each rejected branch in this process. '
                          'No provider, signer, contract execution or operating journal.',
                    reset_block=101, checkpoint_block=120, confirmations=12, next_nonce=2,
                    charged_wei=1120000, signer_calls=0, cases=cases)
    finally:
        trial.doCleanups()
