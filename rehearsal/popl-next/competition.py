"""Run a sender transition while another job needs the nonce. Simulated RPC, no signer."""
from pathlib import Path
import json
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v12-rotation'))
import rotation as r
from keeper import v12_profile
from zzz_ops import state
from zzz_ops.rpc import RpcError


class Competition(r.Model):
    offline = False

    def intent(self):
        item = super().intent()
        if self.case != 'public_harvest':
            b = self.fixture['bucket']
            item.update(key='rebalance:'+str(b),to=self.fixture['contracts']['vault'],
                        data=r.calldata('rebalance(uint256,uint128,uint256)',b,1,self.stamp+180))
        return item

    def call(self, method, params):
        if self.offline:
            r.need(method=='eth_getTransactionReceipt' and params==[self.txhash], 'Competing request')
            raise RpcError('Receipt service unavailable')
        return super().call(method,params)


def run(m, root, replaced):
    old,new = root/'old',root/'fresh'
    old.mkdir()
    new.mkdir()
    cfg = m.config(old,r.OLD)
    other = m.config(new,r.NEW)
    k = r.reader(cfg,m,init=True)
    b = m.fixture['bucket']
    key = str(b)
    r.need(k.maintenance['compound'] and k.maintenance['harvest'],'Missing competing jobs')
    p = m.intent()
    # The current sender already needs to clear a bad sample as well as recover its paid intent.
    k.state['pending'] = p
    k.state[r.monitor.CONFIRMATION_RESETS] = {key:True}
    k.save()
    path = k.path
    raw = r.read(path)
    m.approved = None
    m.height = 110
    m.poll = 'absent'
    m.calls.clear()
    m.offline = True
    for offline,receipt,status in [(True,'absent','error'),(False,'absent','awaiting_receipt'),
                                    (False,'wrong_sender','error'),(False,'included','awaiting_receipt')]:
        k = r.reader(cfg,m)
        m.offline,m.poll = offline,receipt
        k.run_cycle()
        r.check_status(k,status)
        r.need(r.read(path)==raw and not m.authority_reads and not m.simulated,
               'Partial settlement or competing simulation')
    delay = k.poll_delay(240)
    r.need(0<delay<=60,'Unbounded receipt wait')
    m.height = 111
    m.nonces[r.OLD] = (1,1)
    write = state.atomic_json

    def cut(file,*args,**kwargs):
        r.need(Path(file)==path,'Unexpected write target')
        if replaced:
            write(file,*args,**kwargs)
        raise OSError('synthetic write interruption')

    with patch.object(state,'atomic_json',cut):
        try:
            k.run_cycle()
        except OSError as exc:
            r.need(str(exc)=='synthetic write interruption','Unexpected file error')
        else:
            raise ValueError('Journal failure did not stop worker')
    r.check_status(k,'halted')
    r.need((r.read(path)!=raw)==replaced,'Bad atomic boundary')
    k = r.reader(cfg,m)
    if not replaced:
        k.run_cycle()
        r.check_status(k,'degraded')
    _,paid,gas = r.TERMINAL[m.case]
    fee = 7*gas
    clocks = {'harvest:'+key:m.stamp} if paid else {}
    if m.case=='before':
        clocks[p['key']]=m.stamp
    retry = {} if paid else {p['key']:m.stamp+3600}
    saved = r.read(path)
    book = json.loads(saved)
    r.need(not m.simulated and not m.authority_reads and book['last']==clocks and
           book.get('retry_after',{})==retry and book['spent']=={r.day(m.stamp):fee}
           and book['pending'] is None and book['next_nonce']==1 and
           book[r.monitor.CONFIRMATION_RESETS]=={key:True} and
           book['receipt_anchor']==dict(number=100,hash=r.marker('block'),timestamp=m.stamp,nonce=0),
           'Receipt, clocks, reset or accounting mismatch')
    calls = m.calls['eth_getTransactionReceipt']
    k = r.reader(cfg,m)
    k.run_cycle()
    r.check_status(k,'error')
    r.need(m.calls['eth_getTransactionReceipt']==calls and not m.simulated and
           m.authority_reads[-1]==r.OLD and r.read(path)==saved,'Revocation or double charge')
    r.reject(lambda:r.reader(dict(cfg,sender=r.NEW),m),'[journal_envelope]')
    m.approved = r.NEW
    m.nonces[r.NEW] = (0,1)
    r.reject(lambda:r.reader(other,m,init=True),'Used keeper')
    m.nonces[r.NEW] = (0,0)
    fresh = r.reader(other,m,init=True)
    fresh.run_cycle()
    r.check_status(fresh,'dry_run_v2')
    r.need(m.authority_reads[-1]==r.NEW and m.simulated and fresh.state['next_nonce']==0 and
           fresh.state['pending'] is None and not fresh.state['spent'] and r.read(path)==saved,
           'Sender contamination')
    return dict(order=m.case,interrupted_after_write=replaced,delay=delay,cost_wei=fee,
                action=p['key'].split(':')[0],clocks=sorted(x.split(':')[0] for x in clocks),
                retry_seconds=0 if paid else 3600,old_reset_retained=True,
                old_nonce=1,new_nonce=0,new_simulations=len(m.simulated),rpc_count=m.calls.total())


def main():
    raw = r.read(Path(sys.argv[1]))
    pins = v12_profile.source_hashes()
    r.need(len(pins)==38 and r.sha(r.encode(pins))==r.PIN and r.sha(raw)==r.CAPTURE, 'Source or model')
    f = json.loads(raw)
    clock = SimpleNamespace(time=lambda:f['stamp'],monotonic=time.monotonic)
    rows = []
    with patch.object(r.monitor,'time',clock), patch.object(r.health,'time',clock), \
         patch.object(r.rebalance_confirmation,'time',clock), patch.object(r.monitor,'log',lambda *a,**kw:None):
        for case in ('before','after','public_harvest'):
            for replaced in (False,True):
                with tempfile.TemporaryDirectory() as folder:
                    rows.append(run(Competition(f,case),Path(folder),replaced))
    print(r.encode(dict(keeper=r.PIN,fixture=r.CAPTURE,cases=rows)).decode('ascii'))


if __name__=='__main__':
    main()
