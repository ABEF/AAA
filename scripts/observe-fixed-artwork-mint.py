"""Read the configured, unsealed V12 sale at a reviewed canonical block.

This scoped check is separate from full production admission. No overrides,
signer, transactions, approvals, platform calls or latest-state substitutions.
"""
import argparse
import os
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops import deployment_plan as D, opensea_drop as drop
from zzz_ops import production_observer as chain
from zzz_ops.abi import address, calldata, keccak256, word
from zzz_ops.production_v15 import CONFIG_TYPES, configuration_hashes
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, request_scope


ROLES = ('access', 'protocol_policy', 'canonical', 'vault', 'nft', 'metadata_renderer',
         'royalty_rewards', 'seadrop_mint')
REVISIONS = ('sale_revision', 'helper_revision', 'mint_end_revision')


def template():
    return dict(schema=1, build=D.FIXED_ARTWORK_BUILD_PROFILE, chain_id=4663,
                genesis_hash=None, observed_block=dict(number=None, hash=None, timestamp=None),
                minimum_confirmations=None, bootstrap=None, governance=None,
                content_uri=None, manifest_review_hash=None, mint_paused=None, protocol_paused=None,
                **{name: None for name in REVISIONS},
                contracts={role: dict(address=None, runtime_keccak256=None) for role in ROLES})


class Mismatch(ValueError):
    """Only code-owned labels may be reported to the operator."""


def require(ok, label):
    if not ok:
        raise Mismatch(label)


def validate(plan, manifest, capsule):
    drop._keys(plan, template())
    require(capsule is not None and type(plan['schema']) is int and plan['schema'] == 1
            and plan['build'] == D.FIXED_ARTWORK_BUILD_PROFILE and type(plan['chain_id']) is int
            and plan['chain_id'] == 4663, 'profile')
    drop._keys(plan['observed_block'], ('number', 'hash', 'timestamp'))
    chain._hash(plan['genesis_hash'])
    chain._hash(plan['observed_block']['hash'])
    for n in ('number', 'timestamp'):
        value = plan['observed_block'][n]
        require(type(value) is int and 0 < value < 2**64, n)
    depth = plan['minimum_confirmations']
    require(type(depth) is int and 1 <= depth <= 1024, 'depth')
    for key in REVISIONS:
        value = plan[key]
        require(type(value) is int and (0 if key == 'mint_end_revision' else 1) <= value < 2**64, key)
    require(type(plan['mint_paused']) is bool, 'mint pause')
    require(type(plan['protocol_paused']) is bool, 'protocol pause')
    D.validate_artwork_directory(plan['content_uri'])
    drop._keys(plan['contracts'], ROLES)
    addresses = {}
    for role, record in plan['contracts'].items():
        drop._keys(record, ('address', 'runtime_keccak256'))
        addresses[role] = address(record['address'])
        chain._hash(record['runtime_keccak256'])
    addresses['seadrop'] = D.SEADROP
    require(len(set(addresses.values())) == len(addresses), 'role collision')
    for role in ('bootstrap', 'governance'):
        require(address(plan[role]) not in addresses.values(), 'authority collision')
    drop.check(manifest, source_capsule=capsule)
    req = manifest['request']
    require(plan['manifest_review_hash'] == manifest['review_hash'] and req['chain_id'] == '4663'
            and req['seadrop'] == D.SEADROP and req['seadrop_runtime_keccak256'] == D.SEADROP_HASH
            and req['nft_contract'] == addresses['nft'] and req['release_unused_team_to_public'] is False
            and req['creator_payout_address'] not in addresses.values(), 'sale identity')
    return addresses


