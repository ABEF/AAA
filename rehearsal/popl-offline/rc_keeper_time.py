"""Replay RC1 keeper scheduling with several synthetic heights per second.

Run python -I -B rehearsal/popl-offline/rc_keeper_time.py a using the verified
RC1 assembly and clean fixture checkout below. Use a new letter for each run.
This only models local unsigned choices. A finding is not an operating pass.
"""
import argparse
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / 'cache-popl-release-pub16/vault-rc1'
CAPSULE = ROOT / 'cache-rc1pub32/rc1/assembled'
FIXTURES = ROOT / 'cache-pub40/a'
LOADER = '1affee5f57d773928dc3fac70de60fc034fd1be1d954128ea6045d27f47b791b'
TESTS = '548d07062137087c86f05468f68a2b9f71d05cf10c8b4459c0a4ab8ee9dabcd9'
SOURCES = '56a71ced9f97ad821db0c7d67f72ccc42aeb05ee8950c0c141d964fd0eaefc71'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run():
    loader = HERE / 'vault_rc_review.py'
    need(digest(loader) == LOADER, 'loader')
    deployment = runpy.run_path(str(loader))['load'](CAPSULE)
    from keeper import monitor, v12_profile
    from zzz_ops.abi import calldata
    sources = v12_profile.source_hashes()
    need(len(sources) == 38 and deployment.sha(deployment.canonical(sources)) == SOURCES, 'source set')
    fixtures = {p.relative_to(FIXTURES).as_posix():digest(p)
                for p in (FIXTURES/'tests_python').rglob('*.py')}
    need(deployment.sha(deployment.canonical(fixtures)) == TESTS, 'fixture set')
    sys.path.append(str(FIXTURES))
    # Borrow only setup, simulated calls, clock and signer refusal. No old test
    # method is executed. Keep the assembled keeper first on the import path.
    from tests_python.test_keeper_deadline_recovery import DeadlineRecovery
    need(Path(monitor.__file__) == CAPSULE/'keeper/monitor.py', 'keeper location')
    events = []

    class FastHeads(DeadlineRecovery):
        height = 100
        nonce = 0
        retreat = False
        advance = False
        txid = '0x'+'91'*32

        def call(self, method, params):
            if method == 'eth_getBlockByNumber':
                h = self.height if params[0] == 'latest' else int(params[0], 16)
                need(0 < h <= self.height and params[1] is False, 'unexpected header')
                return dict(number=hex(h), hash=f'0x{h:064x}', baseFeePerGas='0x7',
                            timestamp=hex(self.start + max(0, h-112)//4))
            if method == 'eth_getTransactionCount':
                if self.retreat and params[1] == 'pending':
                    # Checkpoint and binding reads saw tip 112. A lagging
                    # provider now serves an earlier, still canonical prefix.
                    self.height = 100
                    self.retreat = False
                return hex(self.nonce)
            if method in ('eth_getTransactionReceipt', 'eth_getTransactionByHash'):
                need(params == [self.txid], 'unexpected receipt')
                pending = self.k.state['pending']
                tx = {'from':self.k.sender, 'to':pending['to'], 'blockNumber':hex(101),
                      'blockHash':f'0x{101:064x}', 'transactionIndex':'0x0', 'type':'0x2'}
                if method == 'eth_getTransactionByHash':
                    return dict(tx, hash=self.txid, nonce='0x0', chainId=hex(4663),
                                value='0x0', input=pending['data'], gas=hex(150000),
                                maxFeePerGas='0x7', maxPriorityFeePerGas='0x0')
                return dict(tx, transactionHash=self.txid, status='0x1', logs=[],
                            gasUsed=hex(80000), effectiveGasPrice='0x7')
            need(method in ('eth_chainId', 'eth_gasPrice', 'eth_getCode', 'eth_call',
                            'eth_estimateGas', 'eth_getBalance'), 'non-read RPC')
            if method in ('eth_call', 'eth_estimateGas') and 'from' in params[0]:
                if params[0]['data'] == calldata('observe(uint256)', 7):
                    if method == 'eth_call':
                        need(params[1] == dict(blockHash=f'0x{self.height:064x}',
                                               requireCanonical=True), 'simulation hash')
                        return f'0x{int(self.rpc.sample()[2]):064x}'
                    need(params[1:] == [hex(self.height)], 'estimate height')
                    self.estimates.append('observe')
                    if self.advance:
                        self.height += 1
                        self.advance = False
                    return hex(1121849 if self.rpc.sample()[2] else 845301)
            return super().call(method, params)

        def step(self, h, expected, actions, *, age=0):
            self.height = h
            self.rpc.now = self.start + age
            self.estimates.clear()
            self.k.run_cycle()
            pulse = json.loads(self.k.health_path.read_bytes())
            need(not self.k.live and pulse['status'] == expected, 'pulse')
            need(self.estimates == actions, 'unexpected actions')
            need(json.loads(self.k.path.read_bytes()) == self.k.state, 'journal mismatch')
            events.append(dict(start_height=h, end_height=self.height, seconds=age,
                               estimates=list(self.estimates), health=expected,
                               next_poll_seconds=self.k.poll_delay(240)))

        def recover(self, lag):
            k = self.k
            k.state[monitor.CONFIRMATION_RESETS] = {'7':True}
            k.state['pending'] = dict(
                key='rebalance_reset:7', nonce=0, value=0, hash=self.txid,
                day=datetime.fromtimestamp(self.start, timezone.utc).date().isoformat(),
                to=k.contracts['rebalance_confirmation'], data=calldata('resetObservation(uint256)',7),
                fee_review=dict(schema=2, gas_limit=150000, max_fee_per_gas=7,
                                l1_fee_allowance_wei=0, maximum_cost_wei=1050000,
                                receipt_fee_policy='included', execution_fee_model='eip1559_zero_tip'))
            k.save()
            self.nonce = 1
            saved = k.path.read_bytes()
            self.step(111, 'awaiting_receipt', [])
            need(saved == k.path.read_bytes() and k.state['next_nonce'] == 0, 'early settlement')
            self.step(112, 'degraded', [])
            clear = k.state[monitor.CONFIRMATION_CLEARS]['7']
            need(clear['number'] == 101 and clear['timestamp'] == self.start and
                 clear['awaiting_healthy_read'] and k.state['pending'] is None and
                 k.state['next_nonce'] == 1 and k.poll_delay(240) == 1, 'settlement')
            self.k = monitor.Keeper(self.cfg, rpc=self.rpc)
            self.retreat = lag
            self.step(112, 'dry_run_v2', ['observe','harvest'])
            read = self.k.rebalance_confirmation.last_observation
            clear = self.k.state[monitor.CONFIRMATION_CLEARS]['7']
            need(read['block_number'] == (100 if lag else 112) and
                 read['block_timestamp'] == clear['timestamp'] and
                 read['status'] == 'waiting_first_observation', 'observation')
            need(sum(self.k.state['spent'].values()) == 560000 and
                 self.k.state['next_nonce'] == 1, 'duplicate receipt')
            return dict(reset_height=clear['number'], read_height=read['block_number'],
                        acknowledged=not clear['awaiting_healthy_read'], charged_wei=560000)

        def timing(self):
            self.advance = True
            self.step(112, 'dry_run_v2', ['observe','harvest'])
            need(self.height == 113 and self.k.rebalance_confirmation.last_observation[
                 'block_number'] == 113, 'quote recheck')
            for age, offset, last, expected in (
                (240, 0, 0, 'observe'), (480, 0, 240, 'observe'),
                (599, 0, 480, None), (599, 3, 480, None),
                (600, 0, 480, 'observe'), (600, 3, 600, None),
                (779, 3, 600, None), (780, 0, 600, 'rebalance')):
                self.rpc.record = (1, self.start, self.start+last, self.rpc.physical_side)
                self.step(112+4*age+offset, 'dry_run_v2',
                          ([expected] if expected else [])+['harvest'], age=age)
                record = self.k.state[monitor.PORTFOLIO_STATE_NAMESPACE]['7']
                need(record['execute_after'] == (0 if age < 600 else self.start+780),
                     'jitter clock')
                need(self.draw.call_count == int(age >= 600), 'jitter redraw')
            need(self.k.state['spent'] == {} and self.k.state['next_nonce'] == 0 and
                 self.k.state['pending'] is None, 'dry-run effect')

    def session(label, operation):
        case = FastHeads()
        try:
            case.setUp()
            start = len(events)
            result = operation(case)
            for event in events[start:]:
                event['case'] = label
            return result
        finally:
            case.doCleanups()

    control = session('post_reset', lambda c:c.recover(False))
    lagging = session('lagging_after_nonce_reads', lambda c:c.recover(True))
    session('fast_heads', lambda c:c.timing())
    need(control['acknowledged'], 'missing healthy acknowledgment')
    return dict(result='pre_reset_read_acknowledged' if lagging['acknowledged'] else 'held',
                control=control, lagging=lagging, cycles=events, source_count=len(sources),
                keeper_sha256=SOURCES, loader_sha256=LOADER, fixture_tree_sha256=TESTS,
                release_sha256=digest(CAPSULE/'release/popl.json'), script_sha256=digest(Path(__file__)),
                scope='RC1 unsigned run_cycle. Synthetic headers, calls, receipts, sample updates, '
                      'clock and 180-second jitter. No provider, contract execution or live delivery.',
                production_approved=False, signing=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('suffix')
    suffix = parser.parse_args().suffix
    need(sys.flags.isolated and sys.dont_write_bytecode and re.fullmatch('[a-z]', suffix),
         'use -I -B and one new letter')
    out = LAB/('ktime44'+suffix)
    need(LAB.resolve(strict=True) == LAB, 'lab')
    out.mkdir(mode=0o700)
    try:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = run()
    except Exception as exc:
        lines = []
        tb = exc.__traceback__
        while tb:
            lines.append([Path(tb.tb_frame.f_code.co_filename).name, tb.tb_lineno])
            tb = tb.tb_next
        result = dict(result='incomplete', failure_type=type(exc).__name__, locations=lines,
                      script_sha256=digest(Path(__file__)), production_approved=False)
    with (out/'result.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write('\n')
    print(result['result'])
    return 1 if result['result'] == 'incomplete' else 0


if __name__ == '__main__':
    sys.exit(main())
