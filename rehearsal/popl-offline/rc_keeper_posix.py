"""Pack fresh synthetic inputs for the POSIX keeper restoration drill.

Only the exact receiver file and kit.json travel. The untrusted transfer must
be checked separately against the local hashes. Neither this lab nor the mock
fencing witness can authorize a live keeper restart.
"""
from argparse import ArgumentParser
import base64
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import secrets
import sys
import time

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]/'cache-popl-release-pub16/vault-rc1'
FIXTURE = '2cf7b81cdd9f9ba0c7c86eab3be0520f03fcd80ff76e51fc36aaa33ce5814381'
RECEIVER = '7f10eb3b756d22b2c42397102821b31557a5dad6d65367555c3a4f836f75d6dc'


def need(valid, message):
    if not valid:
        raise ValueError(message)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def emit(path, content):
    with path.open('xb') as f:
        f.write(content)
    path.chmod(0o600)
    need(path.read_bytes()==content,'copy')


def run(out):
    helper,worker = HERE/'rc_kept.py', HERE/'rc_keeper_posix_receive.py'
    need(sha(helper)==FIXTURE and sha(worker)==RECEIVER,'private input')
    fixture = runpy.run_path(str(helper))
    checker = runpy.run_path(str(worker))
    compact,digest,review = checker['compact'],checker['digest'],checker['reviewed']
    origin = out/'source'
    origin.mkdir(mode=0o700)
    config, _, pending = fixture['fixture'](origin)
    from keeper import recovery_bundle as recovery, v12_profile
    from zzz_ops.abi import calldata
    capsule,write = fixture['CAPSULE'],fixture['write']
    image = capsule/'release/popl.json'
    sources = v12_profile.source_hashes()
    need(len(sources)==38 and not {'keystore','password_file','rpc_url'} & set(config),'inventory')
    cfg = dict(config,state_path='journal.json',health_path='health.json',lock_path='unused.lock')
    cfgfile = origin/'unsigned.json'
    write(cfgfile,cfg)
    need(sha(cfgfile)==checker['CONFIG'] and sha(image)==checker['MANIFEST'],'release pins')
    at = int(time.time())
    day = datetime.fromtimestamp(at,timezone.utc).date().isoformat()
    pending['pending'].update(key='harvest:7', to=config['contracts']['vault'], day=day,
                              data=calldata('collectFees(uint256,uint256)',7,at+180))
    pending['receipt_anchor']['timestamp'] = at-100
    pending.update(last={'harvest:7':at-3800},spent={day:12345})
    write(origin/'runtime/journal.json',pending)
    package = origin/'package'
    m, pin = recovery.backup(cfgfile, package, working_directory=origin/'runtime', now=at)
    need(pin==sha(package/'manifest.json') and m['created_at']==at and
         m['source_files_sha256']==sources and m['pending_summary']['present'],'backup')
    recovery.verify(package,pin,cfgfile,minimum_created_at=at,minimum_next_nonce=8,max_age_seconds=900)
    raw = {'release/'+name:(capsule/name).read_bytes() for name in sources}
    raw.update({'manifest.json':image.read_bytes(), 'unsigned.json':cfgfile.read_bytes(),
                'package/journal.json':(package/'journal.json').read_bytes(),
                'package/manifest.json':(package/'manifest.json').read_bytes()})
    for name in ('manifest.json','unsigned.json','package/journal.json','package/manifest.json'):
        need(not re.search(rb'(?:[a-zA-Z]:[\\/]|/home/|/Users/|https?://)',raw[name]),'host data')
    session = secrets.token_hex(16)
    data = compact(dict(schema=1,synthetic=True,receiver=RECEIVER,session=session,
                        files={name:base64.b64encode(b).decode('ascii') for name,b in raw.items()}))
    kit = digest(data)
    witness = digest(compact(['synthetic-source-stopped',session,kit]))
    need(review(data,kit,witness,RECEIVER)==raw,'wire check')
    for test,p,w,label in ((data,kit,'','synthetic_fence'),(data+b' ',kit,witness,'kit_digest')):
        try:
            review(test,p,w,RECEIVER)
        except checker['Stop'] as e:
            need(str(e)==label,'refusal')
        else:
            raise ValueError('bad input accepted')
    receiver = worker.read_bytes()
    need(digest(receiver)==RECEIVER,'receiver drift')
    emit(out/worker.name,receiver)
    emit(out/'kit.json',data)
    result = dict(input_sha256=kit,fence_sha256=witness,receiver=RECEIVER,created_at=at,
                  kit_bytes=len(data),receiver_bytes=len(receiver))
    need(0<=int(time.time())-at<180,'late export')
    write(out/'result.json',dict(result,scope='synthetic RC1 only',producer=sha(Path(__file__)),
          fixture=FIXTURE, loader=fixture['HELPER'], manifest=sha(image), keeper_sources=fixture['SOURCES'],
          source_count=len(sources),package_sha256=pin,wire_entries=len(raw),
          negative_controls=['kit_digest','synthetic_fence'],production_approved=False,
          deployment=False,sealing=False,submitted_transactions=0))
    print(json.dumps(result,sort_keys=True))


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    target = parser.parse_args().output.resolve()
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'use -I -S -B')
    need(target.parent==LAB and re.fullmatch('kpos42[a-z0-9-]+',target.name),'fresh scratch only')
    target.mkdir(mode=0o700)
    run(target)
