"""Unsigned keeper replacement at an outstanding reset. Disposable journals only."""
from pathlib import Path
import json
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'popl-next'))
from competition import Competition, r, state, RpcError
from zzz_ops.abi import keccak256

need = r.need
RESETS = r.monitor.CONFIRMATION_RESETS
CLEARS = r.monitor.CONFIRMATION_CLEARS
ZERO = '0x'+'0'*64


class Reset(Competition):
    def intent(self):
        item = super().intent()
        b = self.fixture['bucket']
        item.update(key='rebalance_reset:'+str(b),to=self.fixture['contracts']['rebalance_confirmation'],
                    data=r.calldata('resetObservation(uint256)',b))
        return item

    def transaction(self,method):
        tx = super().transaction(method)
        if tx is None:
            return None
        tx['from'] = r.OLD if self.poll=='wrong_sender' else r.NEW
        if method=='eth_getTransactionByHash':
            if self.poll=='wrong_call':
                tx['input']=r.calldata('observe(uint256)',self.fixture['bucket'])
        else:
            tx['gasUsed']=hex(65536)
            if tx['logs']:
                topics=['0x'+keccak256(b'ObservationReset(uint256,uint8)').hex(),
                        '0x'+format(self.fixture['bucket'],'064x')]
                tx['logs']=[dict(tx['logs'][0],address=tx['to'],topics=topics,data='0x'+format(5,'064x'))]
        return tx


def evaluate(k,b,now,observation):
    """Inject only the two market reads; keep reset, scheduling and storage code real."""
    def view(*args):
        need(args==('strategy','rangeUpdatePending(uint256)',b),'Unexpected getter')
        return 0
    def status(bucket):
        need(bucket==b,'Wrong bucket')
        if observation is None:
            raise RpcError('Status offline')
        return dict(block_timestamp=now,observation_identity=observation,manual=False,
                side=1,identity=r.marker('eligible'),observation_side=1,
                duration_seconds=600,maximum_gap_seconds=300,policy_revision=1,
                review_hash=r.marker('policy'),first_seen=0 if observation==ZERO else now-700,
                portfolio_control_fingerprint=r.marker('bound'),portfolio_policy_revision=1,
                ready=observation!=ZERO,earliest_cooldown_at=now-800,earliest_confirmation_at=0)
    with patch.object(k,'view',view),patch.object(k.rebalance_confirmation,'status',status):
        need(not k._confirmed_rebalance_due(b,r.marker('current'),now,force=True),'Reused an old window')


