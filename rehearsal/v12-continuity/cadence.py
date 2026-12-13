"""Four-week V12 keeper timing projection with synthetic observations and receipts.

This drives the real scheduling, journal and pending verification code. The RPC
answers, transitions, samples and post-trade LP identities are modeled inputs.
No network, token movement, real configuration, signing or external state.
"""
from collections import Counter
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
from zzz_ops.abi import calldata, keccak256

START = 1767225600
END = START + 28 * 86400
INTERVAL, GAP, WINDOW, COOL = 240, 300, 600, 43200
BEFORE = GAP + WINDOW
PLAN = [(True,2), (False,1), (True,2), (True,1), (True,2), (True,2), (False,1), (False,1)]


def need(value, message):
    if not value:
        raise ValueError(message)


def word(i):
    return '0x'+f'{i:064x}'


class Lab:
    def __init__(self, path, restart=False):
        self.restart = restart
        self.reloads = 0
        self.config = make_release_config(path)
        key = [0, 0x1234, 3000, 60, 0]
        self.pool = '0x'+keccak256(bytes.fromhex(''.join(word(i)[2:] for i in key))).hex()
        self.params = key + [1,1,5000,100,100,200,COOL,5*10**18,10**24]
        self.now = START
        self.manual = False
        self.first = self.last = self.record = self.old_side = 0
        self.nonce = self.changes = 0
        self.actions = Counter()
        self.gaps = []
        self.moves = []
        self.jitters = []

    def call(self, method, params):
        if method == 'eth_getBlockByNumber':
            at = self.now if params[0] == 'latest' else int(params[0],16)
            need(START <= at <= self.now, 'Future block requested')
            return dict(number=hex(at), timestamp=hex(at), hash=word(at))
        if method in ('eth_getTransactionByHash','eth_getTransactionReceipt'):
            need(params == [self.pending['hash']], 'Wrong pending hash')
            if self.now < self.included:
                return None
            p = self.pending
            fields = {'from':self.k.sender, 'to':p['to'], 'blockNumber':hex(self.included),
                      'blockHash':word(self.included), 'transactionIndex':'0x0'}
            if method == 'eth_getTransactionByHash':
                return dict(fields, chainId=hex(4663), nonce=hex(self.nonce), value='0x0',
                            input=p['data'], hash=p['hash'], gas=hex(100000), gasPrice='0x3')
            return dict(fields, transactionHash=p['hash'], status='0x1', logs=[],
                        gasUsed=hex(80000), effectiveGasPrice='0x3')
        raise ValueError('Unexpected RPC method')

    def eth_call(self, target, data):
        if target == self.k.contracts['pools'] and data == calldata('get(bytes32)',self.pool):
            return '0x'+''.join(word(x)[2:] for x in self.params)
        if target == self.k.contracts['strategy']:
            if data == calldata('rangeOrientation(bytes32)',self.pool):
                return word(1)
            if data == calldata('rangeUpdatePending(uint256)',7):
                return word(int(self.manual))
        raise ValueError('Unexpected view')

    def status(self, bucket):
        need(bucket == 7, 'Wrong bucket')
        agrees = self.side and self.id == self.record and self.side == self.old_side
        mature = agrees and self.now-self.first >= WINDOW and self.now-self.last <= GAP
        return dict(block_timestamp=self.now, manual=self.manual, side=self.side, identity=word(self.id),
                    observation_identity=word(self.record), observation_side=self.old_side,
                    first_seen=self.first, last_seen=self.last, earliest_cooldown_at=self.start+COOL,
                    earliest_confirmation_at=self.first+WINDOW if agrees else None, duration_seconds=WINDOW,
                    maximum_gap_seconds=GAP, review_hash=word(17), policy_revision=1,
                    portfolio_control_fingerprint=word(self.revision), portfolio_policy_revision=self.revision,
                    ready=bool(self.now >= self.start+COOL and (self.manual or mature)))

    def settle(self, action):
        # Emulate only the saved input and simulated inclusion, never a signer.
        k = self.k
        reset = action == 'reset'
        data = calldata('resetObservation(uint256)' if reset else 'observe(uint256)',7)
        self.pending = dict(key='rebalance_'+action+':7', nonce=self.nonce, value=0,
            hash=word(self.nonce+999), day=dt.datetime.fromtimestamp(self.now,dt.timezone.utc).date().isoformat(),
            to=k.contracts['rebalance_confirmation'], data=data,
            fee_review=dict(schema=1,gas_limit=100000,max_fee_per_gas=3,l1_fee_allowance_wei=0,
                            maximum_cost_wei=300000,receipt_fee_policy='included'))
        if not reset:
            k.state.get(monitor.CONFIRMATION_CLEARS,{}).pop('7',None)
        k.state['pending'] = self.pending
        k.save()
        if self.restart and self.nonce % 7 == 0:
            original = k.path.read_bytes()
            restored = monitor.Keeper(self.config,rpc=self)
            need(restored.state == k.state and restored.path.read_bytes() == original,
                 'Cold pending restore differed')
            k = self.k = restored
            k._confirmation_status = self.status
            self.reloads += 1
        self.included = self.now + 3 + self.nonce%17
        for _ in range(4):
            wait = k.poll_delay(INTERVAL)
            need(1 <= wait <= 60, 'Slow pending receipt wake')
            self.now += wait
            k.run_cycle()
            if k.state['pending'] is None:
                break
        need(k.state['pending'] is None and self.now-self.included+1 >= 12, 'Receipt depth')
        self.nonce += 1
        self.actions[action] += 1
        need(k.state['next_nonce']==self.nonce and sum(k.state['spent'].values())==240000*self.nonce,
             'Synthetic fee or nonce discrepancy')
        if reset:
            self.first = self.last = self.record = self.old_side = 0
        else:
            need(self.side != 0 and not self.manual, 'Bad observation side')
            if self.last:
                self.gaps.append(self.included-self.last)
            if not self.last or self.included-self.last > GAP:
                self.first = self.included
            self.last, self.record, self.old_side = self.included, self.id, self.side
        self.now += k.poll_delay(INTERVAL)

    def simulate(self):
        k = self.k = monitor.Keeper(self.config,rpc=self,initialize_v12=True)
        k.state['next_nonce'] = 0
        k.save()
        k._confirmation_status = self.status
        self.start = START
        self.revision = legs = 1
        enabled = False
        # Jump over idle periods. Only the adjustment windows are exercised.
        while self.start+COOL < END:
            index = len(self.moves)
            activate, target = PLAN[index%len(PLAN)]
            self.manual = activate != enabled
            enabled = activate
            self.revision += int(self.manual)
            self.side = 0 if self.manual else 1 + (index//2)%2
            self.id = 0 if self.manual else 10000+10*index+legs
            self.now = self.start+COOL-BEFORE
            start_draws = len(self.jitters)
            for _ in range(20):
                k = self.k
                k._recovery_refresh_due = False
                k._head()
                self.changes += 1
                # Main identity, geometry and rebalance clock stay fixed while
                # the user's activity changes idle and total-deposit fields.
                fields = [self.pool[2:]]+[word(n)[2:] for n in
                    (100+index,self.changes,self.changes%7,self.changes*10**18,1<<96,self.start,1)]
                if k._rebalance_due(7,fields,self.now):
                    rec = k.state[monitor.PORTFOLIO_STATE_NAMESPACE]['7']
                    wait = rec['execute_after']-rec['observed_at']
                    need(60 <= wait <= 300 and self.now >= rec['execute_after'] >= self.start+COOL+60,
                         'Cooldown or jitter shortened')
                    need(not self.jitters or self.jitters[-1]!=wait,'Consecutive duplicate jitter')
                    if not self.manual:
                        need(self.record==self.id and self.first and self.now-self.first >= WINDOW
                             and self.now-self.last <= GAP, 'Missing price window')
                    self.jitters.append(wait)
                    self.moves.append((legs,target,'policy' if self.manual else 'market',self.now-self.start))
                    self.start, legs = self.now, target
                    break
                if k._rebalance_reset_due is not None:
                    self.settle('reset')
                elif k._rebalance_observation_due is not None:
                    self.settle('observation')
                else:
                    self.now += k.poll_delay(INTERVAL)
            need(len(self.jitters) == start_draws+1, 'Adjustment stalled')
        moves = Counter(f'{a}->{b}' for a,b,_,_ in self.moves)
        kinds = Counter(kind for _,_,kind,_ in self.moves)
        need(self.now <= END and len(self.moves)==55 and len(moves)==4 and len(kinds)==2, 'Horizon')
        need(max(self.gaps) <= GAP, 'Unanticipated sample expiry')
        need(not self.restart or self.reloads == (self.nonce+6)//7 > 0, 'Pending restarts')
        restored = monitor.Keeper(self.config,rpc=self)
        need(restored.state == k.state, 'Timing journal restart')
        source = json.dumps(v12_profile.source_hashes(),sort_keys=True,separators=(',',':')).encode()
        return dict(source_set_sha256=hashlib.sha256(source).hexdigest(),
                    scope='28-day projected adjustment windows. Idle spans omitted. Simulated status, LP transitions, field changes and observation/reset receipts. No pricing, trades or live timing proof.',
                    days=28, adjustments=len(self.moves), transitions=moves, reasons=kinds, timing_checks=self.changes,
                    maximum_sample_gap_seconds=max(self.gaps), jitter_seconds=[min(self.jitters),max(self.jitters)],
                    receipts=self.actions, simulated_nonce=self.nonce, journal_restored=True,
                    **({'pending_reloads':self.reloads} if self.restart else {}),
                    runtime_sends=0, signing=False, live_approval=False)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as folder:
        need(sys.argv[1:] in ([],['--restart']), 'Unknown arguments')
        lab = Lab(Path(folder),restart=bool(sys.argv[1:]))
        clock = SimpleNamespace(time=lambda:lab.now,monotonic=lambda:lab.now)
        with patch.object(monitor,'time',clock), patch.object(monitor,'log',lambda *a,**kw:None), \
             patch.object(monitor.secrets,'randbelow',lambda n:(len(lab.moves)*37+11)%n):
            print(json.dumps(lab.simulate(),sort_keys=True,indent=2))
