"""Focused RC1 preflight cross-checks, synthetic getter replies only."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'cache-popl-release-pub16/vault-rc1'
PINS = {
 'rehearsal/popl-offline/rc_holder_check.py':'536e616b0f4440fdfc5d33465a4b12b793d1341203a8d2b82032313d97a3cf23',
 'zzz_ops/holder_approvals.py':'9f7fbd1749db122643b12f96d2423584305c8422027bdecc268368d1142eec20',
 'zzz_ops/holder_preflight.py':'76398ef0b6f297ac2de19195f2a30d927d900005f9b84a88ec37be93aa9327ea',
 'zzz_ops/v12_authority.py':'9b71b8056031d08ed3d1dffeeaf6c5fbe46c716af239cbd227d0ea60205263a1',
 'zzz_ops/v12_preseal.py':'7dbec3c567906121de7be7882035a7f80e2654fa1840eb7b77ae1e79cf27ebac',
 'scripts/inventory-nft-holders.py':'7557d099d5a5084bf731bbe53d1db1a6d581b6bf2dc09335775cd141438735a7',
 'tests_python/test_holder_approvals.py':'8837e8b6c924184aae95552791095ada184db1f312d5fd9c352becc853d5c1d1',
 'tests_python/test_holder_preflight.py':'6950d19596b73c7c80da05b33c44554fa1fd359ea6099daced615fb0e5bd2c97',
 'tests_python/test_holder_inventory_input.py':'ae9d3461aa59d88bf931edfdc743965ff56b384a262737be72bbccbfc2523261'
}


def need(ok):
    if not ok:
        raise ValueError('Holder check fixture')


def sha(file):
    return sha256(file.read_bytes()).hexdigest()


def write(path,data):
    with path.open('xb') as f:
        f.write((json.dumps(data,sort_keys=True,indent=2)+'\n').encode())
    return dict(file=path.name,sha256=sha(path))


def run(out):
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and out.parent==LAB
         and out.resolve()==out and re.fullmatch('hld43[a-z0-9-]+',out.name))
    need(all(sha(ROOT/k)==v for k,v in PINS.items()))
    out.mkdir(mode=0o700)
    sys.path.insert(0,str(HERE))
    import rc_holder_check as tool
    from tests_python.test_holder_approvals import PairRPC, FakeRPC, addr, encoded, rehash
    grants,inv = tool.grants,tool.inventory
    def rpc(stage,cursor=8,count=7,operators=False,escrow=False):
        if stage=='plan':
            q=FakeRPC(count)
        else:
            q=PairRPC(count,cursor)
        q.chain=q.cfg['chain_id']=31337
        height=dict(plan=92,frozen=100,commit=100,abort=101)[stage]
        q.head=height+12
        q.header.update(number=hex(height),timestamp=hex(height+900),hash=encoded(height+1200))
        q.cfg.update(block_number=height,block_hash=q.header['hash'])
        for n in (2,4):
            q.set(addr(n),'artworkOrderHash()',int(tool.ORDER,16))
        if not escrow:
            q.codes[addr(11)]=q.codes[addr(12)]='0x'
        if stage!='plan':
            q.freeze()
            if stage=='abort':
                q.set(addr(5),'phase()',6)
                q.set(addr(6),'phase()',7)
                q.set(addr(3),'canonicalState()',4)
            elif stage=='commit':
                q.set(addr(6),'phase()',2)
            if operators:
                for operator in range(90,116):
                    q.grant(4,10,operator,True)
                    q.grant(4,10,operator,False)
        return q

    def ordinary(q):
        return [inv.scan_page(q,q.cfg,first=o,limit=4) for o in (5,1)]

    def fixture(stage='commit',cursor=8,escrow=False,operators=False,pending=False):
        first=rpc('plan',escrow=escrow)
        before=rpc('frozen' if stage=='abort' else stage,cursor,escrow=escrow)
        last=rpc(stage,cursor,operators=operators,escrow=escrow)
        other=rpc(stage,cursor,operators=operators,escrow=escrow)
        if pending:
            for q in (last,other):
                q.grant(4,11,166,True)
                q.set(addr(2),'getApproved(uint256)',123,700)
        a,b=ordinary(first),ordinary(before)
        h,h2=[grants.discover(q,q.cfg,10) for q in (last,other)]
        records=[]
        for start in (1,4,7):
            def scan(i):
                return grants.scan(last,last.cfg,h,first=start,limit=3,part=i,aborting=stage=='abort')
            one=scan(1)
            records.extend([one]+[scan(part) for part in range(2,one['parts']+1)])
        return dict(schema=1,operation='finishAbort' if stage=='abort' else 'commit',chain_id=31337,
                    source_creation=10,destination_creation=20,planning=a,frozen=b,history=h,
                    corroborating_history=h2,approvals=records[::-1],planning_snapshot=inv.digest(a[0]['snapshot']),
                    frozen_snapshot=inv.digest(b[0]['snapshot']),final_snapshot=inv.digest(records[0]['inventory']['snapshot']))

    cases=[]
    def expect(name,m,*reasons):
        try:
            checks=tool.compare(m)
            result=checks['holds']
            need((not result)==(checks['result']=='files_match'))
        except tool.Hold as issue:
            result=[str(issue)]
        need(list(reasons)==result)
        cases.append(dict(case=name,holds=result))

    ready=fixture(operators=True)
    abort=fixture('abort',2)
    incomplete=fixture('frozen',2)
    all_ids=fixture('frozen',8)
    expect('independent repagination, 26 revocations with repeated owners',ready)
    expect('abort after single ID imported',abort)
    expect('abort before header',fixture('abort',0))
    expect('abort after header only',fixture('abort',1))
    expect('abort after full ID import',fixture('abort'))
    expect('partial importer',incomplete,'import_incomplete')
    expect('all IDs before complete import',all_ids,'import_incomplete')
    expect('escrow and delegated owner',fixture(escrow=True),'owner_release_review')
    expect('source token and destination operator grant',fixture(pending=True),'token_grants','operator_grants')

    for field,new,code in [('owner',addr(21),'before_freeze_owner'),('token_id','5555','before_freeze_token')]:
        m=deepcopy(ready)
        page=m['planning'][0]
        row=page['rows'][0]
        if field=='owner':
            info=page['owners'].pop(row['owner'])
            page['owners'][new]=dict(info,owner=new)
        row[field]=new
        rehash(page)
        need(inv.summarize(m['planning'])['complete'])
        expect('individually complete, planning '+field+' changed',m,code)
    m=deepcopy(ready)
    m['planning']=ordinary(rpc('plan',escrow=True))
    expect('owner stable but code changed',m,'before_freeze_owner_code')
    conflict=deepcopy(ready)
    page=conflict['frozen'][0]
    row=page['rows'][0]
    info=page['owners'].pop(row['owner'])
    page['owners'][addr(55)]=dict(info,owner=addr(55))
    row['owner']=addr(55)
    rehash(page)
    expect('same anchor owner disagreement',conflict,'after_freeze_owner')
    m=deepcopy(ready)
    m['corroborating_history']['events'].pop()
    expect('truncated history',m,'history_disagreement')
    m=deepcopy(ready)
    m['corroborating_history']['events'][0]['removed']=True
    expect('reorg log',m,'history_replay')
    m=deepcopy(ready)
    m['destination_creation']=100
    expect('log before deployment',m,'precreation_grant')
    m=deepcopy(ready)
    m['source_creation']=9
    expect('history begins late',m,'history_start')
    m=deepcopy(ready)
    m['approvals'].pop()
    expect('missing operator part',m,'approval_slices')
    m=deepcopy(ready)
    m['approvals']=[p for p in m['approvals'] if p['inventory']['first']!=4]
    expect('missing ordinal group',m,'missing_permission_ordinals')
    m=deepcopy(ready)
    m['planning'].pop()
    expect('incomplete planning',m,'missing_inventory_ordinals')
    m=deepcopy(ready)
    m['final_snapshot']='1'*64
    expect('stale final pin',m,'final_snapshot')
    m=deepcopy(ready)
    for p in m['frozen']:
        p['snapshot']['block_hash']=encoded(909)
        rehash(p)
    m['frozen_snapshot']=inv.digest(m['frozen'][0]['snapshot'])
    expect('different anchor',m,'mixed_commit_anchors')
    m=deepcopy(abort)
    m['frozen']=ready['frozen']
    m['frozen_snapshot']=ready['frozen_snapshot']
    expect('fully imported before cancellation regressed',m,'cancelled_import_regressed')
    expect('wrong requested operation',dict(abort,operation='commit'),'approval_slices')

    # Demonstrate the narrower existing result without asserting it gave approval.
    for m in (incomplete,conflict):
        owners=inv.summarize(m['frozen'])
        report=grants.summarize(m['approvals'],m['history'])
        need(owners['complete'] and not owners['unresolved_contract_holders'] and
             report['inventory']['complete'] and not report['inventory']['unresolved_contract_holders']
             and not report['per_token'] and not report['collection_wide'] and not report['release_approved'])
    cli=[]
    def command(name,record,expected,mutate=None):
        folder=out/name
        folder.mkdir()
        private=deepcopy(record)
        for key in ('planning','frozen','approvals'):
            private[key]=[write(folder/f'{key}{i}.json',v) for i,v in enumerate(private[key])]
        for key in ('history','corroborating_history'):
            private[key]=write(folder/f'{key}.json',private[key])
        if mutate:
            mutate(private)
        review=folder/'private.json'
        pin=write(review,private)['sha256']
        result=subprocess.run([sys.executable,'-I','-B',str(HERE/'rc_holder_check.py'),
                     '--review',str(review),'--review-sha256',pin],timeout=30,stdin=subprocess.DEVNULL,
                     capture_output=True)
        need(result.returncode==expected and addr(10).encode() not in result.stdout+result.stderr)
        if expected==1:
            need(not result.stdout and b'Invalid review' in result.stderr)
        else:
            report=json.loads(result.stdout)
            need(report['offline_only'] and not report['release_approved'] and not report['funding_verified'] and
                 not report['canonical_state_verified'] and not report['history_complete_verified'] and
                 report['review_sha256']==pin and bool(report['holds'])==(expected==2))
        cli.append([name,expected])
    command('commit',ready,0)
    command('partial-abort',abort,0)
    command('partial-commit',incomplete,2)
    command('conflicting-owner',conflict,2)
    command('approval-file-pin',ready,1,lambda d:d['history'].update(sha256='0'*64))
    command('same-history-file',ready,1,lambda d:d.update(corroborating_history=d['history']))
    command('parent-path',ready,1,lambda d:d['history'].update(file='../history.json'))
    need(all(sha(ROOT/k)==v for k,v in PINS.items()))
    result=dict(script=sha(Path(__file__)),pins=PINS,cases=cases,cli=cli,release_approved=False,
                public_transactions=0,deployment=False,sealing=False,production_approved=False,
                scope='New reconciliation controls only. Seven synthetic NFT IDs, three repeated owners, '
                      'independently constructed equivalent synthetic histories. No live RPC, log completeness, '
                      'escrow release, permissions after observation, backing, or cutover authority proved.')
    write(out/'result.json',result)
    print('Holder comparisons and file controls passed.',len(cases),len(cli))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output.absolute())
