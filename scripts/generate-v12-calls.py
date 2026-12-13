"""Generate a read-only V12 call sheet from pinned compiler bytes and reviewed examples."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from zzz_ops import deployment_plan as deploy, function_reference as ref, operator_reference as op
from zzz_ops.abi import keccak256

# Use the same admission and exact V10 parent as the release inventory.
work = runpy.run_path(str(ROOT / 'scripts/check-fixed-artwork-workload.py'))
W, A = work['W'], work['A']
require = op.require
CATALOGUE = '47362482a8082b1368cc6ca28a3bbc39a36596c396d74fb6febc65c6a01613da'
EXAMPLES = 'd65857684bd77b19406ba025f76e638cdd7b04099553458e734b60932c196ea1'
NEW = {
    'MINT_ARTWORK_PROFILE()': ('R', 'Read fixed mint profile', []),
    'artworkOrderHash()': ('R', 'Check immutable artwork order', []),
    'artworkAtOrdinal(uint256)': ('R', 'Preview fixed ordinal traits', [1]),
    'canonicalWriteHeader(uint256)': ('M', 'Restore total minted count', ['$MINTED_COUNT']),
    'canonicalWriteRecord(uint256,(uint256,address,address,uint8))':
        ('M', 'Restore ownership and mint identity',
         ['$ORDINAL', ['$NFT_ID', '$CURRENT_OWNER', '$ORIGINAL_MINT_RECIPIENT', '$MINT_STAGE']]),
}
SHORT = {
    'ZZZMigration.claimPrincipal(uint256,address)': 'Claim unpaid exit principal',
    'ZZZNFT.traitsReady(uint256)': 'Check artwork assignment',
    'ZZZNFT.rarityOf(uint256)': 'Read assigned rarity index',
    'ZZZNFT.colorOf(uint256)': 'Read primary color index',
    'ZZZNFT.paletteOf(uint256)': 'Read fixed palette index',
    'ZZZNFT.patternOf(uint256)': 'Read fixed pattern index',
    'ZZZCanonicalHandoff.SCHEMA()': 'Verify canonical V12 identity',
    'ZZZProtocolPolicy.mintFingerprint()': 'Check sale policy commitment',
}
INLINE_GUARDS = {
    'ZZZAccessController': {'bind', 'bindProtocolPolicy', 'seal', 'startPreparation', 'cancelPreparation',
                            'setKeeper', 'setGuardian', 'setPaused', 'proposeGovernance'},
    'ZZZMigrationBudget': {'setLossLimits', 'setCompoundInterval'},
    'ZZZCanonicalHandoff': {'prepareImport', 'recoverCancelledRoyalties'},
    'ZZZNFT': {'updateAllowList', 'updateAllowedFeeRecipient', 'updateCreatorPayoutAddress',
               'updateDropURI', 'updatePayer', 'updatePublicDrop'},
    'ZZZRoyaltyRewards': {'allocateUnallocated', 'allocateAllUnallocated'},
}


def parent(filename, pin):
    raw = W['git']('show', A['BASE_REVISION'] + ':docs/' + filename)
    require(ref.sha(raw) == pin, 'Wrong parent ' + filename)
    return W['decode_json'](raw, filename)


def origins(name, path, nodes):
    contract, = [node for source, node in nodes.values() if source == path and name == node['name']]
    origins = {}
    for ancestor in contract['linearizedBaseContracts']:
        source, node = nodes[ancestor]
        for member in node['nodes']:
            selector = member.get('functionSelector')
            if not selector and member.get('kind') == 'receive':
                selector = 'receive'
            if not selector and member.get('kind') == 'constructor' and node is contract:
                selector = 'constructor'
            if selector:
                origins.setdefault(selector, (source, member))
    return origins


def field(p):
    if p['type'].startswith('tuple'):
        typ = '(' + ', '.join(field(c) for c in p['components']) + ')' + p['type'][5:]
    else:
        typ = p['type']
    return typ + ((' ' + p['name']) if p.get('name') else '')


def verify_capsule(capsule):
    manifest = A['load_manifest']()
    for row in manifest['files']:
        require(ref.sha(A['read_file'](capsule.resolve(), row['path'])) == row['sha256'], 'Capsule mismatch')


def build(capsule):
    verify_capsule(capsule)
    art = deploy.Artifacts(build_profile=deploy.FIXED_ARTWORK_BUILD_PROFILE, source_capsule=capsule)
    original = parent('function-reference.json', CATALOGUE)
    examples = parent('operator-call-examples.json', EXAMPLES)
    prior = op.check_examples(original, examples)
    notes = (ROOT / 'profiles/fixed-artwork/FUNCTIONS.md').read_bytes()
    require(ref.sha(notes) == work['DELTA'], 'V12 notes drift')
    nodes = {node['id']: (p, node) for p, src in art.output['sources'].items()
             for node in src['ast']['nodes'] if node['nodeType'] == 'ContractDefinition'}
    source = {p: entry['content'].encode() for p, entry in art.input['sources'].items()}
    targets, inline, seen_new = {}, set(), set()
    for contract in original['contracts']:
        name, path = contract['name'], contract['source']
        abi = art.output['contracts'][path][name]['abi']
        before = work['callables'](original['abi_snapshot'][name]['abi'])
        current = work['callables'](abi)
        work['compare'](name, before, current, notes.decode())
        decl = origins(name, path, nodes)
        records, used = [], set()
        for (kind, sig), entry in current.items():
            ident = name + '.' + sig
            if (kind, sig) in before:
                template = examples['rows'][ident]
                access = prior[ident]['access']
                # The selector survived V10, but the V12 controller requires Policy2.
                if ident == 'ZZZAccessController.bindProtocolPolicy(address)':
                    access = ('Bootstrap only, once before sealing. The implementation must have code, '
                              'access() equal to this controller and PROTOCOL_POLICY_VERSION() equal to 2.')
            else:
                require(name == 'ZZZNFT' and sig in NEW, 'Unreviewed V12 example')
                role, short, args = NEW[sig]
                seen_new.add(sig)
                template = dict(role=role, short=short, arguments=args, value=None)
                access = 'Only the NFT canonical companion during import.' if role == 'M' else 'Public read.'
            role = template['role']
            inputs = entry.get('inputs', [])
            for p, value in zip(inputs, template['arguments'], strict=True):
                op.validate_value(p, value)
            require((template['value'] is not None) == (entry['stateMutability'] == 'payable'), ident)
            selector = keccak256(sig.encode())[:4].hex() if kind == 'function' else kind
            require(selector in decl and selector not in used, 'Selector or origin mismatch ' + ident)
            used.add(selector)
            file, member = decl[selector]
            offset, length, file_id = map(int, member['src'].split(':'))
            require(file_id == art.output['sources'][file]['id'] and
                    0 <= offset < offset + length <= len(source[file]), 'Declaration mismatch')
            line = source[file].count(b'\n', 0, offset) + 1
            guards = [m['modifierName']['name'] for m in member.get('modifiers', [])]
            require(('onlyKeeper' in guards) == (role == 'K'), 'Keeper authority mismatch ' + ident)
            if set(guards) & {'onlyGovernance', 'governance', 'onlyDrainGovernance'}:
                require(role in {'B','G'}, 'Management authority mismatch ' + ident)
            elif role in {'B','G'}:
                inline.add((name, entry['name']))
            is_read = entry['stateMutability'] in ('view','pure')
            if is_read and role == 'R' and guards:
                require('only' in access.lower(), 'Check restricted read ' + ident)
            if kind == 'function':
                call = entry['name']
                selector = '0x' + selector
            else:
                call = kind
            args = ', '.join(op.display(value) for value in template['arguments'])
            example = call + '(' + args + ')'
            if template['value'] is not None:
                example += ' value=' + op.display(template['value']) + ' wei'
            short = SHORT.get(ident, template['short'])
            require(1 <= len(short.split()) <= 5, 'Short label missing or too long')
            records.append(dict(name=call, signature=sig, kind=kind, role=role, read=is_read,
                access=access, guards=guards, selector=selector, example=example, short=short,
                inputs=', '.join(map(field, inputs)), outputs=', '.join(map(field, entry.get('outputs', []))),
                source=file, line=line, mutability=entry['stateMutability'], abi=entry))
        targets[name] = records
    require(inline == {(name, method) for name, calls in INLINE_GUARDS.items() for method in calls},
            'Review changed inline and delegated authorization paths')
    require(seen_new == set(NEW), 'Incomplete V12 operator examples')
    require(set(targets) == {n for _, _, group in op.GROUPS for n in group}, 'Contract group drift')
    records = [r for calls in targets.values() for r in calls]
    require(Counter(r['kind'] for r in records) == {'function':948,'constructor':40,'receive':13},
            'Callable inventory drift')
    verify_capsule(capsule)
    return targets


def render(targets):
    lines = [
        '# Fixed-artwork V12 call sheet', '',
        'Use with the [operator manual](OPERATOR_MANUAL.md) and the [fixed build](../profiles/fixed-artwork/FUNCTIONS.md). '
        'These are unsigned templates for 948 functions, 40 constructors and 13 ETH receivers. '
        'Select the deployment by runtime hash first. Do not enter example symbols in a wallet.', '',
        'Before any action confirm the current role, seal, pause, canonical and exit state at one block. '
        'Resolve [amounts, IDs and review hashes](OPERATOR_MANUAL.md#resolve-ids-hashes-and-amounts) again after any drift. '
        'Use full NFT IDs unless the field specifies an ordinal. Use integer wei for ETH, raw token units for ZZZ, '
        'USD × 10¹⁸ for USD amounts, Unix seconds for deadlines and 100 basis points per percent. '
        'A liquidity minimum is in Uniswap liquidity units. Re-simulate the exact calldata, caller and separate value. '
        'Preserve pending receipts and never resend on an ambiguous outcome.', '',
        'G indicates a management operation. B is bootstrap, K an authorized keeper, H a holder or permitted caller, '
        'N a nominee, P a public operation, M a bound module, C an authenticated callback, R a read and D construction. '
        'Review the caller column for every exception. Modifiers alone omit inline and delegated checks. '
        'A guarded read may require a specific caller. A pure unsupported setter always reverts.', '',
        'Each row gives the deployed target under its contract heading, selector, ABI types in order, template, '
        'return shape, caller and source declaration in the [assembled capsule](DEPLOYMENT_PREPARATION.md#fixed-artwork-release-candidate). '
        'Source lines point to the implementing base or generated getter declaration. Parentheses in a type denote one '
        'tuple. Quoted examples inside tuples preserve integer precision. For receive use empty calldata only. '
        'For a transaction with return values use simulation and check events and resulting state after confirmation.', '',
        '**Critical boundaries.** The public drop uses SeaDrop. TEAM and ALLOWLIST retain Merkle proofs. '
        'Check [mint3 identities](../profiles/fixed-artwork/FUNCTIONS.md#verify-the-profile-before-using-it) before configuring. '
        'Do not call the NFT callback or Vault fixture to mint. Principal return is irreversible. '
        'The owner fallback is available in Ready for positive unpaid allocations, even before a batch. '
        'Manual risk exceptions require a separate paused governance review. No bypass or signing is implied here.', '',
        '## Find a contract', '',
    ]
    for _, title, names in op.GROUPS:
        lines.append('- **' + title + '** — ' + ' · '.join(
            '[' + name.removeprefix('ZZZ') + '](#' + name.lower() + ')' for name in names))
    for _, title, names in op.GROUPS:
        lines.extend(['', '## ' + title, ''])
        for name in names:
            lines.extend(['### ' + name, ''])
            grouped = {}
            for r in targets[name]:
                role = r['role']
                category = ('Setup and management' if role in 'BGN' else 'Keeper' if role == 'K'
                            else 'Construction and receiving' if r['kind'] != 'function'
                            else 'Bound calls' if role in 'MC' else 'Reads' if r['read'] else 'User and public calls')
                grouped.setdefault(category, []).append(r)
            for category in ('Setup and management','Keeper','User and public calls','Reads','Bound calls','Construction and receiving'):
                if category not in grouped:
                    continue
                lines.extend(['**' + category + '**', '',
                    '| Function and selector | Inputs → outputs | Example | Purpose | Caller, direct modifiers and source |',
                    '| --- | --- | --- | --- | --- |'])
                for r in sorted(grouped[category], key=lambda v: v['signature']):
                    origin = r['source'] + ':' + str(r['line'])
                    gates = ' '.join(r['guards'])
                    auth = ref._text(r['access']) + ('<br>`' + gates + '`' if gates else '')
                    fields = ('`' + r['role'] + '` `' + r['signature'] + '`<br>`' + r['selector'] + '` ' + r['mutability'],
                              '`(' + r['inputs'] + ')` → `(' + r['outputs'] + ')`',
                              '`' + r['example'] + '`', r['short'], auth + '<br>`' + origin + '`')
                    lines.append('| ' + ' | '.join(fields) + ' |')
                lines.append('')
    return '\n'.join(lines).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-capsule', required=True, type=Path)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument('--check', type=Path)
    target.add_argument('--output', type=Path)
    args = parser.parse_args()
    targets = build(args.source_capsule)
    payload = render(targets)
    if args.check:
        require(W['bounded_read'](args.check, 1024**2) == payload, 'V12 call sheet drift')
    else:
        with args.output.open('xb') as f:
            f.write(payload)
    print(json.dumps(dict(contracts=len(targets), roles=Counter(r['role'] for group in targets.values()
                          for r in group), bytes=len(payload), sha256=ref.sha(payload)), sort_keys=True))


if __name__ == '__main__':
    main()
