"""Compare the original and a temporary unsigned keeper with a reset-read guard.

Run python -I -B rehearsal/popl-offline/rc_keeper_time_guard.py b with a new
letter for each attempt. Uses the same local assembly and clean test checkout
as rc_keeper_time.py. Neither source tree is modified. No saved journal input.
"""
import ast
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT / 'cache-popl-release-pub16/vault-rc1'
ORIGINAL = 'dcaef667e02bc2ec52dc1b4c3d710ab675590c295343797d1462557f317246b5'
PROOF = 'bfc1c3d5b4a48d64585f1e43f167914a4324d9adbe67adae6517af64afb6a3b6'
MONITOR = 'keeper/monitor.py'

# The only candidate delta. Apply to both the eligibility/quote read and the
# separate estimate recheck, leaving their existing error handling intact.
GUARD = b"""    def _checked_confirmation_read(self,bucket: int) -> dict[str,Any]:
        status=self.rebalance_confirmation.status(bucket)
        clear=self.state.get(CONFIRMATION_CLEARS,{}).get(str(bucket))
        if not self._v12 or clear is None:return status
        number,stamp=status['block_number'],status['block_timestamp']
        reset=clear['number']
        if number<reset or stamp<clear['timestamp']:
            raise RpcError('Confirmation read precedes reset')
        if number==reset and (stamp!=clear['timestamp'] or status['block_hash']!=clear['hash']):
            raise RpcError('Confirmation read conflicts with reset')
        if number-reset+1<self.confirmations:
            raise RpcError('Confirmation read lost reset depth')
        # A provider can change during the cycle, after nonce reconciliation.
        # Recheck the reset itself even when a newer receipt is the checkpoint.
        def verify(height,digest,timestamp):
            header=self.rpc.call('eth_getBlockByNumber',[hex(height),False])
            if (not isinstance(header,dict) or
                    rpc_quantity(header.get('number'),'confirmation height')!=height or
                    rpc_hash(header.get('hash'),'confirmation hash')!=digest or
                    rpc_quantity(header.get('timestamp'),'confirmation time',minimum=1)!=timestamp):
                raise RpcError('Confirmation anchor changed')
        verify(reset,clear['hash'],clear['timestamp'])
        tip,_=self._head(observation=status)
        if tip>number:verify(number,status['block_hash'],stamp)
        return status

"""


def need(ok):
    if not ok:
        raise ValueError('inconsistent fixture')


def candidate(original):
    marker = b'    def _confirmation_status(self,bucket: int) -> dict[str,Any]:'
    read = b'self.rebalance_confirmation.status(bucket)'
    need(original.count(marker) == 1 and original.count(read) == 2)
    return original.replace(read,b'self._checked_confirmation_read(bucket)').replace(marker,GUARD+marker)


def load(guarded, work):
    old = HERE/'rc_keeper_time.py'
    need(sha256(old.read_bytes()).hexdigest() == ORIGINAL)
    refs = runpy.run_path(str(old))
    digest, capsule, fixtures = refs['digest'], refs['CAPSULE'], refs['FIXTURES']
    loader = HERE/'vault_rc_review.py'
    need(digest(loader) == refs['LOADER'])
    deployment = runpy.run_path(str(loader))['load'](capsule)
    manifest = json.loads((capsule/'release/popl.json').read_bytes())
    names = next(ast.literal_eval(n.value) for n in
                 ast.parse((capsule/'keeper/v12_profile.py').read_bytes()).body
                 if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'SOURCE_FILES')
    original = {name:manifest['service_sha256'][name] for name in names}
    need(len(original) == 38 and deployment.sha(deployment.canonical(original)) == refs['SOURCES'])
    need('keeper' not in sys.modules)
    base = work if guarded else capsule
    if guarded:
        for name, pin in original.items():
            path = base/name
            path.parent.mkdir(mode=0o700, exist_ok=True)
            raw = (capsule/name).read_bytes()
            need(sha256(raw).hexdigest() == pin)
            with path.open('xb') as f:
                f.write(candidate(raw) if name == MONITOR else raw)
        sys.path.insert(0,str(base))
    from keeper import monitor, v12_profile
    need(Path(monitor.__file__) == base/MONITOR)
    current = v12_profile.source_hashes()
    need(set(current) == set(original) and
         [k for k in current if current[k] != original[k]] == ([MONITOR] if guarded else []))
    codes = {p.relative_to(fixtures).as_posix():digest(p)
             for p in (fixtures/'tests_python').rglob('*.py')}
    need(deployment.sha(deployment.canonical(codes)) == refs['TESTS'])
    sys.path.append(str(fixtures))
    return dict(keeper_sha256=deployment.sha(deployment.canonical(current)), source_count=len(current),
                monitor_sha256=current[MONITOR], original_release_sha256=digest(capsule/'release/popl.json'),
                fixture_tree_sha256=refs['TESTS'])


