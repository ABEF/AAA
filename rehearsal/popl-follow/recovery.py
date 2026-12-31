"""Unsigned V12 timing and pending recovery under simultaneous rotation and RPC loss."""
from pathlib import Path
import json
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, sources, need, sha
root = Path(sys.argv[1]).resolve(strict=True)
release = admit(root)
from keeper import monitor, health, rebalance_confirmation
from zzz_ops.rpc import RpcError
import indexer, frontend_api
sys.path.insert(0,str(HERE.parent/'v12-rotation'))
import rotation as r
sources(root)

MARK = '0x'+'ab'*32
ZERO = '0x'+'00'*32


class ReceiptModel(r.Model):
    offline = False

    def call(self, method, params):
        if self.offline:
            need(method=='eth_getTransactionReceipt' and params==[self.txhash], 'Outage changed priority')
            raise RpcError('Offline receipt fixture')
        return super().call(method, params)


def sample(k, bucket, now, first, last, cooldown, draw=None, side=1):
    status = dict(block_timestamp=now, manual=False, side=side, identity=MARK if side else ZERO,
                  observation_identity=MARK if first else ZERO, observation_side=1 if first else 0,
                  policy_revision=1, duration_seconds=600, maximum_gap_seconds=300, review_hash=MARK,
                  portfolio_control_fingerprint=MARK, portfolio_policy_revision=1, first_seen=first,
                  last_seen=last, ready=bool(first and now>=cooldown and now-first>=600 and
                                            now-last<=300 and side==1),
                  earliest_cooldown_at=cooldown, earliest_confirmation_at=first+600 if first else None)
    def rng(limit):
        need(draw is not None and limit==241, 'Unexpected delay redraw')
        return draw-60
    k._rebalance_reset_due = k._rebalance_observation_due = None
    with patch.object(k,'view',return_value=0), patch.object(k,'_confirmation_status',return_value=status), \
         patch.object(monitor.secrets,'randbelow',rng):
        return k._confirmed_rebalance_due(bucket,MARK,now,force=True)


def schedule(k,b,base):
    need(not sample(k,b,base-600,0,0,base) and k._rebalance_observation_due==b,'Start')
    for t in (base-360,base-120):
        need(not sample(k,b,t,base-600,t-240,base) and k._rebalance_observation_due==b,'Maturity')
    need(not sample(k,b,base,base-600,base-120,base,draw=300),'Skipped jitter')
    need(k.state[k._confirmation_namespace()][str(b)]['execute_after']==base+300,'Missing schedule')


