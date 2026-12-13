"""Assemble a private synthetic qualification capsule from reviewed Git sources."""
import ast
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import zipfile

BASE = '527fa485c274c8378dd43c47f46b22abe9be0a33'
HERE = Path(__file__).resolve().parent
LAB = 'rehearsal/v12-backend/'
LAB_FILES = ('run.py','rpc.py','history.py','client.py')
PREFIXES = ('frontend_api','zzz_ops','keeper','tests_python','indexer')
SPECIAL = ('indexer/__init__.py','indexer/event_schema.json', 'scripts/build-runtime-catalogue.py',
           'scripts/build-wallet-summary-batch.py')
ORDER = 'profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol'
SUPPORT = ('scripts/observe-production-config.py','tests_python/residual_physical_fixture.py')
NEW_READER = ()
CANDIDATE = {
    'frontend_api/collection.py':'cb4c6db38c908037523d733d6ba72710069f48a8a66f5883ff36389a27507f6b',
    'frontend_api/custody.py':'276f8afe8053ec3c3a3d70714a747531f5b4bfaf1a6f109ab50d1493ee5ce68a',
    'frontend_api/earnings_exact_lp.py':'d83520a04af1718df58f9ed53ba71ceb411de20f62bf8eadcef7f2120b7d087a',
    'frontend_api/portfolio.py':'d7487778978d471b719f0b5459b1c4bea7f6aeda7cbcd74c83837e6d15772475',
    'frontend_api/royalty_reporting.py':'78805413641228ce3c7de3a6a5a2e08b9c1820b5cf345da666782bf72e94101e',
    'frontend_api/server.py':'1d9bc1c962791f0574a705d0243455ebca1cb8a96cf3614ac760bcc5c0907d57',
    'frontend_api/service.py':'db04f953e8f8f44c458f5b34dbec493d2a834d135b66935cb0cd158be806efb9',
    'frontend_api/wallet_aggregate.py':'6a88e573802d5544bbf22dbb0539c89fac79329dc96b6c168aa570faea3b49ab',
    'frontend_api/wallet_earnings.py':'795954c96656ed4a446d69bb26673ee7c52c764aa01c60ad6196f1a970551aa1',
    'frontend_api/wallet_http.py':'c86f73fd742adb9056e325888b5e05c76aa1bace5e0fe6d94e6b6bafdf43ac78',
    'frontend_api/wallet_rpc_batch.py':'3d7ef24e3cccf50b02ffd0cbcc946efae1f20e1adfe7fac7398d13b18c0d827b',
    'frontend_api/wallet_transport.py':'9badf3c641a88585d11717211b46325135400f2d3a837a88f5cbe0c7e597bb17',
    'frontend_api/worker.py':'d9d227c9f89bb6229fffe66eea0be6d2995123bccd20abdd87f2523a7eab0818',
    'tests_python/test_wallet_aggregate_v2.py':'9d99e90b5cea63669eeea59d1fa7f72cee0a6fd86803a661a1d920049583756e',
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
