"""Build or verify one isolated optimized Vault source candidate. No RPC, keys or transactions."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FOLDER = 'release/vault-rc1/'
SOURCE = 'src/ZZZVault.sol'
PROFILE = 'guarded-fixed-artwork-vault-rc1'
PIN = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
COMPANION = 'scripts/check-v12-construction.py'
REVIEW = '0dd82ebec0efd6da90ec4edb1fe94cc0a70dd9146d4418da13ea264d30fc021e'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned_script(name, expected):
    path = ROOT/name
    need(path.resolve(strict=True)==path and path.stat().st_size<=1<<20
         and hashlib.sha256(path.read_bytes()).hexdigest()==expected,'Review tool changed')
    return runpy.run_path(str(path))


if not sys.flags.isolated or not sys.dont_write_bytecode:
    sys.exit('Use python -I -B')
base = pinned_script('scripts/popl-release.py',
                     'a7940021e0c4e1182996f20bfef24b33b9737572d62984ce7342f65e8ad8a0f5')
compiler = pinned_script('rehearsal/popl-offline/compile_release.py',
                         '414710f8d1a04b0194ced4975cf72db7cb2851438cc0344fa293796a497ea63c')
D, checked = base['D'], base['checked']


def replace_once(raw, old, new):
    need(raw.count(old.encode())==1,'Unexpected integration source')
    return raw.replace(old.encode(),new.encode())


def adapt(service, old, fresh, graph):
    """Apply just the new trusted profile and graph inside the new capsule."""
    files = dict(service)
    planner = 'zzz_ops/deployment_plan.py'
    substitutions = [
        (old['profile'], fresh['profile']),
        (old['input_sha256'], fresh['input_sha256']),
        (old['output_sha256'], fresh['output_sha256']),
        (D.sha(D.canonical(old)), D.sha(D.canonical(fresh))),
    ]
    for before, after in substitutions:
        files[planner] = replace_once(files[planner], before, after)
    original = 'rehearsal/v12-guard-graph/graph.json'
    target = 'release/vault-rc1/graph.json'
    prev = files.pop(original)
    files[target] = graph
    projector = 'zzz_ops/guarded_v12.py'
    for before, after in ((original,target), (D.sha(prev),D.sha(graph)), ('total == 1166','total == 1141')):
        files[projector] = replace_once(files[projector], before, after)
    checker = 'scripts/check-guarded-v12-consumers.py'
    files[checker] = replace_once(files[checker], 'immutable_words=1166','immutable_words=1141')
    return files


def inputs(site):
    # The published release and its admission rules must verify unchanged first.
    files, images = base['resolve'](site)
    old = D.decode(files['release/popl.json'],base['LIMIT'])
    raw = checked(ROOT, FOLDER+'popl.json', PIN)
    current = D.decode(raw,base['LIMIT'])
    fresh = current['compiler']
    need(current['production_approved'] is False and fresh['production_approved'] is False
         and fresh['profile']==PROFILE,'Candidate identity')
    graph = checked(ROOT, FOLDER+'graph.json',current['service_sha256'][FOLDER+'graph.json'])
    prior = {name:files.pop(name) for name in old['service_sha256']}
    service = adapt(prior,old['compiler'],fresh,graph)
    expect = dict(old,compiler=fresh,service_sha256=base['hashes'](service),
                  sources={**old['sources'],SOURCE:FOLDER+'ZZZVault.sol'})
    need(D.canonical(expect)==D.canonical(current),'Unexpected release changes')
    files.update(service)
    files['release/popl.json'] = raw
    files[SOURCE] = checked(ROOT,FOLDER+'ZZZVault.sol','f0efe7c0a062fa36525d88627db0ad0e11caeb1bc036f6fd46ebb0d2ada617aa')
    spec = json.loads(files['guarded-v12/compiler-input.json'])
    spec['sources'][SOURCE]['content'] = files[SOURCE].decode()
    data = compiler['encode'](spec)
    need(D.sha(data)==fresh['input_sha256'] and
         fresh['compiler_content_sha256']==base['hashes']({p:files[p] for p in spec['sources']}),
         'Candidate compiler input')
    files['guarded-v12/compiler-input.json'] = data
    files['guarded-v12/BUILD.json'] = D.canonical(fresh)
    companion = checked(ROOT,COMPANION,'862701ef9abb3f4d7b9f26069b3729ddf8496af8d265b93260b824b6d1f53ab4')
    files[COMPANION] = replace_once(companion,base['PIN'],PIN)
    need(D.sha(files[COMPANION])==REVIEW,'Construction checker')
    base['agreement'](current,files)
    return files, images, fresh, spec


def check_tree(folder, files, images, output_hash, receipt):
    # Read as data only, including when a caller supplies a pre-existing tree.
    expected = base['hashes'](files)
    expected.update({'web/assets/nfts/'+name:pin for name,pin in images.items()})
    expected['guarded-v12/compiler-output.json'] = output_hash
    if receipt is not None:
        expected['POPL.json'] = D.sha(receipt)
    for name,pin in expected.items():
        checked(folder,name,pin,D.MAX_BUILD)
    remaining = set(expected)
    for path in folder.rglob('*'):
        need(path.resolve(strict=True)==path, 'Indirect capsule member')
        if not path.is_dir():
            name = path.relative_to(folder).as_posix()
            need(name in remaining, 'Extra capsule member')
            remaining.remove(name)
    need(not remaining,'Incomplete capsule')


def assemble(opts):
    site = opts.website.resolve(strict=True)
    files,images,fresh,spec = inputs(site)
    output_hash = fresh['output_sha256']
    receipt = D.canonical(dict(name='PoPL',manifest_sha256=PIN,build=PROFILE,sources=101,
        output_sha256=output_hash,offline_only=True,production_approved=False,
        construction_checker_sha256=REVIEW))
    folder = (opts.verify or opts.output).absolute()
    need(folder.resolve()==folder,'Output alias')
    if opts.verify:
        check_tree(folder,files,images,output_hash,receipt)
        return
    need(not folder.exists(),'Use a new private directory')
    if opts.solc:
        body = compiler['compile_one'](opts.solc.resolve(strict=True),fresh['compiler_sha256'],spec,D.MAX_BUILD)
    else:
        body = compiler['read'](opts.compiler_output.absolute(),output_hash,D.MAX_BUILD)
    need(D.sha(body)==output_hash,'Unreviewed compiler output')
    folder.mkdir()
    def write(name,data):
        path = folder/name
        path.parent.mkdir(parents=True,exist_ok=True)
        need(path.resolve()==path,'Indirect output')
        compiler['write'](path,data)
    for name,data in files.items():
        write(name,data)
    write('guarded-v12/compiler-output.json',body)
    for name,pin in sorted(images.items()):
        write('web/assets/nfts/'+name,checked(site/'assets/nfts',name,pin,1<<20))
    check_tree(folder,files,images,output_hash,None)
    # Load only the just-assembled, exact, privately controlled source tree in a fresh
    # interpreter. The published process never changes its own trusted build list.
    check = ("import sys; from pathlib import Path; root=Path(sys.argv[1]); "
             "sys.path.insert(0,str(root)); from zzz_ops import deployment_plan as d; "
             "d.Artifacts(build_profile=sys.argv[2],source_capsule=root)")
    subprocess.run([sys.executable,'-I','-B','-c',check,str(folder),PROFILE],
                   check=True,timeout=90,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    write('POPL.json',receipt)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    cli.add_argument('--website',type=Path,required=True)
    operation = cli.add_mutually_exclusive_group(required=True)
    operation.add_argument('--output',type=Path)
    operation.add_argument('--verify',type=Path)
    source = cli.add_mutually_exclusive_group()
    source.add_argument('--solc',type=Path)
    source.add_argument('--compiler-output',type=Path)
    options = cli.parse_args()
    if bool(options.output)!=bool(options.solc or options.compiler_output):
        cli.error('Supply one compiler source only for a new output')
    try:
        assemble(options)
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as exc:
        cli.exit(1,'Vault candidate refused ('+type(exc).__name__+'). Preserve partial outputs.\n')
    print(json.dumps(dict(profile=PROFILE,manifest_sha256=PIN,production_approved=False,
                          mode='verified' if options.verify else 'assembled')))