def rotation(model, folder):
    old, new = folder/'a', folder/'b'
    old.mkdir()
    new.mkdir()
    cfg, other = model.config(old,r.OLD), model.config(new,r.NEW)
    k = r.reader(cfg,model,init=True)
    b = model.fixture['bucket']
    base = model.stamp-100
    schedule(k,b,base)
    k.state['pending'] = model.intent()
    k.save()
    path = k.path
    raw = r.read(path)
    model.approved = None
    model.height = 110
    model.poll = 'absent'
    model.calls.clear()
    # A cold start with a saved sender cannot start an observation or a new job.
    model.offline = True
    k = r.reader(cfg,model)
    k.run_cycle()
    r.check_status(k,'error')
    need(r.read(path)==raw, 'Outage overwrote the intent')
    model.offline = False
    k.run_cycle()
    r.check_status(k,'awaiting_receipt')
    wait = k.poll_delay(240)
    need(wait<=60 and r.read(path)==raw, 'Receipt starved behind old failure')
    model.poll = 'included'
    k = r.reader(cfg,model)
    k.run_cycle()
    r.check_status(k,'awaiting_receipt')
    need(r.read(path)==raw and not model.authority_reads and not model.simulated, 'Early spend or fresh work')
    model.height, model.nonces[r.OLD] = 111,(1,1)
    k.run_cycle()
    r.check_status(k,'degraded')
    _,success,gas = r.TERMINAL[model.case]
    need(not model.authority_reads and not model.simulated and k.state['pending'] is None and
         k.state['next_nonce']==1 and k.state['spent']=={r.day(model.stamp):7*gas} and
         k.state['last']==({'harvest:'+str(b):model.stamp} if success else {}), 'Receipt settlement')
    need(k.state.get('retry_after',{})==({} if success else {'compound:'+str(b):model.stamp+3600}),
         'Retry clock mismatch')
    charged = k.state['spent'].copy()
    old_queries = model.calls['eth_getTransactionReceipt']
    k = r.reader(cfg,model)
    k.run_cycle()
    r.check_status(k,'error')
    need(model.authority_reads[-1]==r.OLD and k.state['spent']==charged and not model.simulated and
         model.calls['eth_getTransactionReceipt']==old_queries and not k.state[k._confirmation_namespace()] and
         k.state[monitor.CONFIRMATION_RESETS][str(b)],'Stale schedule or repeated charge')
    archived = r.read(path)
    r.reject(lambda:r.reader(dict(cfg,sender=r.NEW),model),'[journal_envelope]')
    model.approved = r.NEW
    newk = r.reader(other,model,init=True)
    need(not newk.state.get('adjustment_jitter_last_v3') and not newk.state['spent'] and
         not newk.state['pending'] and newk.state['next_nonce']==0,'Old pending history migrated')
    newk.run_cycle()
    r.check_status(newk,'dry_run_v2')
    need(model.authority_reads[-1]==r.NEW and model.simulated and r.read(path)==archived,'Cutover error')
    return dict(case=model.case,healthy_poll_seconds=wait,charged_wei=gas*7,
                old_nonce=1,old_schedule_discarded=True,new_nonce=0,new_simulations=len(model.simulated),
                successful_harvest=bool(success),old_journal_preserved=True)


def boundary(model, folder):
    cfg = model.config(folder,r.OLD)
    k = r.reader(cfg,model,init=True)
    b, start = model.fixture['bucket'], model.stamp-300
    schedule(k,b,start)
    # A last renewal 300 s ago is usable; 301 isn't. Each branch has its own new journal.
    if model.case=='before':
        need(sample(k,b,start+300,start-600,start,start), 'Rejected exact 300s')
        need(not sample(k,b,start+301,start-600,start,start) and
             not k.state[k._confirmation_namespace()][str(b)]['execute_after'] and
             k._rebalance_observation_due==b, 'Late inclusion reused schedule')
        return 'due_at_300_cancelled_at_301'
    k = r.reader(cfg,model)
    need(not sample(k,b,start+300,start-600,start+240,start) and
         k._rebalance_reset_due==b and not k.state[k._confirmation_namespace()] and
         r.reader(cfg,model).state[monitor.CONFIRMATION_RESETS][str(b)], 'Cold restart used old samples')
    return 'cold_start_requires_reset'


if __name__=='__main__':
    fixture = Path(sys.argv[2])
    need(sha(fixture)==r.CAPTURE and release['keeper']['source_set_sha256']==r.PIN, 'Wrong capture')
    dataset = json.loads(r.read(fixture))
    results = []
    for fn,case in ((boundary,'before'),(boundary,'after'),(rotation,'after'),(rotation,'public_harvest')):
        model = ReceiptModel(dataset,case)
        clock = SimpleNamespace(time=lambda:dataset['stamp'],monotonic=time.monotonic)
        with tempfile.TemporaryDirectory() as tmp, patch.object(monitor,'time',clock), \
             patch.object(health,'time',clock), patch.object(rebalance_confirmation,'time',clock), \
             patch.object(monitor,'log',lambda *a,**kw:None):
            results.append(fn(model,Path(tmp)))
    sources(root)
    with Path(sys.argv[3]).open('x') as out:
        json.dump(dict(release=release,capture=r.CAPTURE,cases=results,
                       scope='Real unsigned keeper and new journals. Modeled RPC, clocks, roles and receipts.'),
                  out,indent=2,sort_keys=True)
    print('Reconciled',len(results),'branches')
