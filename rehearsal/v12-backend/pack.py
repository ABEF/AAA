"""Assemble a private synthetic qualification capsule from reviewed Git sources."""
import ast
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

BASE = '5bfa7878efe38cddb142da4db059dd3fd9eb0dbd'
HERE = Path(__file__).resolve().parent
LAB = 'rehearsal/v12-backend/'
LAB_FILES = ('run.py','rpc.py','history.py','client.py')
PREFIXES = ('frontend_api','zzz_ops','keeper','tests_python','indexer')
SPECIAL = ('indexer/__init__.py','indexer/event_schema.json', 'scripts/build-runtime-catalogue.py',
           'scripts/build-wallet-summary-batch.py')
ORDER = 'profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol'
SUPPORT = ('scripts/observe-production-config.py','tests_python/residual_physical_fixture.py')
NEW_READER = ('frontend_api/binding_batch.py', 'frontend_api/read_batch/WalletBindingBatch.json',
              'frontend_api/read_batch/WalletBindingBatch.sol')
CANDIDATE = {
    'frontend_api/binding_batch.py':'e746bcb250823848ecf94c1f7aa768dcef8db6873e88fa02b7a4417368af1f4b',
    'frontend_api/read_batch/WalletBindingBatch.json':'d3d23c0ddee746c73388402b00718fe895c3613dba853f6427789149a799c27b',
    'frontend_api/read_batch/WalletBindingBatch.sol':'e7f1a96153dd261c5509e691020e18c2d5d3847814eed150034d37b382706aea',
    'frontend_api/canonical_cache.py':'d5eba5f7f128301f89ee6d0a4a3ca8be14209713a2cb91af251a3734dfc581d3',
    'frontend_api/earnings.py':'a92a2daa5bedba6b25de17c663dc39fdfe68558d728d99d346e39fb95f695caa',
    'frontend_api/earnings_checkpoint.py':'d5dae37ffdadf317bdcd82aacf20e2137fecfac26c748796b6ca1167a8c87c5a',
    'frontend_api/service.py':'93dc478d703dd7d2cea488a70ccf260ab149d8a8b98992cef3d9e0223fbc0186',
    'frontend_api/wallet_aggregate.py':'39df377b0251bd78c49c26f90ac1a2e90d587ab0e1fffd6d9e60b7c3a0322c3c',
    'frontend_api/wallet_rpc_batch.py':'f73890df6b8d7bc3e06f3b8bf647de05952f88fa4293924a6e83e7aacd3e498e',
    'scripts/build-wallet-summary-batch.py':'9e32f1f4675ba2635478834c9cc77c264e87aa9c8b33d43aa5cee1c91e06675e',
    'frontend_api/portfolio.py':'2bde8c9fc25ad4af206df6b0ec65e48d6b4d13272089ecaa6e47207bbca6403c',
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
        if ((name not in files and name not in NEW_READER) or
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
