"""Exercise only the new source builder and verifier. No keeper is imported.

Run python -I -B rehearsal/popl-offline/rc_keeper_guard_checks.py a using a
new suffix. A verified full RC1 assembly is required under cache-rc1pub32.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = HERE.parent/'popl-complete/rc1_keeper_guard.py'
BUILDER = 'f2bb409e764814cb964e243af5404f42f7440c06928e3ef302df30364af0ab92'
CAPSULE = ROOT/'cache-rc1pub32/rc1/assembled'
LAB = ROOT/'cache-popl-release-pub16/vault-rc1'
ORIGINAL = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
CANDIDATE = 'b2dc47ad0e087fcf2b1f1fd4cddcc8608135264681cf091f2510cd9ba9c5c0e8'


def need(condition):
    if not condition:
        raise ValueError('keeper builder control failed')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def exercise(folder, report):
    results = report['exit_codes']
    def cli(case, expected, *args):
        run = subprocess.run([sys.executable,'-I','-B',str(BUILD),*map(str,args)],
                             stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
        results[case] = run.returncode
        need(run.returncode == expected)
        if expected == 0:
            need(not run.stderr)
            return json.loads(run.stdout)
        need(not run.stdout and (run.stderr.startswith(b'Keeper review refused.') if expected == 1
                                else b'usage:' in run.stderr))

    dest = folder/'candidate'
    build = ('--capsule',CAPSULE,'--output',dest)
    made = cli('new_candidate',0,*build)
    checked = cli('verify_candidate',0,'--verify',dest)
    need(made['mode'] == 'built' and checked == dict(made,mode='verified'))
    record = json.loads((dest/'KEEPER.json').read_bytes())
    need(digest(dest/'KEEPER.json') == made['manifest_sha256'] and
         record['base_manifest_sha256'] == digest(CAPSULE/'release/popl.json') == ORIGINAL and
         record['keeper_sha256'] == made['keeper_sha256'] == CANDIDATE and
         record['patch_sha256'] == digest(HERE/'rc_keeper_time_guard.py') and
         record['offline_only'] is True and all(record[k] is False for k in (
             'existing_journal_compatible','signing_authorized','service_adoption_authorized',
             'production_approved')))
    service = dest/'service'
    inventory = {p.relative_to(service).as_posix():digest(p) for p in service.rglob('*') if p.is_file()}
    need(len(inventory) == 38 and inventory == record['source_files_sha256'] and
         sha256(json.dumps(inventory,sort_keys=True,separators=(',',':')).encode()).hexdigest() == CANDIDATE)
    changed = [name for name,pin in inventory.items() if digest(CAPSULE/name) != pin]
    need(changed == ['keeper/monitor.py'])
    for name in inventory:
        ast.parse((service/name).read_bytes())
    report.update(build=made,changed=changed,parsed_sources=len(inventory),
                  release_sha256=ORIGINAL,patch_sha256=record['patch_sha256'])

    cli('existing_output',1,*build)
    cli('missing_capsule',2,'--output',folder/'unused')
    cli('verify_with_capsule',2,'--verify',dest,'--capsule',CAPSULE)
    cli('conflicting_modes',2,*build,'--verify',dest)
    cli('incomplete_capsule',1,'--capsule',dest,'--output',folder/'unused')
    need(not (folder/'unused').exists())
    # Construct each inconsistent tree separately, without mutating any
    # built output. Wrong-generation bytes come from the original capsule.
    members = {'service/'+k:(service/k).read_bytes() for k in inventory}
    members['KEEPER.json'] = (dest/'KEEPER.json').read_bytes()
    monitor = 'service/keeper/monitor.py'
    dependency = 'service/zzz_ops/abi.py'
    variants = {
        'old_monitor':{monitor:(CAPSULE/changed[0]).read_bytes()},
        'one_byte_change':{dependency:members[dependency]+b' '},
        'missing_file':{dependency:None},
        'missing_manifest':{'KEEPER.json':None},
        'changed_manifest':{'KEEPER.json':members['KEEPER.json'].replace(CANDIDATE.encode(),b'0'*64)},
        'extra_source':{'service/keeper/extra.py':b'raise RuntimeError()\n'},
        'extra_directory':{},
    }
    with tempfile.TemporaryDirectory() as work:
        for name,delta in variants.items():
            trial = Path(work)/name
            for key,body in (members|delta).items():
                if body is None:
                    continue
                p = trial/key
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb') as f:
                    f.write(body)
            if name == 'extra_directory':
                (trial/'empty').mkdir()
            cli(name,1,'--verify',trial)
    need(cli('final_verification',0,'--verify',dest) == checked)
    need(digest(BUILD) == BUILDER and all(digest(dest/name) == sha256(raw).hexdigest()
                                          for name,raw in members.items()))
    report.update(result='builder_verified_offline',
                  refused=sum(code != 0 for code in results.values()))


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode and len(sys.argv) == 2 and
         re.fullmatch('[a-z]',sys.argv[1]) and LAB.resolve(strict=True) == LAB and
         digest(BUILD) == BUILDER)
    folder = LAB/('kbuild44'+sys.argv[1])
    folder.mkdir(mode=0o700)
    report = dict(result='incomplete', builder_sha256=BUILDER, checks_sha256=digest(Path(__file__)),
                  exit_codes={}, production_approved=False,
                  scope='Source tree generation and offline verification only. '
                        'No executable imports from either tree, journal, signer, service or network.')
    try:
        exercise(folder,report)
    except Exception as exc:
        report['failure_type'] = type(exc).__name__
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        report['failure_line'] = tb.tb_lineno
    with (folder/'result.json').open('x',encoding='utf-8') as f:
        json.dump(report,f,sort_keys=True,indent=2)
        f.write('\n')
    print(report['result'])
    return int(report['result'] != 'builder_verified_offline')


if __name__ == '__main__':
    sys.exit(main())
