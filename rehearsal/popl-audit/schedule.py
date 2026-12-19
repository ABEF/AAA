"""Exercise the release's unsigned scheduler at all delay values using synthetic snapshots.
No sender, signing, RPC, journal, receipt or wall-clock qualification.
"""
from pathlib import Path
from unittest.mock import patch
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, need, sources
root = Path(sys.argv[1]).resolve(strict=True)
release = admit(root)
from keeper import monitor as m

ZERO = '0x'+'00'*32
MARK = '0x'+'ab'*32
COOLDOWN = 43200
START = COOLDOWN - 900
BUCKET = 5


def worker():
    k = m.Keeper.__new__(m.Keeper)
    k.rebalance_confirmation = m.RebalanceConfirmation.__new__(m.RebalanceConfirmation)
    k.rebalance_confirmation.version = 3
    k._confirmation_seen_buckets = set()
    k._v12 = True
    k._recovery_refresh_due = k._cycle_error = False
    k.confirmed_reverts = 0
    k.state = {}
    k.max_buckets = 4
    k.save = lambda: None
    k.view = lambda *args: 0  # no operator-directed change
    return k


def scenario(draw, interrupt=None):
    k = worker()
    first = last = 0
    now = START
    counts = 0
    requested = []
    for _ in range(14):
        side = 1
        scheduled = k.state.get(k._confirmation_namespace(),{}).get(str(BUCKET),{}).get('execute_after',0)
        if scheduled and interrupt:
            if interrupt == 'gap':
                now = last + 301
            elif interrupt == 'opposite':
                side = 2
            else:
                side = 0
        # Independent sampled rule, with no delay between simulated reads and recording.
        ready = bool(side==1 and first and now-first >= 600 and now-last<=300 and now>=COOLDOWN)
        status = dict(block_timestamp=now,manual=False,side=side,identity=MARK if side else ZERO,
                      observation_identity=MARK if first else ZERO,observation_side=1 if first else 0,
                      policy_revision=1,duration_seconds=600,maximum_gap_seconds=300,review_hash=MARK,
                      portfolio_control_fingerprint=MARK,portfolio_policy_revision=1,
                      first_seen=first,last_seen=last,ready=ready,earliest_cooldown_at=COOLDOWN,
                      earliest_confirmation_at=first+600 if first else None)
        k._confirmation_status = lambda bucket: status
        k._rebalance_reset_due = k._rebalance_observation_due = None
        k._poll_clock = (now,0)
        with patch.object(m.secrets,'randbelow',lambda n: draw-60):
            due = k._confirmed_rebalance_due(BUCKET,MARK,now)
        if scheduled and interrupt:
            need(not due, 'Stale adjustment')
            if interrupt == 'gap':
                need(k._rebalance_observation_due == BUCKET and not
                     k.state[k._confirmation_namespace()][str(BUCKET)]['execute_after'],'Gap renewal')
            else:
                need(k._rebalance_reset_due == BUCKET and k.state[m.CONFIRMATION_RESETS][str(BUCKET)],
                     'Invalid observation not cleared')
            return
        if due:
            need(ready and now == COOLDOWN+draw and counts>0 and max(requested)<=300,'Unexpected trigger')
            return counts
        if k._rebalance_observation_due:
            need(not first or now-last<=300,'Missed renewal')
            counts += 1
            first = first or now
            last = now
        with patch.object(m.time,'monotonic',return_value=0):
            delay = k.poll_delay(240)
        need(0 < delay <= 240, 'Unexpected polling delay')
        now += delay
        requested.append(now-last)
    raise ValueError('No eligible execution')


if __name__ == '__main__':
    with patch.object(m,'log',lambda *args,**kwargs: None):
        counts = [scenario(n) for n in range(60,301)]
        for fault in ('gap','opposite','inside'):
            scenario(300,fault)
        # Exhaust the previous-delay exclusion mapping, without drawing entropy.
        k = worker()
        with patch.object(m.secrets,'randbelow',lambda n: next(stream)):
            for previous in range(60,301):
                k.state['adjustment_jitter_last_v3'] = {str(BUCKET):previous}
                stream = iter(range(240))
                values = {k._rebalance_delay(BUCKET) for i in range(240)}
                need(values == set(range(60,301))-{previous},'Delay mapping')
        sources(root)
    print(json.dumps(dict(release=release['release'],keeper=release['keeper'],delay_values=len(counts),
                          previous_delay_pairs=241*240,earliest=43260,latest=43500,
                          synthetic_observations=[min(counts),max(counts)],refusals=['gap301','opposite','inside'],
                          scope='Service scheduler only. Synthetic condition snapshots, immediate observations and no inclusion delays.')))
