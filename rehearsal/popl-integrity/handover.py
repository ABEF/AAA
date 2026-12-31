"""Guarded release projections with synthetic Access, Policy2 and module history.
No live getter, external bytecode, wallet, signer or provider acceptance is inferred.
"""
from pathlib import Path
import json
import sys
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tests_python.test_v12_preseal import (Composition, observer as obs, fixtures, calldata,
    keccak256, signature, word, words, create_address, review, policy)
from zzz_ops import deployment_plan as D, opensea_drop as drop, guarded_v12, v12_authority
from zzz_ops.preseal_plan import NATIVE_DEPENDENCIES
from zzz_ops.work_budget import Budget, request_scope

def need(ok,why):
    if not ok: raise ValueError(why)

def setup(capsule):
    build=D.Artifacts(build_profile=D.GUARDED_BUILD_PROFILE,source_capsule=capsule)
    f=fixtures.V12Observation()
    f.royalty_code=bytes.fromhex(build.contract('ZZZRoyaltyRewards')[1]['evm']['bytecode']['object'])
    addr=fixtures.addr
    f.plan=p=obs['template']()
    for i,(k,r) in enumerate(p['contracts'].items(),1):
        r.update(address=addr(i),runtime_keccak256=signature(k))
    p.update(build=build.profile,genesis_hash='0x'+'11'*32,minimum_confirmations=2,bootstrap=addr(100),
        governance=addr(101),mint_paused=True,protocol_paused=True,content_uri='ar://'+'A'*43+'/test/',
        observed_block=dict(number=50,hash='0x'+'33'*32,timestamp=50),
        sale_revision=1,helper_revision=7,mint_end_revision=1)
    p['contracts']['access']['address']=create_address(p['bootstrap'],0)
    f.manifest=drop.prepare(dict(schema=1,chain_id='4663',nft_contract=p['contracts']['nft']['address'],
        seadrop=D.SEADROP,seadrop_runtime_keccak256=D.SEADROP_HASH,creator_payout_address=addr(102),
        fee_bps='250',fee_recipient=addr(103),mint_price_wei='50000000000000000',
        public_wallet_limit='4',max_batch='4',allowed_payers=[addr(107),addr(108)],
        team=[dict(address=addr(105),quantity='20')],allowlist=[addr(106)],
        team_window=dict(start='100',end='199'),allowlist_window=dict(start='200',end='299'),
        public_window=dict(start='300',end='399'),release_unused_team_to_public=False,
        review_notes_sha256='3'*64,source_sha256=drop.source_identity(source_capsule=capsule)),source_capsule=capsule)
    p['manifest_review_hash']=f.manifest['review_hash']
    c=Composition()
    c.fixture,c.source,c.build,c.manifest=f,capsule,build,f.manifest
    c.setUp()
    graph=c.plan['bindings_plan']
    pins=guarded_v12.project(build,c.a)
    need(len(pins)==39,'Missing runtime')
    records=c.base['contracts']|graph['contracts']
    for k,h in pins.items():records[k]['runtime_keccak256']=h
    for k,(target,h) in NATIVE_DEPENDENCIES.items():
        need(records[k]['address']==target,'Native address')
        records[k]['runtime_keccak256']=h
    # Patch the two immutable factory addresses into the real Access template.
    obj=build.contract('ZZZAccessController')[1]
    code=bytearray.fromhex(obj['evm']['deployedBytecode']['object'])
    mapping=json.loads((ROOT/'rehearsal/v12-guard-graph/graph.json').read_bytes())
    for name,offsets in mapping['instances']['access']['offsets'].items():
        for start in offsets:
            code[start:start+32]=bytes.fromhex(word(c.a[guarded_v12.LABELS[name]])[2:])
    need('0x'+keccak256(bytes(code)).hex()==pins['access'],'Access projection')
    c.rpc.code[c.a['access']]='0x'+code.hex()
    c.logs.history['events'][18]['data']=pins['protocol_policy']
    for row in c.logs.extra_events:
        if row['address'] in (c.a['activation_assets'],c.a['migration']):
            row['data']=words(records['zzz']['runtime_keccak256'],7)
    a,_,_=obs['graph_inputs'](graph,c.manifest,capsule)
    need(a==c.a,'Role map')
    return c

