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
from zzz_ops.protocol_policy import DOMAINS
from zzz_ops.production_v15 import CONFIG_TYPES, configuration_hashes
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import Budget, request_scope


ROLES = ('access', 'protocol_policy', 'canonical', 'vault', 'nft', 'metadata_renderer',
         'royalty_rewards', 'seadrop_mint')
REVISIONS = ('sale_revision', 'helper_revision', 'mint_end_revision')
POLICY_DOMAINS = ('entry', 'maintenance', 'gas', 'metadata')
LP_MODULES = ('rewards', 'pools', 'migration', 'buyback')
LP_CONTROLLED = LP_MODULES + ('activation_assets_factory', 'activation_assets', 'rewards_canonical', 'lp_converter')
LP_ROLES = LP_CONTROLLED + ('lp_v4_executor', 'zzz')


def template(*, with_policy=False):
    roles = ROLES + LP_ROLES if with_policy else ROLES
    plan = dict(schema=2 if with_policy else 1, build=D.FIXED_ARTWORK_BUILD_PROFILE, chain_id=4663,
                genesis_hash=None, observed_block=dict(number=None, hash=None, timestamp=None),
                minimum_confirmations=None, bootstrap=None, governance=None,
                content_uri=None, manifest_review_hash=None, mint_paused=None, protocol_paused=None,
                **{name: None for name in REVISIONS},
                contracts={role: dict(address=None, runtime_keccak256=None) for role in roles})
    if with_policy:
        # Sale terms already come from the exact reviewed manifest and sale_revision.
        plan['policy2'] = dict(configuration_hash=None, configuration_revision=None, royalty_balance_gas=None,
                               **{d: dict.fromkeys(DOMAINS[d][2]) for d in POLICY_DOMAINS})
        plan['lp_rewards'] = dict(keeper=None, converter_enabled=None, conversion_loss_bps=None, zzz_decimals=None)
    return plan


class Mismatch(ValueError):
    """Only code-owned labels may be reported to the operator."""


def require(ok, label):
    if not ok:
        raise Mismatch(label)