def run(m,root,replaced):
    m.approved=r.NEW
    cfg=m.config(root,r.NEW)
    k=r.reader(cfg,m,init=True)
    b=m.fixture['bucket']
    key=str(b)
    evaluate(k,b,m.stamp-10,r.marker('eligible'))
    need(k._rebalance_reset_due==b and json.loads(r.read(k.path))[RESETS]=={key:True},'Inherited samples')
    # A fixture for a submitted intent, never a request to sign or send.
    p=m.intent()
    k.state['pending']=p
    k.save()
    path=k.path
    raw=r.read(path)
    m.height=110
    for offline,receipt,status in [(True,'absent','error'),(False,'absent','awaiting_receipt'),
            (False,'wrong_sender','error'),(False,'included','awaiting_receipt')]:
        k=r.reader(cfg,m)
        m.offline,m.poll=offline,receipt
        k.run_cycle()
        r.check_status(k,status)
        need(r.read(path)==raw and not m.simulated and not m.authority_reads,'Premature execution')
    m.height=111
    m.nonces[r.NEW]=(1,1)
    m.poll='wrong_call'
    k.run_cycle()
    r.check_status(k,'error')
    need(r.read(path)==raw and not m.simulated and not m.authority_reads,'Wrong transaction accepted')
    m.poll='included'
    k=r.reader(cfg,m)
    write=state.atomic_json
    def cut(file,*args,**kwargs):
        need(Path(file)==path,'Unexpected write')
        if replaced:
            write(file,*args,**kwargs)
        raise OSError('synthetic interruption')
    with patch.object(state,'atomic_json',cut):
        try:
            k.run_cycle()
        except OSError as exc:
            need(str(exc)=='synthetic interruption','Wrong fault')
        else:
            raise ValueError('Missing stop')
    r.check_status(k,'halted')
    need((r.read(path)!=raw)==replaced,'Persistence boundary')
    k=r.reader(cfg,m)
    if not replaced:
        k.run_cycle()
    k=r.reader(cfg,m)
    book=json.loads(r.read(path))
    success=m.case=='before'
    anchor=dict(number=100,hash=r.marker('block'),timestamp=m.stamp,nonce=0)
    need(not m.simulated and not m.authority_reads and book['pending'] is None and book['next_nonce']==1
         and book['spent']=={r.day(m.stamp):65536*7} and book['receipt_anchor']==anchor
         and book['last']==({p['key']:m.stamp} if success else {}),'Settlement')
    now=m.stamp+11
    reads=m.calls['eth_getTransactionReceipt']
    if success:
        need(not book.get(RESETS) and book[CLEARS]=={key:dict(anchor,awaiting_healthy_read=True)},'Acknowledgment')
        try:
            evaluate(k,b,now,None)
        except RpcError as exc:
            need(str(exc)=='Status offline','Wrong outage')
        else:
            raise ValueError('Silent status failure')
        need(json.loads(r.read(path))==book,'Outage lost acknowledgment')
        k=r.reader(cfg,m)
        evaluate(k,b,now,ZERO)
        checks=json.loads(r.read(path))
        need(checks[CLEARS]=={key:dict(anchor,awaiting_healthy_read=False)} and not checks.get(RESETS)
             and k._rebalance_observation_due==b
             and checks[k._confirmation_namespace()][key]['execute_after']==0,'No fresh read')
        # Foreign writes after a healthy read must not be inherited even on the same worker.
        evaluate(k,b,now+1,r.marker('eligible'))
    else:
        need(not book.get(CLEARS) and book['retry_after']=={p['key']:m.stamp+3600},'Revert acknowledgment')
        evaluate(k,b,now,r.marker('eligible'))
    final=json.loads(r.read(path))
    need(final[RESETS]=={key:True} and k._rebalance_reset_due==b and not final.get(k._confirmation_namespace())
         and final['spent']==book['spent'] and final['next_nonce']==1 and not m.simulated and
         m.calls['eth_getTransactionReceipt']==reads,'Lost reset or double charge')
    return dict(success=success,interrupted_after_write=replaced,reset_still_required=True,
                outage_ack_retained=success or None,empty_read_requires_new_samples=success or None,
                foreign_observation_rejected=success or None,receipt_charges=1,retries_after_revert=not success,
                simulated_actions=len(m.simulated),nonce=1)


def main():
    raw=r.read(Path(sys.argv[1]))
    pins=r.v12_profile.source_hashes()
    need(len(pins)==38 and r.sha(r.encode(pins))==r.PIN and r.sha(raw)==r.CAPTURE,'Source or capture')
    f=json.loads(raw)
    clock=SimpleNamespace(time=lambda:f['stamp'],monotonic=time.monotonic)
    rows=[]
    with patch.object(r.monitor,'time',clock), patch.object(r.health,'time',clock), \
         patch.object(r.rebalance_confirmation,'time',clock),patch.object(r.monitor,'log',lambda *a,**kw:None):
        for case in ('before','after'):
            for replaced in (False,True):
                with tempfile.TemporaryDirectory() as folder:
                    rows.append(run(Reset(f,case),Path(folder),replaced))
    with Path(sys.argv[2]).open('xb') as out:
        out.write(r.encode(dict(keeper=r.PIN,fixture=r.CAPTURE,cases=rows)))
    print('Four unsigned interrupted reset outcomes checked')


if __name__=='__main__':
    main()
