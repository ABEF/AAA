"""Focused release checks. Run with python -I -B and a fresh suffix a..z.

Use the verified RC1 assembly and first reset-read package. Import only the
freshly built private candidate after a second, independent tree comparison.
No live inputs, account, provider, configuration files or existing journals.
"""
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = HERE.parent/'popl-complete/rc1_guarded_release.py'
BUILDER = 'a98f3201d3d3dea6125d041901b4a658ed03085520552c375c4c9cc3464d5596'
LAB = ROOT/'cache-popl-release-pub16/vault-rc1'
BASE = ROOT/'cache-rc1pub32/rc1/assembled'
GUARD = LAB/'kbuild44a/candidate'
ORIGINAL = '52a75211ac5e000f73863beab6af5e73ca55f669f467528273f2ede70e9532ba'
FIRST = 'edd7e53b772a2565041b8dce506b5390af353b4547cb8ae1acde9dacd5dfc817'
TREE = '439dbdc24eddd351650c0b093823007803cf4cdf09ccf9bf45ff3d861ecfaebe'
INDEX = 'evidence/v12-keeper-rc1-guard/INDEX.json'
VERIFIER = 'rehearsal/v12-keeper/verify.py'
CONSUMERS = 'scripts/check-guarded-v12-consumers.py'
COMPANION = 'scripts/check-v12-construction.py'
MONITOR = 'keeper/monitor.py'
MANIFEST = 'release/popl.json'


def need(ok):
    if not ok:
        raise ValueError('Guarded release control failed')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inventory(root, expected):
    need(root.resolve(strict=True) == root)
    pins = {}
    size = 0
    for folder, dirs, names in os.walk(root):
        for name in dirs + names:
            path = Path(folder)/name
            need(not path.is_symlink() and path.resolve(strict=True) == path)
        for name in names:
            path = Path(folder)/name
            info = path.stat()
            need(path.is_file() and info.st_nlink == 1 and info.st_size <= 32<<20)
            pins[path.relative_to(root).as_posix()] = digest(path)
            size += info.st_size
    need(sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest() == expected)
    return pins,size


def admission(dest, before, made):
    # Execute only the admitted companion, consumer and source review paths.
    # No pre-seal plan or operational draft is requested.
    runpy.run_path(str(dest/COMPANION))['load_release'](dest)
    consumer = runpy.run_path(str(dest/CONSUMERS))
    keeper = consumer['keeper']
    pins = keeper.source_hashes()
    need(consumer['D'].ROOT == dest and Path(keeper.__file__).resolve() == dest/'keeper/v12_profile.py'
         and consumer['RELEASE'] == made['keeper_sha256'] and len(pins) == 38
         and pins == json.loads((dest/INDEX).read_bytes())['keeper_sources']
         and sha256(json.dumps(pins,sort_keys=True,separators=(',',':')).encode()).hexdigest()
         == made['keeper_sha256'])
    check = consumer['VERIFY']['verify']
    old = before['keeper_sha256']
    need(check(dest,made['keeper_sha256'])['source_count'] == 38 and
         check(BASE,old)['source_set_sha256'] == old)
    rejected = []
    for case,root,pin in [('old_on_new',dest,old),('new_on_old',BASE,made['keeper_sha256']),
                          ('first_on_new',dest,json.loads((GUARD/'KEEPER.json').read_bytes())['keeper_sha256'])]:
        try:
            check(root,pin)
        except (ValueError, KeyError):
            rejected.append(case)
    need(len(rejected) == 3)
    return dict(construction_loader=True, consumer_keeper_pin=True, actual_source_hashes=len(pins),
                original_source_admission=True, rejected_cross_checks=rejected)


