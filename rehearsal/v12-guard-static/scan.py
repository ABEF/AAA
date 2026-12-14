"""Internal, offline Slither review of the exact guarded V12 compiler AST.

No compiler, test campaign, runtime configuration, service or network required.
Use fresh private output. The public review is a separate, source-pinned step.
"""
import argparse
import collections
import gzip
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
RELEASE = ROOT/'evidence/v12-guard-release-20261213/INDEX.json'
INDEX = '94dd2831734962bd0fd65fe3ffff195d1d6456fceaff0e272470936fd57f624e'
REBUILD = 'rehearsal/v12-guard-release/rebuild.py'
CONTROLS = {
    'foundry.toml':'1e1c1372260eff6f48d73f914c755a2ecb3feea6e7167769d25d407b43e01f72',
    'package-lock.json':'4f88f4ce04a06f93158e3def09b94414f2093745964e1996f207b180e8cc7a11',
    'slither.config.json':'60d1763e090e182dca4a996b92770b9f9ff40ce0dfa8873fdb93fdf626eaee0f',
    'requirements-slither.lock':'97261a0c3c85406691e72930848dd3ae8fd4fd8ab97b2f1761a4634b5f23f749',
    'scripts/check-slither-review.py':'e6f2ffc19feedf3d8251cb05803426d404b6360a84602865a74603950adb5cd7',
}
ENV = Path('production-readiness-20261014/slither-venv')
PY = ENV/'Scripts/python.exe'
FORGE = Path('foundry-v1.4.4/forge.exe')
SOLC = Path('toolchain-0.8.26/solc.exe')
TOOLS = {
    PY:'82264b3fe4248d1ff3564a0296cbb4a266ef968799bd85902ab5eaaf3e17eb62',
    ENV/'Lib/site-packages/crytic_compile/platform/foundry.py':
        '931faae3a50bf522cfab8c2ac0b636d7d79d62997101ef5f27253ea52c4e03c3',
    FORGE:'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101',
    SOLC:'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67',
}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(body):
    return hashlib.sha256(body).hexdigest()


def write(path, value):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(value,f,sort_keys=True,indent=2)
        f.write('\n')


def pinned(path, expected, limit=1<<20):
    need(path.is_file() and 0 < path.stat().st_size <= limit, 'Input size or file type')
    raw = path.read_bytes()
    need(sha(raw) == expected, 'Digest mismatch '+path.name)
    return raw


def release():
    document = json.loads(pinned(RELEASE,INDEX))
    previous = document['source_and_receipt_sha256']
    for name in (REBUILD,'scripts/prepare-fixed-artwork-source.py','scripts/build-fixed-artwork.py'):
        pinned(ROOT/name,previous[name])
    for name,value in CONTROLS.items():
        pinned(ROOT/name,value)
    return document['local_build']


def setup(build, tools, out):
    pins = release()
    for path,expected in TOOLS.items():
        pinned(tools/path,expected,128<<20)
    rebuild = runpy.run_path(str(ROOT/REBUILD))
    inp, names, controls = rebuild['source']()
    need(controls == pins['controls_sha256'] and sha(inp) == pins['compiler_input_sha256'],
         'Release controls or compiler inputs changed')
    streams = {}
    for key in ('input','output'):
        with gzip.open(build/(key+'.json.gz'),'rb') as f:
            raw = f.read((32<<20)+1)
        need(sha(raw)==pins['compiler_'+key+'_sha256'],'Wrong guarded compiler '+key)
        streams[key] = json.loads(raw)
    compiled = streams['output']['sources']
    ids = {str(row['id']):name for name,row in compiled.items()}
    need(len(ids)==len(names)==101 and set(names)==set(compiled)
         and all(row['ast']['nodeType']=='SourceUnit' for row in compiled.values()),
         'Wrong AST scope')
    out.mkdir(exist_ok=False)
    for name,row in streams['input']['sources'].items():
        path = out/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(row['content'].encode())
    for name in ('foundry.toml','package-lock.json','slither.config.json'):
        (out/name).write_bytes((ROOT/name).read_bytes())
        names[name] = CONTROLS[name]
    (out/'out').mkdir()
    (out/'build-info').mkdir()
    bid = pins['compiler_input_sha256'][:16]
    info = dict(id=bid,language='Solidity',source_id_to_path=ids,_format='ethers-rs-sol-build-info-1',
                solcVersion='0.8.26',solcLongVersion='0.8.26',**streams)
    name = 'build-info/'+bid+'.json'
    body = json.dumps(info,separators=(',',':')).encode()
    (out/name).write_bytes(body)
    names[name]=sha(body)
    return names


def scan(build, tools, out):
    files = setup(build,tools,out)
    def validate():
        for name,value in files.items():
            pinned(out/name,value,32<<20)
        for path,expected in TOOLS.items():
            pinned(tools/path,expected,128<<20)
        release()
    validate()
    keep = ('SystemRoot','WINDIR','SystemDrive','COMSPEC','PATHEXT','TEMP','TMP','USERPROFILE',
            'LOCALAPPDATA','APPDATA','PROGRAMDATA','HOMEDRIVE','HOMEPATH')
    env = {k:os.environ[k] for k in keep if k in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE='1',FOUNDRY_OFFLINE='true',
               PATH=os.pathsep.join((str((tools/FORGE).parent),str((tools/SOLC).parent),'C:/Windows/System32')))
    cli = [str(tools/PY),'-I','-B','-X','utf8']
    versions = subprocess.run(cli+['-c',"import importlib.metadata as m; print(m.version('slither-analyzer'));print(m.version('crytic-compile'))"],
                              cwd=out, env=env,capture_output=True,check=True,timeout=15)
    need(versions.stdout.decode().splitlines()==['0.11.6','0.4.2'],'Wrong analyzer versions')
    args = ['-m','slither','.','--foundry-ignore-compile','--foundry-out-directory','out',
            '--foundry-build-info-directory','build-info','--config-file','slither.config.json',
            '--json','slither.json','--json-types','detectors,compilations','--disable-color']
    start=time.monotonic()
    with (out/'slither.log').open('xb') as log:
        proc=subprocess.run(cli+args,cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT,
                            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),timeout=300)
    # A nonzero findings exit is expected. Require successful structured
    # output and review of every finding separately. Never treat it as clean.
    validate()
    report=out/'slither.json'
    need(0<report.stat().st_size<=128<<20,'Report bound')
    raw=report.read_bytes()
    doc=json.loads(raw)
    findings=doc['results']['detectors']
    need(doc['success'] is True and not doc.get('error') and findings and
         proc.returncode in (0,-1,4294967295), 'Analyzer failure')
    summary=dict(release_sha256=INDEX, input_sha256=release()['compiler_input_sha256'],
                 output_sha256=release()['compiler_output_sha256'], report_sha256=sha(raw),
                 analyzer='Slither 0.11.6 / crytic-compile 0.4.2',exit_code=proc.returncode,
                 detectors=len(findings),impact=dict(collections.Counter(f['impact'] for f in findings)),
                 elapsed_seconds=round(time.monotonic()-start,3),source_count=101,arguments=args,
                 tools={k.name:v for k,v in TOOLS.items()}, controls=CONTROLS,
                 success=True,independent_audit=False,production_approved=False)
    write(out/'RESULT.json',summary)
    print(summary['detectors'],summary['impact'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('build','tools','output'):
        cli.add_argument('--'+name,required=True,type=Path)
    opt=cli.parse_args()
    scan(opt.build.resolve(),opt.tools.resolve(),opt.output.resolve())
