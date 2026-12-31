"""A successful reset must retire an already eligible window. Projected calls only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exercise import run, need, address, CONF, STAMP, DAY, move, rebalance, number, rights, merge

def check(s):
    s.start()
    old,new,revoked = (address(0xa01350+i) for i in range(3))
    need(all(x not in s.accounts for x in (old,new,revoked)),'Occupied fixture key')
    b=s.bucket
    def grant(who,on):
        s.step('grant' if on else 'revoke',s.tx(s.gov,'access','setKeeper(address,bool)',number(who),on))
        need(s.one('access','keeperAuthorized(address)',number(who))==on,'Grant mismatch')
    def send(who,fn):
        return s.tx(who,CONF,fn+'(uint256)',b)
    def row():
        return s.get(CONF,'observations(uint256)',b)
    def ready():
        return s.one(CONF,'ready(uint256)',b)
    def sample(who,second,first):
        if s.stamp<STAMP+DAY+second:s.advance(DAY+second)
        value,_=s.step('sample',send(who,'observe'))
        want=int(second-first>=600)
        need(row()[1:]==[STAMP+DAY+first,s.stamp,1] and value==[want] and ready()==want,
             'Window or side drift')
    grant(old,1)
    grant(s.gov,0)
    move(s,1,1,1)
    before=s.group_now()
    for sec in (0,240,480,600):sample(old,sec,0)
    expired=row()
    grant(old,0)
    grant(new,1)
    need(row()==expired and ready()==1,'Revocation alone should not clear on-chain samples')
    for actor in (old,revoked):
        for method in ('observe','resetObservation'):
            s.reject('unauthorized '+method,send(actor,method),'Unauthorized')
        s.reject('unauthorized adjustment',{**rebalance(s),'from':actor},'Unauthorized')
    s.advance(DAY+660)
    s.step('pause',s.tx(s.gov,'access','setPaused(bool)',1))
    _,clear=s.step('clear while paused',send(new,'resetObservation'))
    need(s.events(clear,CONF,'ObservationReset(uint256,uint8)')==[[b,5]] and row()==[0]*4,
         'Missing explicit incident clear')
    s.reject('paused renewal',send(new,'observe'),'Paused')
    s.step('resume',s.tx(s.gov,'access','setPaused(bool)',0))
    need(not ready() and row()==[0]*4,'Pause exit resurrected samples')
    for sec in (661,901,1141,1260,1261):
        sample(new,sec,661)
        if sec==1260:
            s.reject('599 seconds after clear',{**rebalance(s),'from':new},'InvalidState')
    s.advance(DAY+1441)
    need(ready() and s.group_now()==before,'Eligibility changed or LP moved')
    _,tx=s.step('fresh eligible replacement',{**rebalance(s),'from':new})
    # Isolated actors start absent. Only the four old calls and seven new calls
    # may add accounts. Keep every changed storage slot in the rights check.
    extra=set(s.state)-set(s.accounts)
    need(extra=={old,new} and all(set(s.state[x])=={'nonce'} and
         int(str(s.state[x]['nonce']),0)==n for x,n in [(old,4),(new,7)]),'Actor deltas')
    original={**s.accounts,old:{'storage':{}},new:{'storage':{}}}
    after=rights.check(merge(original,s.state),s.ctx,s.active)
    need(s.group_now()[1]!=before[1] and s.last_rights==after and not ready(),
         'Replacement or rights')
    s.results['rotation']=dict(old_ready_after_rotation=True,explicit_reset_reason=5,
        cleared_while_paused=True,new_samples=[0,240,480,599,600],guarded_replacement_at=780,
        fresh_authority=True,active=999,rights=s.last_rights['rights_sha256'],
        scope='Projected V12 calls and elapsed lab time. No real receipt, signer or inclusion.')
if __name__=='__main__':run(check)