def exercise(folder, report):
    codes = report['exit_codes']
    def cli(case, expected, *args):
        result = subprocess.run([sys.executable,'-I','-B',str(BUILD),*map(str,args)],
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
        codes[case] = result.returncode
        need(result.returncode == expected)
        if expected == 0:
            need(not result.stderr)
            return json.loads(result.stdout)
        need(not result.stdout and (result.stderr.startswith(b'Guarded release refused.')
             if expected == 1 else b'usage:' in result.stderr))

    dest = folder/'candidate'
    build = ('--capsule',BASE,'--guard',GUARD,'--output',dest)
    made = cli('new_release',0,*build)
    report['build'] = made
    checked = cli('independent_verification',0,'--verify',dest)
    need(made['mode'] == 'built' and checked == dict(made,mode='verified'))
    old,old_size = inventory(BASE,ORIGINAL)
    inventory(GUARD,FIRST)
    new,size = inventory(dest,TREE)
    changed = sorted(name for name in old if old[name] != new[name])
    need(changed == sorted((COMPANION, CONSUMERS, VERIFIER, MONITOR, MANIFEST, 'POPL.json'))
         and new.keys()-old.keys() == {INDEX} and len(new) == 2466 and made['tree_sha256'] == TREE)
    before = json.loads((BASE/MANIFEST).read_bytes())
    after = json.loads((dest/MANIFEST).read_bytes())
    service = {name:new[name] for name in (*before['service_sha256'], INDEX)}
    need(after == dict(before,service_sha256=service,keeper_sha256=made['keeper_sha256'])
         and after['production_approved'] is False and new[MANIFEST] == made['manifest_sha256']
         and new[MONITOR] != digest(GUARD/'service'/MONITOR)
         and (dest/'web/v12/release.js').read_bytes().strip().endswith(b'export const RELEASE = null;'))
    for name in changed:
        if name.endswith('.py'):
            ast.parse((dest/name).read_bytes())
    report.update(changed=changed, added=[INDEX], unchanged=len(old)-len(changed),
                  original_bytes=old_size, candidate_bytes=size, admission=admission(dest,before,made))
    cli('existing_output',1,*build)
    cli('missing_guard',2,'--capsule',BASE,'--output',folder/'unused')
    cli('guard_with_verify',2,'--guard',GUARD,'--verify',dest)
    cli('original_as_guarded',1,'--verify',BASE)
    cli('guard_as_assembly',1,'--capsule',GUARD,'--guard',GUARD,'--output',folder/'unused')
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work).resolve()
        guard = tmp/'guard'
        shutil.copytree(GUARD,guard)
        cli('output_inside_guard',1,'--capsule',BASE,'--guard',guard,'--output',guard/'forbidden')
        (guard/'service'/MONITOR).write_bytes((BASE/MONITOR).read_bytes())
        cli('first_guard_substitution',1,'--capsule',BASE,'--guard',guard,'--output',folder/'unused')
        need(not (folder/'unused').exists())
        # Reuse a disposable copy for isolated corruptions. Never write into
        # either input or the inspected candidate.
        trial = tmp/'trial'
        shutil.copytree(dest,trial)
        cases = {f'prior_{p}':(p,(BASE/p).read_bytes()) for p in changed}
        cases.update(first_monitor=(MONITOR,(GUARD/'service'/MONITOR).read_bytes()),
                     missing_index=(INDEX,None), extra_module=('keeper/extra.py',b'raise RuntimeError()'),
                     changed_website=('web/v12/release.js',b'export const RELEASE = {};'),
                     changed_vault=('src/ZZZVault.sol',b'// changed'))
        for label,(member,raw) in cases.items():
            path = trial/member
            if raw is None:
                path.unlink()
            else:
                path.write_bytes(raw)
            cli(label,1,'--verify',trial)
            if member in new:
                path.write_bytes((dest/member).read_bytes())
            else:
                path.unlink()
        (trial/'unexpected').mkdir()
        cli('extra_directory',1,'--verify',trial)
    need(cli('final_verification',0,'--verify',dest) == checked and digest(BUILD) == BUILDER)
    report.update(result='integrated_release_verified_offline', refused=sum(v != 0 for v in codes.values()))


def main():
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and len(sys.argv) == 2 and
         re.fullmatch('[a-z]',sys.argv[1]) and LAB.resolve(strict=True) == LAB and digest(BUILD) == BUILDER)
    folder = LAB/('krel45'+sys.argv[1])
    folder.mkdir(mode=0o700)
    report = dict(result='incomplete', builder_sha256=BUILDER, checks_sha256=digest(Path(__file__)),
                  exit_codes={}, production_approved=False,
                  scope='Offline source integration and companion admission only. Original RC1 reader. '
                        'No new compilation, operational configuration, journal, signer, service or network.')
    try:
        exercise(folder,report)
    except Exception as exc:
        report['failure_type'] = type(exc).__name__
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        report['failure_line'] = tb.tb_lineno
    with (folder/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(report,stream,sort_keys=True,indent=2)
        stream.write('\n')
    print(report['result'])
    return int(report['result'] != 'integrated_release_verified_offline')


if __name__ == '__main__':
    sys.exit(main())
