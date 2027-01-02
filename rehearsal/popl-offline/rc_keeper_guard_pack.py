"""Pack only verified source and synthetic Ubuntu controls. No upload or journal input."""
from argparse import ArgumentParser
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import secrets
import sys


HERE = Path(__file__).resolve().parent
RELEASE = HERE.parent/'popl-complete/rc1_guarded_release.py'
GENERATOR = HERE/'rc_keeper_time_fixture.py'
WORKER = HERE/'rc_keeper_guard_ubuntu.py'
PROBES = HERE.parents[1]/'tests_python/reset_probes.py'
TOOLS = {
    RELEASE:'a98f3201d3d3dea6125d041901b4a658ed03085520552c375c4c9cc3464d5596',
    GENERATOR:'012d6442c5cc26972be29f3242dcfe4aad305ce86314fb87ab42347a8b3e6a9c',
    WORKER:'7478c2cc1101a35790e1cc66f4f452e5519e2ca0abeeab26e0c00bc8ff1febeb',
    PROBES:'390a6b22e1fbb46d3fe687b2f3ea7aa4e453dbcf86781efb9c367a67c9e01e8e',
}
FIXTURE_MAP = 'af2f5f4845bbee0d9f49b5d97d7c843923bc6267c2da0a14e356dfec69119d4b'


def require(ok):
    if not ok:
        raise ValueError('Unverified input')


def digest(data):
    return sha256(data).hexdigest()


def compact(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def source(data):
    require(len(data)<1<<19 and not re.search(
        rb'-----BEGIN |https?://(?!127\.0\.0\.1:)|[A-Za-z]:\\|/home/|/Users/',data))
    compile(data,'<reviewed source>','exec')
    return base64.b64encode(data).decode('ascii')


def pack(args):
    require(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
            and not sys.flags.optimize and not args.output.exists())
    for item,pin in TOOLS.items():
        require(digest(item.read_bytes())==pin)
    verifier=runpy.run_path(str(RELEASE))
    review=verifier['helper'](RELEASE.with_name('rc1.py'),verifier['REVIEW'])
    root=args.candidate.resolve(strict=True)
    identity=verifier['verify'](review,args.candidate)
    require(not args.output.resolve().is_relative_to(root)
            and not args.output.resolve().is_relative_to(args.fixture_root.resolve(strict=True)))
    keeper={}
    index=json.loads((root/verifier['INDEX']).read_bytes())
    for name,pin in index['keeper_sources'].items():
        body=(root/name).read_bytes()
        require(digest(body)==pin)
        keeper[name]=source(body)
    require(len(keeper)==38 and digest(compact(index['keeper_sources']))==identity['keeper_sha256'])
    reduced=runpy.run_path(str(GENERATOR))
    fixtures=reduced['fixtures'](args.fixture_root)
    require(len(fixtures)==14 and digest(compact({k:digest(v) for k,v in fixtures.items()}))==FIXTURE_MAP)
    kit=dict(schema=1,tree=identity['tree_sha256'],keeper=keeper,nonce=secrets.token_hex(16),
             worker=source(WORKER.read_bytes()),fixtures={k:source(v) for k,v in fixtures.items()},
             probes={PROBES.relative_to(HERE.parents[1]).as_posix():source(PROBES.read_bytes())})
    raw=compact(kit)
    require(0<len(raw)<=2<<20 and all(digest(p.read_bytes())==v for p,v in TOOLS.items()))
    args.output.mkdir(mode=0o700,parents=False,exist_ok=False)
    with (args.output/'source.json').open('xb') as f:
        f.write(raw)
    result=dict(source_bytes=len(raw),source_sha256=digest(raw),run_nonce=kit['nonce'],release=identity,
                pins={p.name:v for p,v in TOOLS.items()},fixture_map_sha256=FIXTURE_MAP,
                fixture_commit=reduced['REVISION'],fixture_files=14,keeper_files=38,
                production_approved=False,submitted_transactions=0,deployment=False,sealing=False)
    with (args.output/'result.json').open('xb') as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    return result['source_sha256']


if __name__=='__main__':
    cli=ArgumentParser(allow_abbrev=False, description=__doc__)
    for key in ('candidate','fixture-root','output'):
        cli.add_argument('--'+key,type=Path,required=True)
    print(pack(cli.parse_args()))
