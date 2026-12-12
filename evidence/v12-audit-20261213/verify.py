"""Offline cross-project checks for the 13 December V12 assessment. No RPC or wallet."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from zzz_ops.abi import keccak256
from zzz_ops.deployment_plan import FIXED_ARTWORK_ORDER_HASH

WEB = (ROOT / '../../aaa-website').resolve()
ART_TREE = 'f4e5dcbebf9e2683331526a624aaa6ca3d2ba7a7'
SEA = 'reports/opensea-integration-20261109/official-seadrop/verified-sources/src/SeaDrop.sol'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return (ROOT / path).read_text('utf8')


def binary(text, name):
    return bytes.fromhex(re.search(r'\b' + name + r' = hex"([a-f0-9]+)";', text)[1])


def artwork():
    # Compare independently decoded slots against inventory by multiplicity.
    # The preview inventory's numeric labels do not identify on-chain ordinals.
    catalogue = json.loads(read('design/nft-metadata/palette-system-v1/inventory.json'))
    order = binary(read('profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol'), 'ORDER')
    masks = binary(read('src/libraries/ZZZArtwork.sol'), 'MASKS')
    require(len(order) == 2000 and '0x' + keccak256(order).hex() == FIXED_ARTWORK_ORDER_HASH, 'order')
    require(len(masks) == len(set(masks)) == 58, 'mask count')
    renderer = read('src/ZZZNFTMetadata.sol')
    colors, patterns, stages = [], [], []
    for function, values in (('_colorFile', colors), ('_patternFile', patterns), ('_stageFile', stages)):
        body = renderer.split('function ' + function + '(', 1)[1].split('}', 1)[0]
        values.extend(json.loads(re.search(r'labels = (\[.*?\]);', body)[1]))
    require('if (value == 4) return "activated";' in renderer and
            stages == ['dormant', 'activated', 'enhanced', 'singularity'], 'stage mapping')
    require(patterns == [p['id'] for p in catalogue['patterns']] and
            colors == [p['id'] for p in catalogue['colors']], 'visual order')
    entries = []
    rarity = ('commun', 'rare', 'legendary')
    for index in range(0, len(order), 2):
        word = int.from_bytes(order[index:index+2], 'big')
        mask = masks[(word >> 5) & 63]
        require(mask and (mask & -mask).bit_length() - 1 == word & 7, 'primary color')
        palette = '-'.join(c for i, c in enumerate(colors) if mask >> i & 1)
        entries.append((palette, patterns[(word >> 3) & 3], rarity[word >> 11]))
    expected = Counter((r['paletteId'], r['pattern'], r['rarity']) for r in catalogue['inventory'])
    require(Counter(entries) == expected, 'slot multiplicity')
    counts = Counter(entry[2] for entry in entries)
    require([counts[k] for k in rarity] == [600, 300, 100], 'quota')
    files = {f'assets/nfts/{p}-{k}-{r}-{s}.svg' for p, k, r in entries for s in stages}
    raw = subprocess.check_output(['git', '-c', 'safe.directory=' + WEB.as_posix(), '-C', str(WEB),
                                   'ls-tree', '-r', '-l', ART_TREE, '--', 'assets/nfts'], timeout=30)
    assets = {}
    for line in raw.decode('utf8').splitlines():
        attrs, path = line.split('\t', 1)
        mode, kind, oid, size = attrs.split()
        if path in files:
            require(mode == '100644' and kind == 'blob' and int(size) > 0, 'nonregular or empty asset')
            assets[path] = oid
    require(assets.keys() == files, 'missing local art')
    return dict(order_keccak=FIXED_ARTWORK_ORDER_HASH, website_revision=ART_TREE,
                slots=len(entries), rarity_counts=counts, stage_lookups=len(entries)*len(stages),
                distinct_paths=len(files), relevant_git_blobs_sha256=digest(json.dumps(
                    assets, sort_keys=True, separators=(',', ':')).encode()),
                scope='Tracked filenames, nonempty blob lengths and decoded traits only. No rendering, hosting or cache proof.')


def sale():
    sea = read(SEA)
    for check in ('mintParams.mintPrice < signedMintValidationParams.minMintPrice',
                  'msg.value != quantity * mintPrice', 'block.timestamp > endTime',
                  'quantity + currentTotalSupply > maxTokenSupplyForStage',
                  'mintSeaDrop(minter, quantity)', '_usedDigests[digest] = true'):
        require(check in sea, check)
    mint = read('src/ZZZSeaDropMint.sol')
    for check in ('next.teamEnd>=next.allowlistStart', 'next.allowlistEnd>=next.publicStart',
                  'drop.getSigners(nft).length!=0', 'allowlistMinted[recipient]+quantity>1',
                  'lifetimeMinted[recipient]+quantity>settings.publicWalletLimit',
                  'ceiling-=settings.teamAllocation-phaseMinted[TEAM]'):
        require(check in mint, check)
    prices = []
    for approved in (0, 5*10**16):
        for ticket in (approved, approved+1):
            sent = ticket
            # Hold quantity=1 and other signer checks valid. This models predicates
            # only. V12 refuses configured signers, including a correctly priced one.
            prices.append(dict(approved_wei=str(approved), ticket_wei=str(ticket),
                               signer_floor_and_payment=ticket >= approved and sent == ticket,
                               exact_project_terms=ticket == approved,
                               buyer_ceiling_if_set_to_approved=sent <= approved))
    require(sum(p['signer_floor_and_payment'] and not p['exact_project_terms'] for p in prices) == 2, 'price gaps')
    extra = 0
    for team in range(21):
        for al in range(501):
            public = 1000 - (20 - team) - team - al
            require(public == 480 + (500-al) and team+al+public+(20-team) == 1000, 'phase supply')
            extra += 1000-team-al > public
    # Inclusive timestamps applied unchanged to two contiguous Studio timestamps.
    boundary = [(t, int(t <= 200) + int(t >= 200)) for t in (199, 200, 201)]
    require(boundary[1][1] == 2 and 1000-(20-13)-13-400 == 580, 'boundary and reserve')
    return dict(seadrop_sha256=digest((ROOT / SEA).read_bytes()), price_cases=prices,
                unchanged_end_start_active_windows=boundary, partial_sale_states=21*501,
                supply_only_would_overrelease=extra, initial_public_limit_example=4,
                after_one_allowlist_mint=dict(project_public_room=3, additive_four_public_room=4),
                scope='Arithmetic and source predicates. No signatures, live stage encoding, provider or OpenSea acceptance.')


def economics():
    # Lower mark $100, upper mark $103 at the allowed agreement boundary.
    unit = 10**18
    upper = 103*unit
    required = upper - upper * 300 // 10000
    venue = upper * 9800 // 10000
    require(required == 9991*unit//100 and venue == 10094*unit//100, 'floor arithmetic')
    # One bucket, one lifetime alias, two LP assets, separately rounded domains.
    budgets = []
    for n, r in ((3, 2), (1000, 1), (1000, 17), (1000, 65)):
        rows = [1+n, 1+1+1+n+2, 1+n, 1+2+n+2023, 1+r+n*(1+r), 1+2+2]
        batches = sum((x+7)//8 for x in rows)
        legs = 6+r
        commit = 2*batches + legs + 9
        budgets.append(dict(nfts=n, royalty_assets=r, rows=sum(rows), batches_each_way=batches,
                            funding_legs=legs, commit=commit, full_abort=commit+legs+1))
    require([(r['commit'],r['full_abort']) for r in budgets] ==
            [(537,546),(2034,2042),(6054,6078),(18114,18186)], 'terminal counts')
    return dict(lower_usd18=str(100*unit), upper_usd18=str(upper), deployed_min_usd18=str(required),
                nav_min_at_200bp_venue_usd18=str(venue), canonical_examples=budgets,
                scope='Illustrative marked values and direct-call lower bounds. No live prices, gas or performance.')


def roadmap():
    ledger = json.loads(read('docs/project-todo.json'))
    ids = [t['id'] for a in ledger['areas'] for t in a['tasks']]
    sections = re.split(r'^### (P[0-9]{2}) ', read('docs/ROADMAP.md'), flags=re.M)
    refs = {tag: sorted(set(re.findall(r'TODO\.md#task-([a-z0-9-]+)', body)))
            for tag,body in zip(sections[1::2], sections[2::2], strict=True)}
    require(len(set(ids)) == len(ids) == 83 and list(refs) == [f'P{i:02}' for i in range(1,24)], 'roadmap')
    require(all(refs.values()) and set(ids) == set().union(*refs.values()), 'ownership coverage')
    return refs


if __name__ == '__main__':
    print(json.dumps(dict(artwork=artwork(), sale=sale(), economics=economics(),
                          package_tasks=roadmap(), production_approved=False), indent=2, sort_keys=True))
