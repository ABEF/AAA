"""One offline PoPL source release. No network, signer, deployment or config adoption."""
from __future__ import annotations

import argparse
import ast
import gzip
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from frontend_api import claim_planner, earnings_checkpoint, fixed_artwork, transactions
from frontend_api.transaction_gas import DEFAULT_GAS_LIMIT
from keeper import v12_profile
from zzz_ops import deployment_plan as D, preseal_plan as P
from zzz_ops.abi import keccak256

MANIFEST = 'release/popl.json'
PIN = '31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1'
BUILD = D.GUARDED_BUILD_PROFILE
LIMIT = 2 << 20
SETUP = 'config/preseal-preparation.fixed-artwork.example.json'
CONSTRUCTORS = 'config/deployment-preparation.fixed-artwork.example.json'
GAS = 'config/activation-gas-32m.candidate.json'
FEES = 'config/frontend-transactions.v2.example.json'
SITE = ('app.js', 'art.js', 'catalog.js', 'claims.js', 'index.html', 'keccak.js',
        'portfolio.css', 'prepare.js', 'reader.js', 'release.js', 'transport.js')
PACKAGES = {'frontend_api', 'keeper', 'zzz_ops', 'indexer'}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def checked(root, name, pin=None, limit=LIMIT):
    # All paths come from a separately pinned manifest or a fixed allowlist.
    require(re.fullmatch(r'[A-Za-z0-9_@./-]+', name) and
            not any(x in ('', '.', '..') for x in name.split('/')), 'unsafe member')
    f = root / name
    require(f.resolve(strict=True) == f and f.is_file() and f.stat().st_size <= limit, 'source path')
    with f.open('rb') as stream:
        raw = stream.read(limit+1)
    require(len(raw) <= limit and (pin is None or D.sha(raw) == pin), 'source mismatch: '+name)
    return raw


def modules():
    # Keep recovery writer membership independent. Resolve imports for the live
    # readers, including lazy method imports and checkpoint-only static inputs.
    support = [CONSTRUCTORS, SETUP, GAS, FEES, 'release/management.json', 'indexer/__init__.py', 'indexer/event_schema.json',
               # The observer validates these storage layouts at import,
               # even though this release only admits factory payload 7.
               *(f'config/factory-code-storage-v{i}.json' for i in range(2,8)),
               'scripts/history-recovery.py', 'scripts/import-earnings-checkpoint.py',
               'scripts/build-earnings-checkpoint.py', 'scripts/prepare-manual-lp.py',
               'scripts/prepare-operator-management.py', 'scripts/prepare-operator-review.py',
               'scripts/reconcile-principal.py', 'scripts/plan-principal.py',
               'frontend_api/read_batch/WalletEntryBatch.sol', 'frontend_api/read_batch/WalletEntryBatch.json',
               'frontend_api/read_batch/WalletPrincipalBatch.sol', 'frontend_api/read_batch/WalletPrincipalBatch.json',
               'scripts/prepare-opensea-drop.py', 'scripts/review-opensea-checkout.py',
               'scripts/prepare-deployment.py', 'scripts/prepare-deployment-sequence.py',
               'scripts/prepare-preseal.py', 'scripts/check-guarded-v12-consumers.py',
               'scripts/observe-fixed-artwork-mint.py', 'rehearsal/v12-keeper/verify.py',
               'rehearsal/v12-guard-graph/graph.json', 'evidence/v12-keeper-wakeup-20261231/INDEX.json',
               'frontend_api/activation_server.py', 'frontend_api/server.py', 'frontend_api/worker.py',
               'indexer/events.py', 'indexer/monitor.py',
               *earnings_checkpoint.SOURCE_FILES, *earnings_checkpoint.EXACT_SOURCE_FILES,
               *v12_profile.SOURCE_FILES]
    files = {}
    while support:
        name = support.pop()
        if name in files:
            continue
        files[name] = checked(ROOT, name)
        if not name.endswith('.py'):
            continue
        for node in ast.walk(ast.parse(files[name], name)):
            if isinstance(node, ast.Import):
                paths = [i.name for i in node.names]
            elif isinstance(node, ast.ImportFrom):
                require(not node.level, 'review relative imports')
                paths = [node.module, *(node.module+'.'+i.name for i in node.names)]
            else:
                continue
            for mod in paths:
                package = mod.split('.')[0]
                if package not in PACKAGES:
                    continue
                support.append(package+'/__init__.py')
                path = mod.replace('.', '/')+'.py'
                if (ROOT/path).is_file():
                    support.append(path)
    return files


