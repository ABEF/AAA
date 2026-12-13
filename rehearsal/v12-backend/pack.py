"""Assemble a private synthetic qualification capsule from reviewed Git sources."""
import ast
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

BASE = 'a5952c52cd329d87537fd4442f1d0dd78a1af236'
HERE = Path(__file__).resolve().parent
LAB = 'rehearsal/v12-backend/'
LAB_FILES = ('run.py','rpc.py','history.py','client.py')
PREFIXES = ('frontend_api','zzz_ops','keeper','tests_python','indexer')
SPECIAL = ('indexer/__init__.py','indexer/event_schema.json', 'scripts/build-runtime-catalogue.py',
           'scripts/build-wallet-summary-batch.py')
ORDER = 'profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol'
SUPPORT = ('scripts/observe-production-config.py','tests_python/residual_physical_fixture.py')
NEW_READER = ('frontend_api/royalty_batch.py', 'frontend_api/read_batch/WalletRoyaltyBatch.sol',
              'frontend_api/read_batch/WalletRoyaltyBatch.json')
CANDIDATE = {
    'frontend_api/earnings_checkpoint.py':'669aace7c8bce2943375f6c667725f2ea4285833c9fd230f9ffd09de9a26fbce',
    'frontend_api/royalty_batch.py':'cb28214715bedd04e1bb02966c0f3b207621272a282592a64d7b020a6bf6d884',
    'frontend_api/service.py':'06a837559f0b70fdc98a52186fdb948f8d8a54496446015c2dc30763e0d97f7c',
    'frontend_api/wallet_rpc_batch.py':'d21b00d427143dd7cfa3294df91626c14394ff50fb5b308fa3afd40fb6fe8d57',
    'scripts/build-wallet-summary-batch.py':'627cf758d818b3cd066f2ec272c014a8f42862023b63199ea0094d949cd14881',
    'frontend_api/read_batch/WalletRoyaltyBatch.sol':'74f592b9a7f78639c6697214fecc2f50d7fdb52f86721b822434ffd529322c38',
    'frontend_api/read_batch/WalletRoyaltyBatch.json':'55cb410517961f627424a988805333c99ed434176a8ecb52d47c287b666fb40d',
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
