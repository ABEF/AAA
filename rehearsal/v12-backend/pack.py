"""Assemble a private synthetic qualification capsule from reviewed Git sources."""
import ast
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

BASE = '0651a0a24ad19cd09bfd0a8bc5904b44d7af94ec'
HERE = Path(__file__).resolve().parent
LAB = 'rehearsal/v12-backend/'
LAB_FILES = ('run.py','rpc.py','history.py','client.py')
PREFIXES = ('frontend_api','zzz_ops','keeper','tests_python','indexer')
SPECIAL = ('indexer/__init__.py','indexer/event_schema.json', 'scripts/build-runtime-catalogue.py',
           'scripts/build-wallet-summary-batch.py')
ORDER = 'profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol'
SUPPORT = ('scripts/observe-production-config.py','tests_python/residual_physical_fixture.py')
CANDIDATE = {
    'frontend_api/canonical_cache.py':'c028fd41d92c28a00b3c5aba775c3b080983310d4b80b5b9a467a73e158cd607',
    'frontend_api/checkpoint_admission.py':'eadd83f542ad3bceebd7f6a633574b156333d998dba55c293f5dfe9aa27e3b9c',
    'frontend_api/earnings.py':'7f11188dad445a515e02277fab04692274c771694732abae426ebabd3254a34d',
    'frontend_api/earnings_checkpoint.py':'9c423e99af1157e193b129f34045c709b5790dba8ceadaebf4393ceb2eb12356',
    'frontend_api/service.py':'04dc12460e7459f467f731b07536b6415dc510b70b95e396ce0a2172fc66a63b',
    'frontend_api/worker.py':'7be7acda11eaf427117331bb507cd7f70c1071d51b23a66e4fb613bd318aab5e',
    'frontend_api/wallet_rpc_batch.py':'e142c8b7cabefe8c5a5bdf98f4e1604cfb325b81810d38967a41a0cb60ea37d1',
    'frontend_api/royalty_reporting.py':'57f3dae56383f7d217fc1dbb1cbdaf5c02766a523beaeb70b075a8eab15ca051',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def assemble():
    # Ignore all local configuration, dirty tests, chain data, keys and caches.
    # This Git view includes only already published dependencies. Review the
    # four rehearsal programs separately before moving the capsule.
    args = ['git','archive','--format=tar',BASE,'--',*PREFIXES,*SPECIAL,*SUPPORT,ORDER]
    raw = subprocess.check_output(args,cwd=HERE.parents[1])
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        files = {f.name:archive.extractfile(f).read() for f in archive if f.isfile()
                 and (f.name.endswith('.py') or f.name in (*SPECIAL, ORDER)
                      or f.name.startswith('frontend_api/read_batch/'))}
    for name, digest in CANDIDATE.items():
        path=HERE.parents[1]/name
        if ((name not in files and name != 'frontend_api/wallet_rpc_batch.py') or
                path.is_symlink() or path.stat().st_size>131072):
            raise ValueError('Unexpected reader overlay')
        data=path.read_bytes()
        if sha(data)!=digest:
            raise ValueError('Reader overlay differs from review')
        files[name]=data
    for name in LAB_FILES:
        path=HERE/name
        if not path.is_file() or path.is_symlink() or path.stat().st_size>65536:
            raise ValueError('Missing or unreviewed local lab file')
        files[LAB+name]=path.read_bytes()

    def closure(start,fixture):
        seen=set()
        todo=list(start)
        def include(mod):
            if not mod or mod.split('.')[0] not in PREFIXES:
                return
            path=mod.replace('.','/')
            for filename in (path.split('/')[0]+'/__init__.py',path+'.py',path+'/__init__.py'):
                if filename in files and filename not in seen:
                    todo.append(filename)
        while todo:
            filename=todo.pop()
            if filename in seen:
                continue
            seen.add(filename)
            if filename.endswith('.py'):
                module=ast.parse(files[filename])
                # Uncalled tests can contain imports of unrelated deployment
                # tools. Only fixture top-level imports are needed at load time.
                nodes=module.body if fixture and filename.startswith('tests_python/') else ast.walk(module)
                for node in nodes:
                    if isinstance(node,ast.Import):
                        for item in node.names:include(item.name)
                    elif isinstance(node,ast.ImportFrom):
                        include(node.module)
                        for item in node.names:include((node.module or '')+'.'+item.name)
        return seen

    # Include the static inputs which CP2 verifies separately from imports.
    runtime = closure([*SPECIAL, *(f for f in files if f.startswith('frontend_api/read_batch/')),
                       'frontend_api/server.py','frontend_api/worker.py',
                       'frontend_api/earnings_checkpoint_build.py','frontend_api/earnings_checkpoint_v2.py',
                       'frontend_api/earnings_exact_lp.py','indexer/events.py'], False)
    fixture = closure([ORDER,*SUPPORT,*(LAB+name for name in LAB_FILES)], True)-runtime
    if any(n.startswith('tests_python/') or n.startswith(LAB) for n in runtime):
        raise ValueError('Fixture module would enter reader runtime')
    manifest={label:{n:sha(files[n]) for n in sorted(items)} for label,items in (
        ('runtime',runtime), ('fixture',fixture))}
    buffer=io.BytesIO()
    with zipfile.ZipFile(buffer,'w') as archive:
        for label in ('runtime','fixture'):
            for name in manifest[label]:
                info=zipfile.ZipInfo(label+'/'+name)
                archive.writestr(info,files[name],compress_type=zipfile.ZIP_DEFLATED)
    data=buffer.getvalue()
    if not 0<len(data)<=4*1024*1024 or len(runtime|fixture)>240:
        raise ValueError('Excess bundle')
    return data,dict(base=BASE, sha256=sha(data), size=len(data), **manifest)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_directory', type=Path)
    dest = parser.parse_args().new_directory
    contents, index = assemble()
    dest.mkdir(mode=0o700)
    with (dest/'manifest.json').open('x', encoding='utf8', newline='\n') as output:
        json.dump(index, output, sort_keys=True, indent=2)
        output.write('\n')
    with (dest/'reader.zip').open('xb') as output:
        output.write(contents)
    print(index['sha256'])