def hashes(files):
    return {k:D.sha(v) for k,v in sorted(files.items())}


def contract_inputs(manifest):
    build = manifest['compiler']
    trusted = D.trusted_build(BUILD)['files']
    require(build['profile'] == BUILD and D.sha(D.canonical(build)) == trusted['BUILD.json'],
            'compiler identity')
    names = sorted(build['compiler_content_sha256'])
    names.append(names.pop(names.index('src/libraries/ZZZFixedArtwork.sol')))
    paths = manifest['sources']
    require(set(paths) <= set(names) and len(names) == 101 and
            sum(n.startswith('src/') for n in names)==62, 'contract inventory')
    files = {name:checked(ROOT, paths.get(name,name), build['compiler_content_sha256'][name])
             for name in names}
    raw = json.dumps(dict(language='Solidity', sources={n:dict(content=v.decode()) for n,v in files.items()},
                          settings=manifest['settings']), separators=(',',':'), allow_nan=False).encode()
    require(D.sha(raw) == trusted['compiler-input.json'], 'compiler input')
    for name,pin in build['controls_sha256'].items():
        files[name] = checked(ROOT,name,pin)
    files['guarded-v12/BUILD.json'] = D.canonical(build)
    files['guarded-v12/compiler-input.json'] = raw
    return files


def wallet(manifest, site):
    web = {n:checked(site/'v12',n) for n in SITE}
    require(hashes(web)==manifest['website_sha256'], 'website source')
    require(web['release.js'].strip().endswith(b'export const RELEASE = null;'), 'public release')
    for name in ('WIRE','LIMITS'):
        match = re.search(rb'export const '+name.encode()+rb'=Object.freeze\((\{[^\n]+\})\);',web['reader.js'])
        require(match and D.canonical(json.loads(match[1]))==D.canonical(manifest[name.lower()]),'wire drift')
    catalog = json.loads(web['catalog.js'].split(b'export const catalog = ',1)[1].strip()[:-1])
    require(catalog['order']==D.FIXED_ARTWORK_ORDER_HASH and len(catalog['bases'])==1000 and
            len(catalog['images'])==2168, 'catalogue')
    names = {base+'-'+stage+'.svg' for base in catalog['bases']
             for stage in ('dormant','activated','enhanced','singularity')}
    require(names==set(catalog['images']), 'stage coverage')
    for name in names:
        require(re.fullmatch('[a-z-]+[.]svg', name), 'artwork path')
        checked(site/'assets/nfts',name,catalog['images'][name],1<<20)
    return {'web/v12/'+k:v for k,v in web.items()}, catalog['images']


def agreement(manifest, files):
    wire = fixed_artwork.provenance(SimpleNamespace(mint_integration_version=3))
    require(wire.pop('artwork_order_hash')==D.FIXED_ARTWORK_ORDER_HASH and wire==manifest['wire'],
            'backend artwork or mint identity')
    require(all(v12_profile.REQUIRED[k]==wire[k] for k in wire if k!='mint_integration_version')
            and v12_profile.REQUIRED['accounting_version']==7 and v12_profile.REQUIRED['custody_version']==5,
            'keeper domain')
    keeper = {n:D.sha(files[n]) for n in v12_profile.SOURCE_FILES}
    require(len(keeper)==38 and D.sha(D.canonical(keeper))==manifest['keeper_sha256'] and
            keeper==json.loads(files['evidence/v12-keeper-wakeup-20261231/INDEX.json'])['keeper_sources'],
            'keeper identity')
    D.validate(json.loads(files[CONSTRUCTORS]),profile=D.FIXED_ARTWORK_PROFILE)
    P.validate(json.loads(files[SETUP]),profile=D.FIXED_ARTWORK_PROFILE)
    fees = json.loads(files[FEES])
    gas = json.loads(files[GAS])['profiles']
    claim = int(fees['fee_policy']['max_gas_limit'])
    limits = dict(claims=transactions.MAX_CLAIMS, trials=claim_planner.MAX_TRIALS,
                  age=transactions.MAX_SNAPSHOT_AGE, draft=transactions.DRAFT_LIFETIME,
                  claimGas=claim,entryGas=int(gas['contribution']['gas_limit']),
                  padding=gas['contribution']['estimate_padding_percent'])
    require(limits==manifest['limits'] and fees['schema']==2 and claim==DEFAULT_GAS_LIMIT and
            gas['maintenance_keeper']['gas_limit']==24_000_000 and
            gas['maintenance_keeper']['estimate_padding_percent']==25, 'operating limits')
    router = files['src/ZZZClaimRouter.sol']
    selector = '0x'+keccak256(b'claimBatch((uint256,address,bool)[])')[:4].hex()
    require(f"MAX_CLAIMS = {limits['claims']};".encode() in router and
            selector.encode() in files['web/v12/prepare.js'] and
            transactions.CLAIM_SIGNATURE == 'claimBatch((uint256,address,bool)[])', 'router or selector')
    for path in [b'/v1/claims/plan',b'/v1/activation/prepare',b'/v1/transactions/prepare']:
        handler = 'activation_server' if path==b'/v1/activation/prepare' else 'server'
        require(path in files['frontend_api/'+handler+'.py'] and path in files['web/v12/transport.js'], 'route drift')