def campaign(c,out):
    log=c.logs
    grant='KeeperChanged(address,bool)'
    guard='GuardianChanged(address,bool)'
    propose='GovernanceProposed(address,address)'
    accept='GovernanceAccepted(address,address)'
    temp=fixtures.addr(701)
    account=c.a['access']
    actor=fixtures.addr(702)
    for who in (temp,actor):
        for getter in ('keepers','guardians'):
            c.rpc.rows[account,calldata(getter+'(address)',who)]=word(0)
    # One discarded nominee, a two-step handover and handback, and a temporary
    # account holding two independently revocable roles.
    for i,(name,who,flag) in enumerate(((grant,temp,1),(guard,temp,1),(grant,temp,0),(guard,temp,0))):
        log.add(40+i,name,word(who),data=word(flag))
    for j,(fn,src,dest) in enumerate(((propose,log.governance,temp),(propose,log.governance,actor),
                  (accept,log.governance,actor),(propose,actor,log.governance),(accept,actor,log.governance))):
        log.add(44+j,fn,word(src),word(dest))
    # A separate mint-proceeds nomination crosses the handover and is cancelled.
    recipient=c.plan['module_history']['initial_mint_recipient']
    rolling=bytes.fromhex(policy.genesis_hash(c.a,recipient)[2:])
    for n,recipient_next in enumerate([int(temp,16),0],1):
        height=44 if n==1 else 47
        log.extra_events.append(dict(address=c.a['protocol_policy'],transactionHash=word(10000+height),
            blockHash=word(20000+height),blockNumber=hex(height),transactionIndex='0x0',logIndex='0x1',
            topics=[signature('MintRecipientProposed(address,address,uint64,bytes32)'),word(recipient),
                    word(recipient_next)],data=words(n+1,19)))
        value=keccak256(bytes.fromhex(words(5*10**16,recipient,recipient_next,n+1,19)[2:]))
        rolling=keccak256(rolling+b'MINT_RECIPIENT_PROPOSE'.ljust(32,b'\0')+n.to_bytes(32,'big')+value)
    c.base.update(sale_revision=3)
    c.base['policy2'].update(configuration_revision='2',configuration_hash='0x'+rolling.hex())
    c.plan['module_history']['events']=deepcopy(log.extra_events)
    c.plan['authority_history']=deepcopy(log.history)
    graph=c.plan['bindings_plan']
    creation=c.build.contract('ZZZAccessController')[1]['evm']['bytecode']['object']
    queries=review.module_queries(c.build,c.a,obs['INSTANCES'])
    need(set(queries[0]['address'])=={c.a[r] for r in obs['INSTANCES'] if r!='access'},'History coverage')
    def live_access():
        with request_scope(Budget(seconds=60,calls=256,posts=512)):
            reader=c.logs_reader()
            result=v12_authority.observe(reader,graph,c.a,c.plan['authority_history'],creation)
            reader.finish()
            return result
    access=live_access()
    with request_scope(Budget(seconds=60,calls=256,posts=512)):
        reader=c.logs_reader()
        modules=review._history_module_pass(reader,c.plan,c.a,c.manifest,queries,access)
        reader.finish()
    review.consistent_history(log.history['events'],log.extra_events)
    need(access['governance_acceptances']==2 and modules['policy_event_count']==2,'Missing rotation')
    refused=[]
    def reject(label,fn,reason):
        try:fn()
        except ValueError as exc:
            need(reason in str(exc),'Wrong refusal '+label+' '+str(exc))
            refused.append(label)
        else: raise ValueError('Accepted '+label)
    # Replay isolated reviewed deltas against the authenticated positive branch.
    def replay(events):
        reader=c.logs_reader()
        return v12_authority._replay(reader,graph,c.a,events,(log.governance,log.keeper,log.guardian))
    rows=log.history['events']
    for idx,tag in [(22,'forgotten keeper'),(23,'forgotten guardian')]:
        reject(tag,lambda:replay(rows[:idx]+rows[idx+1:]),'unexpected grants')
    reject('pending governance',lambda:replay(rows[:-1]),'final authority')
    reject('superseded nominee',lambda:replay(rows[:26]+[dict(rows[26],topics=[signature(accept),
          word(log.governance),word(temp)])]),'governance acceptance')
    for who in (temp,actor):
        for getter in ('keepers','guardians'):
            key=account,calldata(getter+'(address)',who)
            c.rpc.rows[key]=word(1)
            reject('stale '+getter+' on '+('former governor' if who==actor else 'revoked account'),
                   lambda:replay(rows),'grant readback')
            c.rpc.rows[key]=word(0)
    old=log.tx['input']
    log.tx['input']=old[:-192]+word(temp)[2:]+old[-128:]
    reject('governance constructor drift', live_access,'governance predecessor')
    log.tx['input']=old
    nominal=deepcopy(c.base)
    nominal.update(sale_revision=2)
    nominal['policy2']['configuration_revision']='1'
    reject('uncancelled proceeds nomination',lambda:policy.verify(log.extra_events[-2:-1],
            c.a,nominal,c.manifest,recipient),'sale state')
    reject('premature seal',lambda:replay(rows+[dict(rows[-1],topics=[signature('SystemSealed()')])]),
           'Unexpected Access event')
    result=dict(profile=c.build.profile,projected_instances=39,access=access,modules=modules,
                refused=refused,production_approved=False,scope='Guarded ABI, runtime projections, synthetic constructor, grants and receipt history. Independent history passes only. No live runtime, wallet, external dependency or seal qualification.')
    with out.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,sort_keys=True,indent=2)
        stream.write('\n')
    print('Guarded roles, two authority changes and',len(refused),'refusals')

if __name__=='__main__':campaign(setup(Path(sys.argv[1]).resolve()),Path(sys.argv[2]))