def expected(plan, manifest, a):
    """Build only code-owned static calls, including bounded address-list returns."""
    req, config = manifest['request'], manifest['mint_config']
    recipient = req['creator_payout_address']
    price = int(req['mint_price_wei'])
    end = int(config['publicEnd']) if plan['mint_end_revision'] else 0
    sale = (price, recipient, 0, plan['sale_revision'])
    mint = keccak256(bytes.fromhex(''.join(chain._word(x) for x in (a['protocol_policy'], *sale))))
    commits = configuration_hashes(
        {'helpers': {'seadrop_mint': {'address': a['seadrop_mint']}},
         'modules': {r: {'address': a[r]} for r in ('access', 'nft')}},
        dict(mint_config=config, expected_mint_price_wei=price, sea_drop=D.SEADROP,
             sea_drop_runtime_hash=D.SEADROP_HASH, revision=plan['helper_revision'],
             configuration_review_hash=manifest['review_hash']))
    calls = []

    def add(role, signature, values, *args):
        if not isinstance(values, tuple):
            values = (values,)
        calls.append((role, signature, calldata(signature, *args), '0x' + ''.join(chain._word(x) for x in values)))

    for role in ('vault', 'nft', 'canonical'):
        add('access', 'module(bytes32)', a[role], '0x' + keccak256(chain.MODULE_IDS[role].encode()).hex())
    for role in ('vault', 'nft', 'canonical', 'metadata_renderer', 'protocol_policy', 'seadrop_mint'):
        add(role, 'access()', a['access'])
    for sig, value in (('bootstrap()', plan['bootstrap']), ('governance()', plan['governance']),
                       ('pendingGovernance()', 0), ('paused()', int(plan['protocol_paused'])),
                       ('protocolPolicy()', a['protocol_policy']), ('isSealed()', 0), ('canonicalState()', 0),
                       ('preparationActive()', 0), ('lpExitStarted()', 0)):
        add('access', sig, value)
    add('access', 'canConfigure(address)', 1, plan['bootstrap'])
    add('canonical', 'SCHEMA()', '0x' + keccak256(D.FIXED_ARTWORK_CANONICAL_SCHEMA.encode()).hex())
    add('canonical', 'phase()', 0)
    add('protocol_policy', 'PROTOCOL_POLICY_VERSION()', 2)
    add('protocol_policy', 'salePolicy()', sale)
    add('protocol_policy', 'validateMintRecipient()', ())
    for sig in ('mintFingerprint()', 'saleFingerprint()'):
        add('protocol_policy', sig, '0x' + mint.hex())
    for sig, value in (('canonicalChainId()', 4663), ('sequence()', 0), ('mintPrice()', price),
                       ('mintProceedsRecipient()', recipient)):
        add('vault', sig, value)
    for sig, value in (('MINT_ARTWORK_PROFILE()', 3), ('artworkOrderHash()', D.FIXED_ARTWORK_ORDER_HASH),
                       ('metadataRenderer()', a['metadata_renderer']), ('royaltyRewards()', a['royalty_rewards']),
                       ('seaDropMint()', a['seadrop_mint']), ('mintPaused()', int(plan['mint_paused'])),
                       ('MAX_SUPPLY()', 1000), ('mintedCount()', 0)):
        add('nft', sig, value)
    calls.append(('nft', 'artworkBaseURI()', calldata('artworkBaseURI()'),
                  '0x' + D.encode_constructor(('string',), (plan['content_uri'],)).hex()))
    add('nft', 'artworkAtOrdinal(uint256)', (1, 1, 0, 1), 1)
    add('nft', 'artworkAtOrdinal(uint256)', (0, 0, 1, 0), 1000)
    add('nft', 'royaltyInfo(uint256,uint256)', (a['royalty_rewards'], 500), 0, 10000)
    for sig, value in (('nft()', a['nft']), ('canonicalController()', a['access']),
                       ('ROYALTY_SETTLEMENT_VERSION()', 4), ('ROYALTY_ALLOCATION_VERSION()', 2),
                       ('ACTIVATION_WINDOW()', 3600), ('mintEnd()', end), ('mintEndRevision()', plan['mint_end_revision']),
                       ('royaltiesOpenAt()', end + 3600 if end else 0), ('royaltiesOpen()', 0)):
        add('royalty_rewards', sig, value)
    typed = tuple(int(word(config[k], t), 16) for k, t in zip(drop.CONFIG_FIELDS, CONFIG_TYPES, strict=True))
    for sig, value in (('MINT_INTEGRATION_VERSION()', 1), ('nft()', a['nft']), ('seaDrop()', D.SEADROP),
                       ('seaDropCodeHash()', D.SEADROP_HASH), ('configured()', 1), ('minting()', 0),
                       ('revision()', plan['helper_revision']), ('reviewedMintPrice()', price),
                       ('configurationReviewHash()', manifest['review_hash']), ('mintConfig()', typed),
                       ('configurationHash()', commits[0]), ('configurationValuesHash()', commits[1]),
                       ('totalMinted()', 0), ('currentPhase()', 0)):
        add('seadrop_mint', sig, value)
    for phase in (1, 2, 3):
        add('seadrop_mint', 'phaseMinted(uint8)', 0, phase)
    public = (price, config['publicStart'], config['publicEnd'], config['publicWalletLimit'], config['feeBps'], 1)
    add('seadrop_mint', 'expectedPublicDrop()', public)
    nft = a['nft']
    add('seadrop', 'getPublicDrop(address)', public, nft)
    add('seadrop', 'getAllowListMerkleRoot(address)', manifest['allowlist_root'], nft)
    add('seadrop', 'getCreatorPayoutAddress(address)', recipient, nft)
    add('seadrop', 'getAllowedFeeRecipients(address)', (32, 1, req['fee_recipient']), nft)
    add('seadrop', 'getFeeRecipientIsAllowed(address,address)', 1, nft, req['fee_recipient'])
    for sig in ('getSigners(address)', 'getTokenGatedAllowedTokens(address)'):
        add('seadrop', sig, (32, 0), nft)
    payers = req['allowed_payers']
    add('seadrop', 'getPayers(address)', (32, len(payers), *payers), nft)
    for payer in payers:
        add('seadrop', 'getPayerIsAllowed(address,address)', 1, nft, payer)
    return calls