def resolve(site):
    raw = checked(ROOT,MANIFEST,PIN)
    manifest = D.decode(raw,LIMIT)
    require(manifest['name']=='PoPL' and manifest['production_approved'] is False,'release identity')
    files = contract_inputs(manifest)
    service = modules()
    require(hashes(service)==manifest['service_sha256'], 'service inventory')
    files.update(service)
    browser, images = wallet(manifest,site)
    files.update(browser)
    files[MANIFEST]=raw
    agreement(manifest, files)
    return files, images


def publish(files, images, site, build, output):
    # Reuse only the exact reviewed compiler output. Never select by latest.
    source = build/'output.json.gz'
    require(source.resolve(strict=True)==source and source.is_file() and
            source.stat().st_size<=D.MAX_BUILD,'build path')
    with gzip.open(source,'rb') as stream:
        body = stream.read(D.MAX_BUILD+1)
    require(len(body)<=D.MAX_BUILD and D.sha(body)==D.trusted_build(BUILD)['files']['compiler-output.json'],
            'compiler output')
    files['guarded-v12/compiler-output.json']=body
    # Exclusive directory. Only a final receipt identifies a complete copy.
    output.mkdir()
    def write(name,data):
        path=output/name
        path.parent.mkdir(parents=True,exist_ok=True)
        require(path.resolve()==path,'output path')
        with path.open('xb') as f:
            f.write(data)
    for name,data in files.items():
        write(name,data)
    for name,pin in sorted(images.items()):
        write('web/assets/nfts/'+name,checked(site/'assets/nfts',name,pin,1<<20))
    for name,data in files.items():
        checked(output,name,D.sha(data),D.MAX_BUILD)
    for name,pin in images.items():
        checked(output,'web/assets/nfts/'+name,pin,1<<20)
    D.Artifacts(build_profile=BUILD,source_capsule=output)
    receipt = dict(name='PoPL', manifest_sha256=PIN, build=BUILD, sources=101,
                   output_sha256=D.sha(body), offline_only=True, production_approved=False)
    write('POPL.json',D.canonical(receipt))


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--website',required=True,type=Path)
    parser.add_argument('--build',type=Path)
    parser.add_argument('--output',type=Path)
    opts=parser.parse_args()
    if bool(opts.build)!=bool(opts.output):
        parser.error('Supply both --build and a fresh --output directory, or neither.')
    try:
        site=opts.website.resolve(strict=True)
        files,images=resolve(site)
        if opts.output:
            output=opts.output.absolute()
            require(output.resolve()==output,'output alias')
            publish(files,images,site,opts.build.resolve(strict=True),output)
        print(json.dumps(dict(name='PoPL',release_sha256=PIN,compiler_input=D.sha(files['guarded-v12/compiler-input.json']),
                              contract_sources=101,keeper_files=38,website_files=len(SITE),
                              images=len(images),assembled=bool(opts.output),approved=False)))
    except (ValueError,OSError,KeyError,TypeError,SyntaxError,IndexError,EOFError) as error:
        parser.exit(1,'PoPL release refused: '+(str(error) if type(error) is ValueError and
                    error.args and len(str(error))<95 else type(error).__name__)+'. Preserve any partial output.\n')


if __name__=='__main__':
    main()