def validate(plan, manifest, capsule, *, with_policy=False):
    schema = template(with_policy=with_policy)
    drop._keys(plan, schema)
    require(capsule is not None and type(plan['schema']) is int and plan['schema'] == schema['schema']
            and plan['build'] == D.capsule_profile(capsule) and type(plan['chain_id']) is int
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
    drop._keys(plan['contracts'], schema['contracts'])
    addresses = {}
    for role, record in plan['contracts'].items():
        drop._keys(record, ('address', 'runtime_keccak256'))
        addresses[role] = address(record['address'])
        chain._hash(record['runtime_keccak256'])
    addresses['seadrop'] = D.SEADROP
    require(len(set(addresses.values())) == len(addresses), 'role collision')
    dependencies = set(D.NATIVE.values())
    allowed = {D.NATIVE['zzz']} if with_policy else set()
    require(dependencies.intersection(addresses.values()) == allowed, 'dependency collision')
    reserved = dependencies.union(addresses.values())
    for role in ('bootstrap', 'governance'):
        require(address(plan[role]) not in reserved, 'authority collision')
    drop.check(manifest, source_capsule=capsule)
    req = manifest['request']
    require(plan['manifest_review_hash'] == manifest['review_hash'] and req['chain_id'] == '4663'
            and req['seadrop'] == D.SEADROP and req['seadrop_runtime_keccak256'] == D.SEADROP_HASH
            and req['nft_contract'] == addresses['nft'] and req['release_unused_team_to_public'] is False,
            'sale identity')
    require(req['creator_payout_address'] not in reserved, 'mint recipient collision')
    require(not int(req['fee_bps']) or req['fee_recipient'] not in reserved, 'fee recipient collision')
    if with_policy:
        lp = plan['lp_rewards']
        drop._keys(lp, schema['lp_rewards'])
        require(type(lp['converter_enabled']) is bool, 'converter enabled')
        drop._uint(lp['conversion_loss_bps'], 1000)
        drop._uint(lp['zzz_decimals'], 18)
        require(addresses['zzz'] == D.NATIVE['zzz'], 'fixed ZZZ')
        require(address(lp['keeper']) not in reserved, 'authority collision')
    return addresses


def policy_terms(plan):
    """Match the Policy2 ABI, constructor domains and setter bounds before RPC."""
    section = plan['policy2']
    drop._keys(section, template(with_policy=True)['policy2'])
    revision = drop._uint(section['configuration_revision'], 2**64 - 1)
    cap = drop._uint(section['royalty_balance_gas'], 1_000_000, minimum=10_000)
    commitment = chain._hash(section['configuration_hash'])
    terms = {}
    # Policy2 retains the five static tuple layouts. The historical Policy1
    # identity and VRF readers must never be used for this release.
    for domain in POLICY_DOMAINS:
        _, _, names, widths = DOMAINS[domain]
        fields = section[domain]
        drop._keys(fields, names)
        values = tuple(drop._uint(fields[name], 2**width - 1)
                       for name, width in zip(names, widths, strict=True))
        require(values[-1] > 0, domain + ' revision')
        terms[domain] = values
    activation, growth, idle, _ = terms['entry']
    require(10**18 <= growth <= activation and idle <= 4000, 'entry terms')
    require(terms['maintenance'][0] <= 4000, 'maintenance terms')
    require(all(100_000 <= v <= 1_000_000 for v in terms['gas'][:-1]), 'gas terms')
    require(0 < terms['metadata'][0] < terms['metadata'][1], 'metadata terms')
    # Every setter advances exactly one domain and the global revision.
    # setRoyaltyBalanceGas increments the gas revision, including cap-only edits.
    require(revision == plan['sale_revision'] - 1 + sum(v[-1] - 1 for v in terms.values()),
            'configuration revision')
    return terms, cap, revision, commitment


def policy_expectations(add, plan, target):
    terms, cap, revision, commitment = policy_terms(plan)
    for domain, values in terms.items():
        getter, fingerprint, _, _ = DOMAINS[domain]
        raw = bytes.fromhex(''.join(chain._word(x) for x in (target, *values)))
        add('protocol_policy', getter, values)
        add('protocol_policy', fingerprint, '0x' + keccak256(raw).hex())
    for getter, value in zip(('payoutGas()', 'sourceCallGas()', 'royaltySyncGas()'), terms['gas'][:-1], strict=True):
        add('protocol_policy', getter, value)
    add('protocol_policy', 'royaltyBalanceGas()', cap)
    add('protocol_policy', 'configurationRevision()', revision)
    add('protocol_policy', 'configurationHash()', commitment)


def lp_expectations(add, plan, a):
    """Prove the two LP books and converter bindings before the setup paths close."""
    lp = plan['lp_rewards']
    keeper = address(lp['keeper'])
    add('access', 'keepers(address)', 1, keeper)
    # Configured membership does not authorize an unsealed keeper to trade.
    add('access', 'keeperAuthorized(address)', 0, keeper)
    if address(plan['governance']) != address(plan['bootstrap']):
        add('access', 'canConfigure(address)', 0, plan['governance'])
    for role in LP_MODULES:
        module = '0x' + keccak256(chain.MODULE_IDS[role].encode()).hex()
        add('access', 'module(bytes32)', a[role], module)
        add('access', 'moduleAuthorized(bytes32,address)', 0, module, a[role])
    for role in LP_CONTROLLED:
        add(role, 'access()', a['access'])
    add('access', 'activationAssetsFactory()', a['activation_assets_factory'])
    add('activation_assets_factory', 'assetsOf(address)', a['activation_assets'], a['pools'])
    add('pools', 'activationAssets()', a['activation_assets'])
    add('activation_assets', 'registry()', a['pools'])
    add('activation_assets', 'zzz()', a['zzz'])
    add('buyback', 'zzz()', a['zzz'])
    add('migration', 'currentZZZ()', a['zzz'])
    add('migration', 'zzzCodeHash()', plan['contracts']['zzz']['runtime_keccak256'])
    add('zzz', 'decimals()', int(lp['zzz_decimals']))
    add('rewards', 'LP_ALLOCATION_VERSION()', 1)
    add('rewards', 'MAX_ASSETS()', 2)
    add('rewards', 'canonicalModule()', a['rewards_canonical'])
    add('canonical', 'moduleAt(uint8)', a['rewards_canonical'], 3)
    add('rewards_canonical', 'rewards()', a['rewards'])
    add('rewards', 'assetCount()', 2)
    for index, asset in enumerate((D.ZERO, a['zzz'])):
        add('rewards', 'assets(uint256)', asset, index)
        add('rewards', 'isAsset(address)', 1, asset)
    add('rewards', 'converter()', a['lp_converter'])
    add('lp_converter', 'ledger()', a['rewards'])
    add('lp_converter', 'wrapper()', D.ZERO)
    add('lp_converter', 'v4Executor()', a['lp_v4_executor'])
    add('lp_v4_executor', 'parent()', a['lp_converter'])
    add('lp_converter', 'enabled()', int(lp['converter_enabled']))
    add('lp_converter', 'conversionLossBps()', int(lp['conversion_loss_bps']))
    add('zzz', 'allowance(address,address)', 0, a['rewards'], a['lp_converter'])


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
        # Native ETH is only a currency sentinel. Keep the general address
        # encoder strict for contracts, authorities and all other arguments.
        if role == 'rewards' and signature == 'isAsset(address)' and args == (D.ZERO,):
            data = '0x' + keccak256(signature.encode()).hex()[:8] + '00'*32
        else:
            data = calldata(signature, *args)
        calls.append((role, signature, data, '0x' + ''.join(chain._word(x) for x in values)))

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
    if plan['schema'] == 2:
        policy_expectations(add, plan, a['protocol_policy'])
        lp_expectations(add, plan, a)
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


# A second independently bounded pass. Both passes must refer to the identical
# policy plan (including the confirmed hash). A graph match is not a sale read.
PARTS = ('royalty_data_part0', 'royalty_data_part1')
INSTANCES = tuple(r[0] for r in D.TOP + D.INTERNAL) + PARTS
EXTRA_ROLES = tuple(r for r in INSTANCES + tuple(D.NATIVE) if r not in ROLES + LP_ROLES)


def bindings_template():
    return dict(schema=3, policy_plan=template(with_policy=True), guardian=None,
                sequencer=dict(address=None, runtime_keccak256=None),
                contracts={r: dict(address=None, runtime_keccak256=None) for r in EXTRA_ROLES})


def graph_inputs(plan, manifest, capsule):
    shape = bindings_template()
    drop._keys(plan, shape)
    require(type(plan['schema']) is int and plan['schema'] == 3, 'binding schema')
    base = plan['policy_plan']
    a = validate(base, manifest, capsule, with_policy=True)
    policy_terms(base)
    drop._keys(plan['contracts'], EXTRA_ROLES)
    records = {**base['contracts'], **plan['contracts']}
    seq = plan['sequencer']
    drop._keys(seq, shape['sequencer'])
    if seq['address'] == D.ZERO:
        require(seq['runtime_keccak256'] is None, 'no sequencer runtime')
    else:
        records['sequencer'] = seq
    for role, record in records.items():
        drop._keys(record, ('address', 'runtime_keccak256'))
        a[role] = address(record['address'])
        chain._hash(record['runtime_keccak256'])
    require(len(INSTANCES) == 39 and len(a) == len(set(a.values())), 'binding collision')
    require(all(a[k] == v for k, v in D.NATIVE.items()), 'native dependency')
    operator = {address(plan['guardian']), address(base['governance']), address(base['bootstrap'])}
    keeper = address(base['lp_rewards']['keeper'])
    require(keeper not in operator and set(a.values()).isdisjoint(operator | {keeper}), 'authority separation')
    req = manifest['request']
    require(req['creator_payout_address'] not in a.values() and
            (not int(req['fee_bps']) or req['fee_recipient'] not in a.values()), 'payment collision')
    # The inert CREATE children are exact payload bytes. Derive their runtime
    # commitments locally instead of accepting an old factory with the same ABI.
    build = D.Artifacts(build_profile=base['build'], source_capsule=capsule)
    if build.profile == D.GUARDED_BUILD_PROFILE:
        from zzz_ops.guarded_v12 import project
        from zzz_ops.preseal_plan import NATIVE_DEPENDENCIES
        for role, (target, pin) in NATIVE_DEPENDENCIES.items():
            require(a[role] == target and chain._hash(records[role]['runtime_keccak256']) == pin,
                    role+' guarded dependency')
        for role, expected in project(build, a).items():
            require(chain._hash(records[role]['runtime_keccak256']) == expected, role+' guarded runtime')
    code = bytes.fromhex(build.contract('ZZZRoyaltyRewards')[1]['evm']['bytecode']['object'])
    require(0 < len(code) <= 49146, 'royalty payload size')
    for role, chunk in zip(PARTS, (code[:24573], code[24573:]), strict=True):
        require(chain._hash(records[role]['runtime_keccak256']) == '0x'+keccak256(b'\x5f\x5f\xfd'+chunk).hex(),
                role+' payload')
    return a, records, code


def binding_calls(plan, a, code):
    base = plan['policy_plan']
    calls = []

    def add(role, signature, value, *args):
        calls.append((role, signature, calldata(signature, *args), '0x'+chain._word(value)))

    # Explicitly enumerate the release modules, never legacy bridge identifiers.
    for role in D.MODULES:
        key = '0x'+keccak256(chain.MODULE_IDS[role].encode()).hex()
        add('access', 'module(bytes32)', a[role], key)
        add('access', 'moduleAuthorized(bytes32,address)', 0, key, a[role])
    for role in INSTANCES:
        if role not in PARTS + ('access', 'royalty_factory', 'lp_balance_math', 'lp_v4_executor', 'royalty_rewards'):
            add(role, 'access()', a['access'])
    keeper = address(base['lp_rewards']['keeper'])
    guardian = address(plan['guardian'])
    bootstrap = address(base['bootstrap'])
    for who in sorted({guardian, keeper, bootstrap, address(base['governance'])}):
        add('access', 'keepers(address)', int(who == keeper), who)
        add('access', 'guardians(address)', int(who == guardian), who)
        add('access', 'canConfigure(address)', int(who == bootstrap), who)
    add('access', 'keeperAuthorized(address)', 0, keeper)
    for getter, value in (('bootstrap', bootstrap), ('governance', base['governance']),
                          ('pendingGovernance', 0), ('GOVERNANCE_VERSION', 2),
                          ('canonicalState', 0), ('canonicalSettling', 0), ('preparationActive', 0),
                          ('lpExitStarted', 0), ('paused', int(base['protocol_paused'])), ('isSealed', 0)):
        add('access', getter+'()', value)
    for role, getter, value in (
            ('canonical', 'phase', 0), ('canonical', 'incomingSource', 0),
            ('canonical', 'destinationController', 0), ('vault', 'canonicalChainId', 4663),
            ('vault_canonical', 'originChain', 4663), ('vault', 'sequence', 0),
            ('nft', 'mintedCount', 0), ('nft', 'mintPaused', int(base['mint_paused'])),
            ('nft', 'MINT_ARTWORK_PROFILE', 3), ('nft', 'artworkOrderHash', D.FIXED_ARTWORK_ORDER_HASH),
            ('protocol_policy', 'PROTOCOL_POLICY_VERSION', 2), ('migration', 'CUSTODY_VERSION', 5),
            ('vault', 'ACCOUNTING_VERSION', 7), ('strategy', 'PORTFOLIO_VERSION', 2),
            ('strategy', 'MAINTENANCE_POLICY_VERSION', 3), ('strategy', 'REBALANCE_CONFIRMATION_VERSION', 3),
            ('migration_budget', 'IDLE_COMPOUNDING_VERSION', 4), ('activation_entry', 'ENTRY_ROUTING_VERSION', 3),
            ('liquidity', 'LP_ROUTING_VERSION', 3), ('liquidity', 'EXECUTION_PRICE_VERSION', 1),
            ('oracle', 'PRICING_VERSION', 2), ('oracle', 'sequencerFeed', a.get('sequencer', 0)),
            ('seadrop_mint', 'seaDropCodeHash', D.SEADROP_HASH), ('lp_converter', 'wrapper', 0),
            ('royalty_factory', 'CODE_STORAGE_VERSION', 2), ('royalty_factory', 'creationCodeLength', len(code)),
            ('royalty_factory', 'royaltyCodeHash', '0x'+keccak256(code).hex())):
        add(role, getter+'()', value)
    for i, role in enumerate(PARTS):
        add('royalty_factory', f'part{i}()', a[role])
        add('royalty_factory', f'part{i}CodeHash()', plan['contracts'][role]['runtime_keccak256'])
    for slot, role in enumerate(('nft_canonical', 'vault_canonical', 'membership', 'rewards_canonical',
                                 'royalty_rewards', 'fees_canonical')):
        add('canonical', 'moduleAt(uint8)', a[role], slot)
    add('activation_assets_factory', 'assetsOf(address)', a['activation_assets'], a['pools'])
    venue = dict(poolManager='pool_manager', stateView='state_view')
    manager = dict(venue, permit2='permit2', positionManager='position_manager', balancingRouter='balancing_router')
    links = {
        'access': dict(protocolPolicy='protocol_policy', canonicalHandoff='canonical',
                       royaltyFactory='royalty_factory', activationAssetsFactory='activation_assets_factory'),
        'royalty_factory': dict(controller='access'),
        'vault': dict(canonicalModule='vault_canonical', migrationBudget='migration_budget'),
        'vault_canonical': dict(vault='vault', originVault='vault'),
        'migration_budget': dict(vault='vault'),
        'nft': dict(canonicalModule='nft_canonical', royaltyRewards='royalty_rewards', claimRouter='claim_router',
                    metadataRenderer='metadata_renderer', seaDropMint='seadrop_mint'),
        'nft_canonical': dict(nft='nft'),
        'seadrop_mint': dict(nft='nft', seaDrop='seadrop'),
        'royalty_rewards': dict(nft='nft', canonicalController='access'),
        'claim_router': dict(nft='nft', royalties='royalty_rewards'),
        'fees': dict(canonicalModule='fees_canonical'), 'fees_canonical': dict(fees='fees'),
        'rewards': dict(canonicalModule='rewards_canonical', converter='lp_converter'),
        'rewards_canonical': dict(rewards='rewards'),
        'lp_converter': dict(ledger='rewards', v4Executor='lp_v4_executor'),
        'lp_v4_executor': dict(parent='lp_converter'),
        'oracle': dict(contributionPricing='contribution_pricing'),
        'contribution_pricing': dict(oracle='oracle'),
        'pools': dict(activationAssets='activation_assets', activationEntry='activation_entry'),
        'activation_entry': dict(registry='pools', activationAssets='activation_assets'),
        'activation_assets': dict(registry='pools', zzz='zzz'),
        'migration': dict(validation='custody_validation', currentZZZ='zzz'),
        'custody_validation': dict(migration='migration'), 'buyback': dict(zzz='zzz'),
        'strategy': dict(portfolioPolicy='portfolio_policy', rebalanceConfirmation='rebalance_confirmation'),
        'portfolio_policy': dict(strategy='strategy'), 'rebalance_confirmation': dict(strategy='strategy'),
        'balancing_router': dict(venue, balanceMath='lp_balance_math', liquidityManager='liquidity'),
        'lp_balance_math': dict(balancer='balancing_router', fixedZZZ='zzz'),
        'liquidity': dict(manager, positionOperator='lp_position_executor', executionStrategy='lp_balance_math'),
        'lp_position_executor': dict(manager, liquidityManager='liquidity'),
        'position_manager': dict(poolManager='pool_manager', permit2='permit2'),
        'state_view': dict(poolManager='pool_manager')}
    for role, targets in links.items():
        for getter, target in targets.items():
            add(role, getter+'()', a[target])
    return calls


def observe_bindings(plan, manifest, capsule, rpc):
    addresses, records, code = graph_inputs(plan, manifest, capsule)
    calls = binding_calls(plan, addresses, code)
    base = plan['policy_plan']
    require(len(calls)+len(addresses)+8 <= 256, 'graph budget')
    reader = anchored_read(base, manifest, rpc, records, addresses, calls)
    return dict(schema=3, scope='unsealed_v12_binding_graph_only', build=base['build'],
                guarded_runtime_projection_verified=base['build'] == D.GUARDED_BUILD_PROFILE,
                anchor=reader.start, final_head=reader.head, runtime_count=len(addresses), getter_count=len(calls),
                plan_sha256=D.sha(drop.canonical(plan)), policy_plan_sha256=D.sha(drop.canonical(base)),
                manifest_review_hash=manifest['review_hash'], expectation_sha256=D.sha(drop.canonical(calls)),
                instance_count=len(INSTANCES), module_count=len(D.MODULES), binding_graph_matched=True,
                prelaunch_snapshot_matched=False, complete_authority_history_verified=False,
                full_inventory_verified=False, production_approved=False, opensea_accepted=False,
                ready_for_submission=False, sealing_authorized=False)


def anchored_read(plan, manifest, rpc, records, addresses, calls):
    reader = chain.Observer(rpc, plan)
    start = int(manifest['mint_config']['teamStart'])
    with request_scope(Budget(seconds=60, calls=256, posts=512)):
        reader.anchor()
        reader.initial_head = reader.head
        require(reader.start['timestamp'] <= reader.head['timestamp'] < start, 'pre-sale chronology')
        for role, target in addresses.items():
            pin = D.SEADROP_HASH if role == 'seadrop' else records[role]['runtime_keccak256']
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
    return reader


def preseal_template():
    from zzz_ops import v12_preseal
    return v12_preseal.template(bindings_template())


def history_filters(graph, manifest, capsule):
    """Derive the witness selection offline. The observer never accepts supplied filters."""
    from zzz_ops import v12_preseal, v12_authority
    a, _, _ = graph_inputs(graph, manifest, capsule)
    build = D.Artifacts(build_profile=graph['policy_plan']['build'], source_capsule=capsule)
    return dict(scope='filter_templates_only', bindings_plan_sha256=D.sha(drop.canonical(graph)),
                anchor=graph['policy_plan']['observed_block'], page_blocks=v12_authority.PAGE_BLOCKS,
                authority_history=[dict(address=a['access'])],
                module_history=v12_preseal.module_queries(build, a, INSTANCES),
                history_verified=False, production_approved=False, sealing_authorized=False)


def observe_preseal(plan, manifest, capsule, rpc):
    """Re-observe the whole review. No operator-provided success flags or cached passes."""
    from zzz_ops import v12_preseal
    drop._keys(plan, preseal_template())
    require(type(plan['schema']) is int and plan['schema'] == 4, 'pre-seal schema')
    graph = plan['bindings_plan']
    addresses, records, code = graph_inputs(graph, manifest, capsule)
    base = graph['policy_plan']
    checks = v12_preseal.control_reads(plan)
    sale = expected(base, manifest, addresses)
    sale.extend((role, sig, calldata(sig), '0x'+chain._word(value)) for role, sig, value in checks)
    links = binding_calls(graph, addresses, code)
    require(len(set(INSTANCES)) == 39 and all(r in addresses for r in INSTANCES), 'incomplete graph')
    require(max(len(sale), len(links)) + len(addresses) + 8 <= 256, 'pre-seal pass budget')
    # Each pass uses the original bounded reader. Both verify all live code
    # pins and the same confirmed block before the two independent log scans.
    readers = []
    for calls in (sale, links):
        current = anchored_read(base, manifest, rpc, records, addresses, calls)
        readers.append(current)
    build = D.Artifacts(build_profile=base['build'], source_capsule=capsule)
    history = v12_preseal.observe(plan, manifest, rpc, build, INSTANCES, addresses, readers)
    return dict(schema=4, scope='unsealed_v12_original_closed_graph_and_permission_history',
                guarded_runtime_projection_verified=base['build'] == D.GUARDED_BUILD_PROFILE,
                build=base['build'], anchor=readers[0].start, **history,
                manifest_review_hash=manifest['review_hash'], plan_sha256=D.sha(drop.canonical(plan)),
                bindings_plan_sha256=D.sha(drop.canonical(graph)), policy_plan_sha256=D.sha(drop.canonical(base)),
                expectation_sha256=D.sha(drop.canonical([sale, links])),
                runtime_count=len(addresses), instance_count=len(INSTANCES), module_count=len(D.MODULES),
                sale_and_control_getters=len(sale), binding_getters=len(links), passes=4,
                prelaunch_snapshot_matched=True, binding_graph_matched=True,
                access_permission_history_matched=True, protocol_policy_history_matched=True,
                module_event_history_matched=True, seadrop_permission_history_matched=True,
                full_inventory_verified=False, external_dependency_powers_verified=False,
                market_configuration_verified=False, opensea_accepted=False, production_approved=False,
                ready_for_submission=False, sealing_authorized=False)


def observe(plan, manifest, capsule, rpc, *, with_policy=False):
    addresses = validate(plan, manifest, capsule, with_policy=with_policy)
    calls = expected(plan, manifest, addresses)
    reader = anchored_read(plan, manifest, rpc, plan['contracts'], addresses, calls)
    result = dict(schema=plan['schema'], scope='unsealed_v12_configured_sale_only', build=plan['build'],
                guarded_runtime_projection_verified=False,
                anchor=reader.start, final_head=reader.head, runtime_count=len(addresses), getter_count=len(calls),
                plan_sha256=D.sha(drop.canonical(plan)), manifest_review_hash=manifest['review_hash'],
                expectation_sha256=D.sha(drop.canonical(calls)), mint_end_set=bool(plan['mint_end_revision']),
                mint_paused=plan['mint_paused'], protocol_paused=plan['protocol_paused'],
                interim_without_deadline=not bool(plan['mint_end_revision']),
                prelaunch_snapshot_matched=True, production_approved=False,
                opensea_accepted=False, full_inventory_verified=False, ready_for_submission=False,
                sealing_authorized=False)
    if with_policy:
        result.update(scope='unsealed_v12_configured_sale_policy_and_lp_bindings_only',
                      protocol_policy_version=2, policy_snapshot_matched=True,
                      configuration_revision=plan['policy2']['configuration_revision'],
                      configuration_hash=plan['policy2']['configuration_hash'],
                      configuration_history_verified=False, lp_reward_bindings_matched=True,
                      lp_conversion_routes_verified=False, keeper_service_approved=False)
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError('invalid arguments')


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--template', action='store_true')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--history-filters', action='store_true',
                      help='Offline schema 3 log filters for independent schema 4 review. No RPC.')
    mode.add_argument('--preseal', action='store_true',
                      help='Require schema 4 for closed V12 graph, policy and permission history.')
    mode.add_argument('--bindings-only', action='store_true', help='Require schema 3 for a separate, unsigned binding graph review.')
    mode.add_argument('--with-policy', action='store_true',
                        help='Require schema 2 with reviewed policy and LP reward bindings.')
    for key in ('input', 'manifest', 'source-capsule'):
        parser.add_argument('--' + key, type=Path)
    parser.add_argument('--rpc-env')
    try:
        args = parser.parse_args(argv)
        if args.source_capsule is not None:
            require(D.capsule_profile(args.source_capsule)==D.GUARDED_BUILD_PROFILE,'release')
        inputs = (args.input, args.manifest, args.source_capsule, args.rpc_env)
        if args.history_filters:
            require(not args.template and all(inputs[:3]) and args.rpc_env is None, 'offline filters only')
            with args.input.open('rb') as f:
                graph = drop.decode(f.read(drop.MAX_INPUT+1))
            with args.manifest.open('rb') as f:
                manifest = drop.decode(f.read(drop.MAX_OUTPUT+1), drop.MAX_OUTPUT)
            output = history_filters(graph, manifest, args.source_capsule)
        elif args.template:
            require(not any(inputs), 'unexpected template options')
            output = (preseal_template() if args.preseal else
                      bindings_template() if args.bindings_only else template(with_policy=args.with_policy))
            graph = output['bindings_plan'] if args.preseal else output
            graph.get('policy_plan', graph)['build'] = D.GUARDED_BUILD_PROFILE
        else:
            require(all(inputs) and re.fullmatch(r'[A-Z][A-Z0-9_]{0,63}', args.rpc_env)
                    and not re.search(r'PRIVATE|SECRET|PASSWORD|MNEMONIC|SIGNER|KEY', args.rpc_env), 'missing inputs')
            with args.input.open('rb') as f:
                plan = drop.decode(f.read(drop.MAX_INPUT+1))
            with args.manifest.open('rb') as f:
                manifest = drop.decode(f.read(drop.MAX_OUTPUT+1), drop.MAX_OUTPUT)
            rpc = Rpc([os.environ[args.rpc_env]], 4663, retries=2)
            if args.preseal:
                output = observe_preseal(plan, manifest, args.source_capsule, rpc)
            elif args.bindings_only:
                output = observe_bindings(plan, manifest, args.source_capsule, rpc)
            else:
                output = observe(plan, manifest, args.source_capsule, rpc, with_policy=args.with_policy)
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