def observe(plan, manifest, capsule, rpc):
    addresses = validate(plan, manifest, capsule)
    calls = expected(plan, manifest, addresses)
    reader = chain.Observer(rpc, plan)
    start = int(manifest['mint_config']['teamStart'])
    with request_scope(Budget(seconds=60, calls=256, posts=512)):
        reader.anchor()
        require(reader.start['timestamp'] <= reader.head['timestamp'] < start, 'pre-sale chronology')
        for role, target in addresses.items():
            pin = D.SEADROP_HASH if role == 'seadrop' else plan['contracts'][role]['runtime_keccak256']
            require(reader.code(target) == pin.lower(), role + ' runtime')
        for role, signature, data, wanted in calls:
            result = reader.request('eth_call', [
                {'to': addresses[role], 'data': data, 'gas': hex(chain.MAX_GETTER_GAS)}, reader.block])
            require(isinstance(result, str) and len(result) == len(wanted)
                    and re.fullmatch('0x[0-9a-fA-F]*', result), role + '.' + signature)
            if signature == 'getPayers(address)':
                # The contract canonicalizes payer order. Preserve the array offset,
                # length and every 32-byte address, rejecting duplicates or dirty bits.
                result = result[:130] + ''.join(sorted(result[i:i+64].lower() for i in range(130, len(result), 64)))
            require(result.lower() == wanted.lower(), role + '.' + signature)
        reader.finish()
        require(reader.head['timestamp'] < start, 'sale started during read')
    return dict(schema=1, scope='unsealed_v12_configured_sale_only', build=plan['build'],
                anchor=reader.start, final_head=reader.head, runtime_count=len(addresses), getter_count=len(calls),
                plan_sha256=D.sha(drop.canonical(plan)), manifest_review_hash=manifest['review_hash'],
                expectation_sha256=D.sha(drop.canonical(calls)), mint_end_set=bool(plan['mint_end_revision']),
                mint_paused=plan['mint_paused'], protocol_paused=plan['protocol_paused'],
                interim_without_deadline=not bool(plan['mint_end_revision']),
                prelaunch_snapshot_matched=True, production_approved=False,
                opensea_accepted=False, full_inventory_verified=False, ready_for_submission=False,
                sealing_authorized=False)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError('invalid arguments')


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--template', action='store_true')
    for key in ('input', 'manifest', 'source-capsule'):
        parser.add_argument('--' + key, type=Path)
    parser.add_argument('--rpc-env')
    try:
        args = parser.parse_args(argv)
        inputs = (args.input, args.manifest, args.source_capsule, args.rpc_env)
        if args.template:
            require(not any(inputs), 'unexpected template options')
            output = template()
        else:
            require(all(inputs) and re.fullmatch(r'[A-Z][A-Z0-9_]{0,63}', args.rpc_env)
                    and not re.search(r'PRIVATE|SECRET|PASSWORD|MNEMONIC|SIGNER|KEY', args.rpc_env), 'missing inputs')
            with args.input.open('rb') as f:
                plan = drop.decode(f.read(drop.MAX_INPUT+1))
            with args.manifest.open('rb') as f:
                manifest = drop.decode(f.read(drop.MAX_OUTPUT+1), drop.MAX_OUTPUT)
            output = observe(plan, manifest, args.source_capsule, Rpc([os.environ[args.rpc_env]], 4663, retries=2))
        drop.publish(args.output, drop.render(output))
        return 0
    except Mismatch as error:
        print(f'V12 pre-sale read refused at {error}. No review saved.', file=sys.stderr)
        return 1
    except Exception:
        # Never echo provider exceptions, credentials or sensitive inputs.
        print('V12 pre-sale read refused. Check the reviewed plan, source, chain and configured sale.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
