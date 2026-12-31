"""Verify the RC1 artwork directory against the original V12 CAR and private setup.

Offline review only. The CAR's original independent UnixFS audit is reused
by exact file digest. Never install, submit, pin content or change a plan.
"""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[1] / 'evidence'
GATE = 'c7a94a0c378ef7db3193b8a028638b6ccfc787103af705e535aeab23319b91eb'
RC1 = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
CAR = 'fcd205e443869eb4a94670b72a5f2602d5af40427e187d135e93efbcb1a204d1'
ORDER = '39db3d009bcd627c96871194dccf3ccf817cc15987f207add1ddf4d7ab1560cd'
MIB = 1 << 20


class Stop(ValueError):
    """Fixed labels only."""


def need(ok, what):
    if not ok:
        raise Stop(what)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(path, expected, limit=MIB):
    need(path.is_file() and not path.is_symlink(), 'missing or indirect file')
    with path.open('rb') as stream:
        raw = stream.read(limit+1)
    need(0 < len(raw) <= limit and digest(raw) == expected, 'file size or digest')
    return raw


def verify_car(path, proof):
    size = proof['car_bytes']
    need(path.is_file() and not path.is_symlink() and path.stat().st_size == size, 'CAR size')
    sha = hashlib.sha256()
    with path.open('rb') as stream:
        for _ in range((size+MIB-1)//MIB):
            sha.update(stream.read(MIB))
        need(stream.tell() == size and not stream.read(1) and sha.hexdigest() == proof['car_sha256'],
             'CAR bytes')


def get_order(D, capsule, proof, release):
    pins = release['compiler']['compiler_content_sha256']
    for name in ('src/ZZZNFT.sol', 'src/ZZZNFTMetadata.sol', 'src/libraries/ZZZFixedArtwork.sol'):
        source = checked(capsule/name, pins[name])
    literal, = re.findall(rb'bytes private constant ORDER = hex"([0-9a-f]{4000})";', source)
    packed = bytes.fromhex(literal.decode('ascii'))
    need('0x'+D.keccak256(packed).hex() == proof['artwork_order_hash'], 'packed order')
    return packed


def lookup(directory, capsule, D, proof):
    release = json.loads(checked(capsule/'release/popl.json', RC1, 2*MIB))
    packed = get_order(D, capsule, proof, release)
    web = capsule/'web'
    files = web/'assets/nfts'
    site = release['website_sha256']
    art = checked(web/'v12/art.js', site['art.js'])
    need(re.findall(rb"export const ARTWORK_CID='([a-z0-9]+)';", art) == [proof['cid'].encode('ascii')],
         'website CID')
    script = checked(web/'v12/catalog.js', site['catalog.js'])
    client = json.loads(script.split(b'export const catalog = ', 1)[1].rstrip().removesuffix(b';'))
    manifest = json.loads(checked(directory/'SHA256-manifest.json', proof['manifest_sha256']))
    catalogue = json.loads(checked(directory/'packed-catalog.json', manifest['catalog_sha256']))
    need(client['order'] == catalogue['artworkOrderHash'] == proof['artwork_order_hash'] and
         client['bases'] == catalogue['ordinalBaseNames'] and client['patterns'] == catalogue['patternOrder']
         and client['palettes'] == [p['id'] for p in catalogue['paletteOrder']], 'catalogue and order')
    rows = list(csv.DictReader(checked(EVIDENCE/'v12-sale-content-20261213/ORDER.csv', ORDER)
                               .decode('ascii').splitlines()))
    need(len(rows) == len(client['bases']) == 1000, 'ordinal coverage')
    counts, names = Counter(), set()
    mapping = hashlib.sha256()
    for i, row in enumerate(rows):
        value = int.from_bytes(packed[2*i:2*i+2], 'big')
        rarity, palette, pattern, primary = value >> 11, (value >> 5) & 63, (value >> 3) & 3, value & 7
        label = ('Commun','Rare','Legendary')[rarity]
        base = '-'.join([client['palettes'][palette],client['patterns'][pattern],label.lower()])
        need(base == client['bases'][i] and client['palettes'][primary] == base.split('-')[0] and
             row == dict(mint_ordinal=str(i+1), rarity=label, royalty_weight_after_activation=str(rarity+1),
                         artwork_base=base), 'ordinal traits or rarity')
        counts[label] += 1
        # The pinned renderer uses Activated for exited and unavailable looks.
        # Neither the lifecycle label nor the live payment rights derive from this file.
        for stage in ('dormant','activated','enhanced','singularity','lp_exited','unavailable'):
            suffix = 'activated' if stage in ('lp_exited','unavailable') else stage
            name = f'{base}-{suffix}.svg'
            need(re.fullmatch(r'[a-z-]+\.svg', name), 'image name')
            pin = manifest['files'][name]
            need(pin['sha256'] == client['images'][name], 'website image pin')
            names.add(name)
            mapping.update(f"{i+1},{stage},{name},{pin['sha256']}\n".encode('ascii'))
    need(counts == {'Commun':600,'Rare':300,'Legendary':100} and len(names) == 2168 and
         names == client['images'].keys(), 'catalogue coverage')
    for name in sorted(names):
        pin = manifest['files'][name]
        original = checked(directory/name, pin['sha256'])
        need(len(original) == pin['bytes'] and original == checked(files/name, client['images'][name]),
             'directory and website bytes')
    return dict(ordinal_count=len(rows),rarities=dict(counts),distinct_svg=len(names),
                evolution_paths=4*len(rows),exited_paths=len(rows),unavailable_renderer_paths=len(rows),
                mapping_sha256=mapping.hexdigest(),order=proof['artwork_order_hash'])


def bind(D, proof, source, plan, graph, review):
    uri = 'ipfs://'+proof['cid']+'/'
    initial = source['constructor_input']
    base = initial['inputs']['base_uri']
    art = plan['expected_artwork']
    need(base in ('',uri) and uri == source['settings']['artwork']['content_uri'] == art['content_uri']
         == graph['policy_plan']['content_uri'], 'setup directory differs from the RC1 website CID')
    need(art['order_hash'] == source['settings']['artwork']['order_hash'] == proof['artwork_order_hash'],
         'artwork order')
    pin = initial['qualification_evidence']['metadata']
    need(pin == art['content_review_sha256'], 'metadata review commitment')
    checked(review,pin,16*MIB)
    writes = [c for s in plan['steps'] for c in s['calls'] if c['function']=='setBaseURI']
    need(len(writes) == int(base==''), 'artwork write count')
    if not base:
        encoded = uri.encode('ascii')
        raw = (D.keccak256(b'setBaseURI(string)')[:4]+(32).to_bytes(32,'big')+
               len(encoded).to_bytes(32,'big')+encoded+b'\0'*(-len(encoded)%32))
        need(writes[0]['calldata'] == '0x'+raw.hex() and writes[0]['to'] == initial['planned_addresses']['nft'],
             'one-time artwork write')
    return 'constructor' if base else 'one_time_setBaseURI'


def main():
    need(sys.flags.isolated and sys.dont_write_bytecode, 'use -I -B')
    helper = HERE/'rc_preseal.py'
    checked(helper,GATE)
    gate = runpy.run_path(str(helper))
    parser = gate['Parser'](description=__doc__,allow_abbrev=False)
    for name in ('source-capsule','delivery','input','review','manifest','bindings','metadata-review'):
        parser.add_argument('--'+name, type=Path,required=True)
    parser.add_argument('--starting-nonce',required=True)
    args = parser.parse_args()
    summary = gate['review'](args)
    from zzz_ops import deployment_plan as D
    proof = json.loads(checked(EVIDENCE/'v12-delivery-20261216/CAR.json',CAR))
    docs = [D.decode(checked(path,summary[key+'_sha256'],16*MIB),16*MIB)
            for path,key in ((args.input,'input'),(args.review,'review'),(args.bindings,'bindings'))]
    mode = bind(D,proof,*docs,args.metadata_review)
    verify_car(args.delivery/'artwork.car',proof)
    result = lookup(args.delivery/'content',args.source_capsule.resolve(strict=True),D,proof)
    result.update(mode=mode, **summary, car_sha256=proof['car_sha256'],gateway_checked=False,
                  metadata_review_digest_matched=True,independent_review_verified=False,
                  marketplace_checked=False,actual_onchain_verified=False)
    print(json.dumps(result,sort_keys=True))


if __name__ == '__main__':
    try:
        main()
    except Stop as exc:
        sys.exit('RC1 content refused at '+str(exc)+'.')
    except Exception:
        sys.exit('RC1 content refused. Verify the trusted capsule, original records and local delivery files.')
