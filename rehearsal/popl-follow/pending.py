"""Interrupt the final journal write with a real adjustment schedule still in flight."""
from pathlib import Path
import json
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from recovery import release, root, need, monitor, sources, sample, schedule
sys.path.insert(0,str(HERE.parent/'v12-keeper-faults'))
from outages import Model


def check(m, action, reverted, replaced):
    m.restart(init=True)
    b = 7
    base = m.now - (300 if action=='rebalance' else 240)
    schedule(m.k,b,base)
    if action=='rebalance':
        need(sample(m.k,b,m.now,base-600,base+240,base), 'Replacement not due')
    else:
        need(not sample(m.k,b,m.now,base-600,base,base) and m.k._rebalance_observation_due==b,
             'Observation not due')
    # Renewal included just too late, or a full adjustment included before expiry.
    m.seed(action, 61 if action!='rebalance' else 90, 100000 if action!='rebalance' else 8000000,
           paid_revert=reverted)
    m.restart()
    m.poll('awaiting_receipt')
    m.now = m.included + 10
    m.poll('awaiting_receipt')
    need(set(m.calls) <= {'eth_getTransactionReceipt','eth_getBlockByNumber','eth_getTransactionByHash'},
         'Competing work before final confirmation')
    m.now += 1
    m.interrupt(after_replace=replaced)
    if not replaced:
        m.poll('degraded', unchanged=False)
    m.booked()
    state = m.k.state
    expected = {} if reverted else {m.key:m.included}
    if not reverted and action=='rebalance':
        expected['harvest:7'] = m.included
    need(state['last']==expected and state.get('retry_after',{})==
         ({m.key:m.included+3600} if reverted else {}), 'Receipt clocks')
    need(not sample(m.k,b,m.now,base-600,m.included,base) and
         m.k._rebalance_reset_due==b and not m.k.state[m.k._confirmation_namespace()] and
         m.k.state[monitor.CONFIRMATION_RESETS].get('7'), 'Stale adjustment survived restart')
    m.restart()
    need(m.k.state['spent']==m.expected and m.k.state['next_nonce']==1 and
         m.k.state[monitor.CONFIRMATION_RESETS].get('7'),'Duplicate charge or lost reset')
    return dict(action=action,reverted=reverted,interrupted_after_replace=replaced,
                booked=m.receipts,clocks=sorted(expected),reset=True,spent=m.expected)


if __name__=='__main__':
    runs = []
    for action in ('rebalance','rebalance_observation'):
        for reverted in (False,True):
            for replaced in (False,True):
                with tempfile.TemporaryDirectory() as tmp:
                    m = Model(Path(tmp))
                    clock = SimpleNamespace(time=lambda:m.now,monotonic=lambda:m.now)
                    with patch.object(monitor,'time',clock), patch.object(monitor,'log',lambda *a,**kw:None):
                        runs.append(check(m,action,reverted,replaced))
    sources(root)
    with Path(sys.argv[2]).open('x') as out:
        json.dump(dict(release=release,cases=runs,
                       scope='Unsigned synthetic receipts. Temporary journals only. No process or power loss.'),
                  out,indent=2,sort_keys=True)
    print('Recovered',len(runs),'receipt and persistence combinations')
