"""Reproduce the Robinhood principal reader in a new private operator directory.

Preserves the corrected RC1 service base and every released input. No adoption.
"""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLEAN = '3cf57a12860d1c9293d2472f6fc2673c5980e960fe34fc06f9114b03b716691d'
BASE = 'dbdfb7d1d3d9cd9fe95848ebec58c89937a9fb97513a3d19ae7807a96ba1fd97'
BUILDERS = {
    'scripts/build-principal-page.py':'f04a3fd41f81f991c3179f83593b4fd98214527d33259ea6ca80c39a5f623424',
    'scripts/build-wallet-summary-batch.py':'9e32f1f4675ba2635478834c9cc77c264e87aa9c8b33d43aa5cee1c91e06675e',
}
SOL = 'frontend_api/read_batch/WalletPrincipalBatch.sol'
ART = SOL[:-3]+'json'
PAGE = 'zzz_ops/principal_page.py'
CLI = 'scripts/reconcile-principal.py'
PROFILE = 'static_page_arbsys_1'
SERVICE = '72d893ce01fb3a4e886440be9ebefaa64a919d548a4f13e020ff07bafd2e29dc'
BEFORE = b'        require(height == block.number);'
AFTER = b'''        // Robinhood RPC height belongs to the rollup. NUMBER can return a parent height.
        require(block.chainid == 4663);
        (bool ok, bytes memory value) = address(100).staticcall{gas: 50000}(
            abi.encodeWithSignature("arbBlockNumber()")
        );
        require(ok && value.length == 32 && abi.decode(value, (uint256)) == height);'''


def common():
    p = HERE/'clean.py'
    raw = p.read_bytes()
    if len(raw)>65536 or hashlib.sha256(raw).hexdigest()!=CLEAN:
        raise ValueError('Unverified reader tools')
    env = dict(__file__=str(p),__name__='reader')
    exec(compile(raw,str(p),'exec'),env)
    return env


def replace(data,old,new):
    if data.count(old)!=1:
        raise ValueError('Unexpected reader source')
    return data.replace(old,new)


def build(c,source,solc):
    # Reuse the exact existing compiler settings and artifact checks in an empty scratch tree.
    with tempfile.TemporaryDirectory() as work:
        scratch = Path(work).resolve()
        for name,pin in BUILDERS.items():
            c['write'](scratch,name,c['checked'](ROOT/name,pin))
        c['write'](scratch,SOL,source)
        code = runpy.run_path(str(scratch/'scripts/build-principal-page.py'))
        return code['build'](solc)


def run(a):
    c = common()
    check = c['require']
    base = c['check_directory'](a.reader)
    expected = json.loads(c['checked'](base/'READER.json',BASE))['service_sha256']
    original = {'service/'+k:v for k,v in expected.items()}
    original['READER.json'] = BASE
    c['verify_tree'](base,original)
    parent = base/'service'
    def read(key):
        return c['checked'](parent/key,expected[key])
    source = replace(read(SOL),BEFORE,AFTER)
    if a.output:
        dest = a.output.absolute()
        check(dest.resolve()==dest and base not in dest.parents and
              '.git' not in {v.lower() for v in dest.parts},'Fresh private output required')
        artifact = build(c,source,a.solc)
    else:
        dest = c['check_directory'](a.verify)
        artifact = c['checked'](dest/'service'/ART,'f1ba8f2ef857a621bcc95005652cf9603c6d83193d1bf33fa5a9b094112d08de',65536)
    info = json.loads(artifact)
    check(info['deployment_authorized'] is False and info['source_sha256']==c['sha'](source)
          and info['creation_sha256']==c['sha'](bytes.fromhex(info['creation_bytecode'][2:])),
          'Reader compiler output')
    reader = read(PAGE)
    for old,new in ((expected[SOL],c['sha'](source)),(expected[ART],c['sha'](artifact)),
                    (json.loads(read(ART))['creation_sha256'],info['creation_sha256'])):
        reader = replace(reader,old.encode(),new.encode())
    cli = replace(read(CLI),b"'static_page_1'",repr(PROFILE).encode())
    changed = {SOL:source,ART:artifact,PAGE:reader,CLI:cli}
    pins = dict(expected)
    pins.update({k:c['sha'](raw) for k,raw in changed.items()})
    check(len(pins)==175 and c['digest'](pins)==SERVICE and pins[ART]=='f1ba8f2ef857a621bcc95005652cf9603c6d83193d1bf33fa5a9b094112d08de','Reader identity')
    manifest = dict(schema=1,kind='operator_principal_review',principal_read_profile=PROFILE,
                    base_reader_sha256=BASE,service_map_sha256=SERVICE,service_sha256=pins,
                    changed=sorted(changed),operator_only=True,ready_for_submission=False,
                    production_approved=False)
    raw = (json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode()
    if a.output:
        dest.mkdir(mode=0o700,exist_ok=False)
        for key in expected:
            c['write'](dest/'service',key,changed[key] if key in changed else read(key))
        c['write'](dest,'PRINCIPAL.json',raw)
    wanted = {'service/'+k:v for k,v in pins.items()}
    wanted['PRINCIPAL.json'] = c['sha'](raw)
    c['verify_tree'](dest,wanted)
    c['verify_tree'](base,original)
    return dict(service_map_sha256=SERVICE,manifest_sha256=c['sha'](raw),service_files=len(pins),
                helper_sha256=pins[ART],creation_sha256=info['creation_sha256'],
                principal_read_profile=PROFILE,production_approved=False)


if __name__=='__main__':
    cli = ArgumentParser(allow_abbrev=False, description=__doc__)
    cli.add_argument('--reader',required=True,type=Path)
    cli.add_argument('--solc',type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output',type=Path)
    mode.add_argument('--verify',type=Path)
    args = cli.parse_args()
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode or bool(args.output)!=bool(args.solc):
        cli.error('Use python -I -B and provide --solc only for a new build.')
    try:
        print(json.dumps(run(args),sort_keys=True))
    except (ValueError,OSError,KeyError,TypeError,subprocess.SubprocessError):
        cli.exit(1,'Principal reader review refused. Preserve inputs and partial output.\n')
