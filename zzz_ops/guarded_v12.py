"""Offline runtime identities for the guarded fixed-artwork V12 candidate only.

The compiler's template bytes are not deployed code. Resolve every reviewed
immutable on the named graph, including both inert royalty payloads.
"""
from zzz_ops import deployment_plan as D

MAP_PIN = '0b88797cfbee0bf255f3172a24696235ddeac97f205456e44685f164f060fafd'
LABELS = dict(activationAssetsFactory='activation_assets_factory', royaltyFactory='royalty_factory',
              registry='pools', activationAssets='activation_assets', balanceMath='lp_balance_math',
              poolManager='pool_manager', stateView='state_view', royalties='royalty_rewards',
              balancingRouter='balancing_router', positionExecutor='lp_position_executor',
              posm='position_manager', balancer='balancing_router', ledger='rewards',
              v4Executor='lp_v4_executor', liquidityManager='liquidity', parent='lp_converter',
              validation='custody_validation', claimRouter='claim_router', metadataRenderer='metadata_renderer',
              royaltyRewards='royalty_rewards', contributionPricing='contribution_pricing',
              activationEntry='activation_entry', canonicalModule='rewards_canonical', controller='access',
              part0='royalty_data_part0', part1='royalty_data_part1', creator='royalty_factory',
              seaDrop='seadrop', seaDropCodeHash='seadrop_codehash', portfolioPolicy='portfolio_policy',
              rebalanceConfirmation='rebalance_confirmation', migrationBudget='migration_budget')
CARRIERS = ('royalty_data_part0', 'royalty_data_part1')


def _check(ok):
    if not ok:
        D.fail('guarded_runtime_projection')


def project(build, addresses):
    _check(build.profile == D.GUARDED_BUILD_PROFILE)
    with (D.ROOT / 'rehearsal/v12-guard-graph/graph.json').open('rb') as stream:
        raw = stream.read(1024 * 1024 + 1)
    _check(D.sha(raw) == MAP_PIN)
    mapping = D.decode(raw, 1024 * 1024)
    _check(mapping['guarded_output_sha256'] == build.file_pins['compiler-output.json'])
    specs = mapping['instances']
    roles = {r[0]:r[1] for r in D.TOP + D.INTERNAL}
    roles.update(dict.fromkeys(CARRIERS, 'ZZZRoyaltyCodeData'))
    _check(len(roles) == 39 and roles.keys() == specs.keys())
    # No extra dictionary keys may supply an immutable value.
    required = roles.keys() | D.NATIVE.keys() | {'seadrop'}
    a = {k:D._address(addresses[k]) for k in required}
    _check(len(set(a.values())) == len(a) and all(a[k] == v for k,v in D.NATIVE.items())
           and a['seadrop'] == D.SEADROP)
    refs = {k:bytes.fromhex(v[2:]).rjust(32, b'\0') for k,v in a.items()}
    ledger = bytes.fromhex(build.contract('ZZZRoyaltyRewards')[1]['evm']['bytecode']['object'])
    _check(24573 < len(ledger) <= 49146)
    refs.update(canonicalChainId=(4663).to_bytes(32, 'big'), wrapper=bytes(32),
                seadrop_codehash=bytes.fromhex(D.SEADROP_HASH[2:]),
                creationCodeLength=len(ledger).to_bytes(32, 'big'), royaltyCodeHash=D.keccak256(ledger))
    carriers = {}
    for i, name in enumerate(CARRIERS):
        carriers[name] = b'\x5f\x5f\xfd' + ledger[i*24573:(i+1)*24573]
        refs[f'part{i}CodeHash'] = D.keccak256(carriers[name])
    total = 0
    result = {}
    for role, name in roles.items():
        spec = specs[role]
        path, obj, _ = build.contract(name)
        _check((path, name) == (spec['source'], spec['contract']))
        template = bytes.fromhex(obj['evm']['deployedBytecode']['object'])
        _check(D.sha(template) == spec['template_sha256'])
        code = bytearray(template)
        occupied = set()
        for label, offsets in spec['offsets'].items():
            value = refs[LABELS.get(label, label)]
            _check(offsets and len(value) == 32 and role not in carriers)
            for start in offsets:
                span = range(start, start+32)
                _check(start >= 0 and not occupied.intersection(span) and template[start:start+32] == bytes(32))
                code[start:start+32] = value
                occupied.update(span)
                total += 1
        runtime = carriers.get(role, bytes(code))
        _check(0 < len(runtime) <= D.LIMITS['runtime_bytes'])
        result[role] = '0x' + D.keccak256(runtime).hex()
    _check(total == 1166)
    return result
