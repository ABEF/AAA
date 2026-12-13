"""Assemble a private synthetic qualification capsule from reviewed Git sources."""
import ast
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

BASE = 'df4cf797a6c7efe7dad9786e759f8f356332c8af'
HERE = Path(__file__).resolve().parent
LAB = 'rehearsal/v12-backend/'
LAB_FILES = ('run.py','rpc.py','history.py','client.py')
PREFIXES = ('frontend_api','zzz_ops','keeper','tests_python','indexer')
SPECIAL = ('indexer/__init__.py','indexer/event_schema.json', 'scripts/build-runtime-catalogue.py',
           'scripts/build-wallet-summary-batch.py')
ORDER = 'profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol'
SUPPORT = ('scripts/observe-production-config.py','tests_python/residual_physical_fixture.py')
NEW_READER = ('frontend_api/wallet_http.py', 'frontend_api/wallet_transport.py')
CANDIDATE = {
    'frontend_api/wallet_http.py':'ff64f44d39f73808ba127836e5c93cada820398765dd8ae179c24a9e5c40c885',
    'frontend_api/wallet_transport.py':'e30a42a2ac628d5d36302e2be0d096e1edbaff9873aa37830b619463733ecb46',
    'frontend_api/service.py':'f350b61a7db40f8d2032cb72928b94d6d475c40f74a9c137a24b1fd97ad57241',
    'frontend_api/earnings_checkpoint.py':'cce2ab36ca520bca809be8db0c74aedf4a720003a65dd8ae0a3c1df25d668444',
    'frontend_api/canonical_cache.py':'9cf9e9dccf6fff57b712fe2d6daa878404c720c35087b86b735965d626dbd612',
    'frontend_api/worker.py':'11e4ffe76714d748cdea7172f2794e4dce9ef5b9a341873fa6d9f75f8e7c2244',
    'frontend_api/wallet_rpc_batch.py':'ea5d60a89aa70b22c28a09941bd178a04087eeba5dc66eeed9e6f2f5ee63578e',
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