def compare(guarded, work):
    report = load(guarded, work)
    from keeper import monitor
    from tests_python.test_keeper_deadline_recovery import DeadlineRecovery
    from zzz_ops.abi import calldata
    from datetime import datetime, timezone

    class Trial(DeadlineRecovery):
        boot = True
        height = 100
        mode = ''
        active = False
        probe = False
        advanced = False
        txid = '0x'+'91'*32

        def call(self, method, params):
            if method == 'eth_getBlockByNumber':
                tag = params[0]
                if self.active and self.probe and tag == 'latest':
                    if self.mode == 'late_regression':
                        self.height = 111
                    elif self.mode in ('moved', 'lost_read_hash'):
                        self.height = 113
                        self.advanced = True
                h = self.height if tag == 'latest' else int(tag,16)
                need(0 < h <= self.height and params[1] is False)
                changed_hash = self.active and (
                    h == 101 and self.mode in ('same_height_hash','changed_reset_hash') or
                    h == 112 and self.advanced and self.mode == 'lost_read_hash')
                changed_stamp = self.active and h == 101 and self.mode in (
                    'same_height_time','changed_reset_time')
                return dict(number=hex(h), timestamp=hex(self.start+int(changed_stamp)),
                            hash=f'0x{h+10000*int(changed_hash):064x}', baseFeePerGas='0x7')
            if method == 'eth_getTransactionCount':
                if self.mode and params[1] == 'pending':
                    self.active = True
                    self.height = {'pre_reset':100, 'same_height_hash':101,
                                   'same_height_time':101, 'lost_depth':111}.get(self.mode,112)
                return hex(int(not self.boot))
            if method in ('eth_getTransactionReceipt','eth_getTransactionByHash'):
                need(params == [self.txid])
                p = self.k.state['pending']
                tx = {'from':self.k.sender, 'to':p['to'], 'blockNumber':hex(101),
                      'blockHash':f'0x{101:064x}', 'transactionIndex':'0x0', 'type':'0x2'}
                if method == 'eth_getTransactionByHash':
                    return dict(tx,hash=self.txid,nonce='0x0',chainId=hex(4663),value='0x0',
                                input=p['data'],gas=hex(150000),maxFeePerGas='0x7',maxPriorityFeePerGas='0x0')
                return dict(tx,transactionHash=self.txid,status='0x1',logs=[],
                            gasUsed=hex(80000),effectiveGasPrice='0x7')
            need(method in ('eth_chainId','eth_gasPrice','eth_getCode','eth_call',
                            'eth_estimateGas','eth_getBalance'))
            if method == 'eth_call' and params[0]['data'] == calldata('observations(uint256)',7):
                self.probe = True
            # The changed-height-101 timestamp also shifts the independent
            # harvest deadline. The borrowed fixture expects only start+180.
            if (self.active and self.mode == 'same_height_time' and
                    method in ('eth_call','eth_estimateGas') and 'from' in params[0] and
                    params[0]['data'] == calldata('collectFees(uint256,uint256)',7,self.start+181)):
                tx = params[0]
                need(tx['from'] == self.cfg['sender'] and tx['to'] == self.cfg['contracts']['vault'] and
                     int(tx['gas'],16) == 24000000)
                if method == 'eth_call':
                    return '0x'
                self.estimates.append('harvest')
                return hex(300000)
            if method in ('eth_call','eth_estimateGas') and 'from' in params[0] and (
                    params[0]['data'] == calldata('observe(uint256)',7)):
                if method == 'eth_call':
                    need(params[1] == dict(blockHash=self.call('eth_getBlockByNumber',
                         [hex(self.height),False])['hash'],requireCanonical=True))
                    return '0x'+'0'*64
                need(params[1:] == [hex(self.height)])
                self.estimates.append('observe')
                return hex(845301)
            return super().call(method,params)

        def settle(self):
            self.boot = False
            self.height = 112
            k = self.k
            k.state[monitor.CONFIRMATION_RESETS] = {'7':True}
            k.state['pending'] = dict(
                key='rebalance_reset:7',nonce=0,value=0,hash=self.txid,
                day=datetime.fromtimestamp(self.start,timezone.utc).date().isoformat(),
                to=k.contracts['rebalance_confirmation'],data=calldata('resetObservation(uint256)',7),
                fee_review=dict(schema=2,gas_limit=150000,max_fee_per_gas=7,l1_fee_allowance_wei=0,
                                maximum_cost_wei=1050000,receipt_fee_policy='included',
                                execution_fee_model='eip1559_zero_tip'))
            k.save()
            k.run_cycle()
            need(k.state['pending'] is None and k.state['next_nonce'] == 1 and
                 k.state[monitor.CONFIRMATION_CLEARS]['7']['awaiting_healthy_read'] and
                 k.poll_delay(240) == 1)
            return k.path.read_bytes()

        def exercise(self, name, journal):
            # Every case begins with a fresh private copy of this generation's
            # own settlement. No opened journal is rewound for another case.
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                cfg = dict(self.cfg,state_path=str(root/'journal.json'),
                           health_path=str(root/'health.json'),lock_path=str(root/'lock'))
                with (root/'journal.json').open('xb') as f:
                    f.write(journal)
                (root/'journal.json').chmod(0o600)
                self.k = k = monitor.Keeper(cfg,rpc=self.rpc)
                self.height, self.mode = 112, name
                self.active = self.probe = self.advanced = False
                self.estimates.clear()
                k.run_cycle()
                current = json.loads(k.path.read_bytes())
                need(not k.live and current == k.state and self.probe and self.active and
                     current['next_nonce'] == 1 and sum(current['spent'].values()) == 560000 and
                     current['pending'] is None)
                ack = not current[monitor.CONFIRMATION_CLEARS]['7']['awaiting_healthy_read']
                health = json.loads(k.health_path.read_bytes())['status']
                return dict(acknowledged=ack,health=health,estimates=list(self.estimates),
                            scheduled='7' in current.get(monitor.PORTFOLIO_STATE_NAMESPACE,{}),
                            read_height=k.rebalance_confirmation.last_observation['block_number'])

    trial = Trial()
    try:
        trial.setUp()
        journal = trial.settle()
        names = ('normal','moved','pre_reset','same_height_hash','same_height_time','lost_depth',
                 'changed_reset_hash','changed_reset_time','late_regression','lost_read_hash')
        report['cases'] = {name:trial.exercise(name,journal) for name in names}
    finally:
        trial.doCleanups()
    return report


def worker(guarded):
    try:
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = compare(guarded,Path(folder))
    except Exception as exc:
        tb, lines = exc.__traceback__, []
        while tb:
            lines.append([Path(tb.tb_frame.f_code.co_filename).name,tb.tb_lineno])
            tb = tb.tb_next
        result = dict(failure_type=type(exc).__name__,locations=lines)
    print(json.dumps(result,sort_keys=True))


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode and len(sys.argv) == 2)
    suffix = sys.argv[1]
    if suffix in ('original','candidate'):
        return worker(suffix == 'candidate')
    need(re.fullmatch('[b-z]',suffix) and LAB.resolve(strict=True) == LAB)
    path = LAB/('ktime44'+suffix)
    path.mkdir(mode=0o700)
    need(sha256((LAB/'ktime44a/result.json').read_bytes()).hexdigest() == PROOF)
    jobs = {name:subprocess.Popen([sys.executable,'-I','-B',__file__,name],
             stdout=subprocess.PIPE,stderr=subprocess.PIPE) for name in ('original','candidate')}
    result = dict(production_approved=False, result='incomplete', prior_result_sha256=PROOF,
                  script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                  scope='Independent unsigned RC1 fixture sessions. One reset receipt per generation, '
                        'ten temporary branches each. Synthetic RPC, clocks and fees. No launch, '
                        'release admission, operating journal, signer or provider.')
    for name,p in jobs.items():
        out,err = p.communicate()
        result[name] = json.loads(out) if p.returncode == 0 and not err else dict(worker_error=True)
    controls = {'normal','moved'}
    if all('cases' in result[name] for name in jobs):
        rows = result['candidate']['cases']
        prior = result['original']['cases']
        ok = (set(rows) == set(prior) and len(rows) == 10 and
              all(prior[name]['acknowledged'] and prior[name]['scheduled'] for name in prior) and
              all((row == prior[name] and row['health'] == 'dry_run_v2' and
                   row['estimates'] == ['observe','harvest']) if name in controls else
                  (not row['acknowledged'] and not row['scheduled'] and row['health'] == 'degraded'
                   and row['estimates'] == ['harvest']) for name,row in rows.items()))
        result['result'] = 'guard_verified_offline' if ok else 'comparison_failed'
    with (path/'result.json').open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write('\n')
    print(result['result'])
    return int(result['result'] != 'guard_verified_offline')


if __name__ == '__main__':
    sys.exit(main())
