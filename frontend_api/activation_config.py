"""Explicit operator-reviewed activation configuration; no symbol-based admission."""
from __future__ import annotations

import hashlib
import json
import re

from frontend_api.service import Contract, ProjectionError, ZERO, _address_word, _bool, _hash, _keys
from frontend_api.transaction_gas import DEFAULT_GAS_LIMIT, configured_limit
from zzz_ops.abi import address, calldata, keccak256
from zzz_ops.state import integer

ZERO_HASH = '0x' + '0' * 64
NATIVE_ASSET_CODE_HASH = '0x' + keccak256(b'ZZZ_NATIVE_ETH_V1').hex()
MODULES = {'pools': 'ZZZPoolRegistry', 'oracle': 'ZZZOracle', 'liquidity': 'ZZZLiquidityManager',
           'strategy': 'ZZZStrategy', 'fees': 'ZZZFeeController', 'membership': 'ZZZMembership',
           'migration': 'ZZZMigration'}
HELPERS = {'entry', 'activation_assets', 'budget'}


def bounded(items, maximum, label, minimum=0):
    if not isinstance(items, list) or not minimum <= len(items) <= maximum:
        raise ValueError('Invalid bounded ' + label)
    return items


def hex_bytes(value, maximum):
    if not isinstance(value, str) or not re.fullmatch(r'0x(?:[0-9a-fA-F]{2})*', value) or len(value) > 2 + 2 * maximum:
        raise ValueError('Invalid bounded hexadecimal value')
    return value.lower()


class ActivationConfig:
    def __init__(self, config, projection):
        fields = {'schema', 'contracts', 'tokens', 'dependencies', 'sources', 'sequencer',
                  'call_pins', 'storage_pins', 'fee_policy'}
        if getattr(projection, 'mint_integration_version', 1) == 3:
            fields.add('projection_sha256')
            if config.get('projection_sha256') != projection.identity:
                raise ValueError('V12 activation requires the exact reviewed projection')
        self.pricing_version = config.get('pricing_version', 1)
        if type(self.pricing_version) is not int or self.pricing_version not in (1, 2):
            raise ValueError('Unsupported explicit activation pricing profile')
        if 'pricing_version' in config: fields.add('pricing_version')
        self.routing_version = config.get('routing_version', 1)
        if type(self.routing_version) is not int or self.routing_version not in (1, 2, 3):
            raise ValueError('Unsupported explicit activation routing profile')
        if 'routing_version' in config: fields.add('routing_version')
        from zzz_ops.execution_price import version as execution_price_version
        self.execution_price_version = execution_price_version(config.get('execution_price_version', 0))
        if 'execution_price_version' in config: fields.add('execution_price_version')
        self.review_policy_version = config.get('review_policy_version', 0)
        if type(self.review_policy_version) is not int or self.review_policy_version not in (0,1,2):
            raise ValueError('Unsupported explicit activation review-policy profile')
        if 'review_policy_version' in config: fields.add('review_policy_version')
        if self.pricing_version == 2 and self.review_policy_version != (2 if projection.accounting_version in (6,7) else 1):
            raise ValueError('Dual-price activation preparation requires explicit review_policy_version 1; update the reviewed Entry/Pricing bindings')
        if self.review_policy_version in (1,2) and self.pricing_version != 2:
            raise ValueError('Reviewed Entry requires explicit dual pricing version 2')
        self.range_policy_version = config.get('range_policy_version', 0)
        if type(self.range_policy_version) is not int or self.range_policy_version not in (0,1):
            raise ValueError('Unsupported explicit activation range-policy profile')
        if 'range_policy_version' in config: fields.add('range_policy_version')
        if self.range_policy_version == 1: fields.add('range_policies')
        self.maintenance_policy_version = config.get('maintenance_policy_version', 0)
        if type(self.maintenance_policy_version) is not int or self.maintenance_policy_version not in (0,1,2,3):
            raise ValueError('Unsupported explicit activation maintenance-policy profile')
        if 'maintenance_policy_version' in config: fields.add('maintenance_policy_version')
        if projection.accounting_version == 4 and self.maintenance_policy_version not in (1,2):
            raise ValueError('Accounting4 activation requires explicit maintenance_policy_version 1 or 2')
        if projection.accounting_version in (5,6,7) and self.maintenance_policy_version != 3:
            raise ValueError('Accounting5 requires explicit maintenance_policy_version3')
        if projection.accounting_version not in (4,5,6,7) and self.maintenance_policy_version != 0:
            raise ValueError('Maintenance-policy activation profiles require explicit accounting4')
        if self.maintenance_policy_version in (2,3) and self.range_policy_version != 1:
            raise ValueError('Outside-only maintenance requires the explicit reviewed range-policy profile')
        self.lp_routing_version = config.get('lp_routing_version', 0)
        if type(self.lp_routing_version) is not int or self.lp_routing_version not in (0, 1, 2, 3):
            raise ValueError('Unsupported explicit LP-routing profile')
        if 'lp_routing_version' in config: fields.add('lp_routing_version')
        if self.lp_routing_version == 1 and (projection.accounting_version != 4 or self.maintenance_policy_version != 2):
            raise ValueError('LP routing requires explicit accounting4 and outside-only maintenance2')
        if self.lp_routing_version in (2,3) and (projection.accounting_version not in (5,6,7) or self.maintenance_policy_version != 3):
            raise ValueError('LP routing2 requires explicit accounting5 and threshold maintenance3')
        if (self.lp_routing_version == 3) != bool(self.execution_price_version):
            raise ValueError('LP routing3 requires the explicit execution-price1 profile')
        self.portfolio_version = config.get('portfolio_version',0)
        if 'portfolio_version' in config: fields.add('portfolio_version')
        if (type(self.portfolio_version) is not int or self.portfolio_version not in (0,1,2) or
                self.portfolio_version != (2 if projection.accounting_version in (6,7) else 1 if projection.accounting_version==5 else 0) or
                self.portfolio_version in (1,2) and self.lp_routing_version not in (2,3)):
            raise ValueError('Portfolio1 requires the explicit fresh accounting5/routing2 profile')
        self.execution_quality_version = config.get('execution_quality_version', 0)
        if type(self.execution_quality_version) is not int or self.execution_quality_version not in (0,1):
            raise ValueError('Unsupported explicit execution-quality profile')
        if 'execution_quality_version' in config: fields.add('execution_quality_version')
        if self.execution_quality_version == 1 and self.lp_routing_version not in (1,2,3):
            raise ValueError('Execution quality requires explicit LP-routing profile1')
        self.rebalance_confirmation_version = config.get('rebalance_confirmation_version',0)
        if type(self.rebalance_confirmation_version) is not int or self.rebalance_confirmation_version not in (0,1,2,3):
            raise ValueError('Unsupported explicit rebalance-confirmation profile')
        if 'rebalance_confirmation_version' in config: fields.add('rebalance_confirmation_version')
        if self.rebalance_confirmation_version in (1,2) and (projection.accounting_version!=4 or
                self.maintenance_policy_version!=2 or self.execution_quality_version!=1):
            raise ValueError('Confirmation requires accounting4, maintenance2 and execution quality1')
        if projection.accounting_version in (5,6,7) and (self.rebalance_confirmation_version != 3 or
                self.execution_quality_version != 1 or self.lp_routing_version not in (2,3)):
            raise ValueError('Accounting5 requires confirmation3, execution quality1 and LP routing2')
        if self.rebalance_confirmation_version == 3 and projection.accounting_version not in (5,6,7):
            raise ValueError('Confirmation3 cannot relabel an historical deployment')
        self.entry_rpc_batch = 'entry_rpc_batch' in config
        if self.entry_rpc_batch:
            from frontend_api.entry_rpc_batch import validate
            validate(projection, self, config)
            fields.add('entry_rpc_batch')
        self.entry_http_reuse = 'entry_http_reuse' in config
        if self.entry_http_reuse:
            flag = config['entry_http_reuse']
            if (type(flag) is not int or flag != 1 or not self.entry_rpc_batch or
                    projection.canonical_schema != 12 or projection.lineage is not None or
                    projection.wallet_transport_batch):
                raise ValueError('Entry connection reuse requires grouped original V12 preparation')
            fields.add('entry_http_reuse')
        self.entry_binding_batch = 'entry_binding_batch' in config
        if self.entry_binding_batch:
            flag = config['entry_binding_batch']
            if type(flag) is not int or flag != 1 or not self.entry_http_reuse:
                raise ValueError('Entry binding reads require the original V12 grouped connection')
            fields.add('entry_binding_batch')
        _keys(config, fields, 'activation configuration')
        if type(config['schema']) is not int or config['schema'] not in (1,2):
            raise ValueError('Unsupported activation configuration schema')
        self.schema = config['schema']
        if self.pricing_version == 2 and (self.routing_version not in (2,3) or projection.accounting_version not in (2,3,4,5,6,7)):
            raise ValueError('Dual pricing requires explicit native accounting and typed routing profiles')
        if self.routing_version in (2,3) and projection.accounting_version not in (2,3,4,5,6,7):
            raise ValueError('Typed routing requires native accounting version 2')
        if projection.accounting_version in (3,4,5,6,7) and (self.routing_version not in (2,3) or
                self.pricing_version != 2 or self.review_policy_version != (2 if projection.accounting_version in (6,7) else 1)):
            raise ValueError('Local Position V3 requires typed routing, dual pricing and caller-bound review')
        if self.routing_version == 3 and (projection.accounting_version not in (6,7) or
                self.pricing_version != 2 or self.review_policy_version != 2 or
                getattr(projection,'fee_intake_version',0) != 1):
            raise ValueError('Direct Entry3 requires explicit policy accounting6/7, pricing2, review2 and fee1')
        if self.execution_price_version and (projection.accounting_version != 7 or self.routing_version != 3 or
                self.pricing_version != 2 or self.review_policy_version != 2 or self.lp_routing_version != 3):
            raise ValueError('Execution-price1 requires explicit accounting7, direct Entry3 and current dual-price LP routing')
        if self.execution_price_version != getattr(projection, 'execution_price_version', 0):
            raise ValueError('Activation and read execution-price profiles differ')
        _keys(config['contracts'], set(MODULES) | HELPERS |
              ({'v4_executor'} if self.routing_version == 2 else set()) |
              ({'balancing_router'} if self.lp_routing_version in (1,2,3) else set()) |
              ({'portfolio_policy','lp_balance_math','lp_position_executor'} if self.portfolio_version in (1,2) else set()) |
              ({'protocol_policy'} if projection.accounting_version in (6,7) else set()) |
              ({'rebalance_confirmation'} if self.rebalance_confirmation_version in (1,2,3) else set()) |
              ({'contribution_pricing'} if self.pricing_version == 2 else set()), 'activation contracts')
        self.contracts = {}
        for role, item in config['contracts'].items():
            _keys(item, {'address', 'code_hash'}, 'activation contract')
            self.contracts[role] = Contract(address(item['address']), _hash(item['code_hash']))
        if projection.accounting_version in (4,5,6,7) and self.contracts['migration'] != projection.contracts['principal_exit']:
            raise ValueError('Activation and read profiles must pin the same holder-exit module')
        if projection.accounting_version in (5,6,7):
            for role in set(self.contracts) & set(projection.contracts):
                if self.contracts[role] != projection.contracts[role]:
                    raise ValueError('Accounting5 read and preparation helper pins differ')
        addresses = [c.address for c in self.contracts.values()] + [c.address for role,c in projection.contracts.items()
            if role != 'principal_exit' and not (projection.accounting_version in (5,6,7) and
                role in set(self.contracts) | {'pool_manager','state_view','position_manager','permit2'})]
        if len(addresses) != len(set(addresses)):
            raise ValueError('Activation protocol bindings must have distinct addresses')
        self.accounting_version = projection.accounting_version
        self.tokens = {}
        for token in bounded(config['tokens'], 2 if self.accounting_version==7 else 33 if self.accounting_version in (2,3,4,5,6) else 32, 'token inventory', 2):
            _keys(token, {'address', 'code_hash', 'decimals'} | ({'price_policy'} if self.pricing_version == 2 else
                {'feed', 'feed_code_hash', 'feed_decimals', 'max_age'}), 'activation token')
            token = dict(token)
            native = self.accounting_version in (2,3,4,5,6,7) and token['address'] == ZERO
            token['address'] = ZERO if native else address(token['address'])
            if self.pricing_version == 1: token['feed'] = address(token['feed'])
            if native:
                if token['code_hash'] is not None or token['decimals'] != 18:
                    raise ValueError('Native ETH requires 18 decimals and no token runtime pin')
            else:
                token['code_hash'] = _hash(token['code_hash'])
            if self.pricing_version == 1: token['feed_code_hash'] = _hash(token['feed_code_hash'])
            for key in (('decimals', 'feed_decimals') if self.pricing_version == 1 else ('decimals',)):
                if integer(token[key], key) > 18: raise ValueError('Unsupported token/feed decimals')
            if self.pricing_version == 1 and not 1 <= integer(token['max_age'], 'feed max age') <= 86400:
                raise ValueError('Unsupported feed age')
            if self.pricing_version == 2:
                from zzz_ops.price_policy import record
                token['price_policy'] = record(token['price_policy'], token['address'], token['decimals'], self.contracts['oracle'].address)
                if any(token['price_policy']['policy'][role]['source'] in addresses for role in ('primary','secondary')):
                    raise ValueError('Price source collides with protocol contract')
            if token['address'] in self.tokens or token['address'] in addresses or self.pricing_version == 1 and token['feed'] in addresses:
                raise ValueError('Repeated token or protocol/dependency collision')
            self.tokens[token['address']] = token
        if len(set(self.tokens) - {ZERO}) > 32:
            raise ValueError('At most 32 ERC20 input currencies are supported')
        self.dependencies = {}
        for item in bounded(config['dependencies'], 64, 'dependency inventory', 1):
            _keys(item, {'address', 'code_hash'}, 'dependency')
            target = address(item['address'])
            if target in self.dependencies or target in addresses or target in self.tokens:
                raise ValueError('Repeated or colliding dependency')
            self.dependencies[target] = _hash(item['code_hash'])
        if projection.accounting_version in (5,6,7):
            for role in ('pool_manager','state_view','position_manager','permit2'):
                pin=projection.contracts[role]
                if self.dependencies.get(pin.address)!=pin.code_hash:
                    raise ValueError('Accounting5 read and preparation venue dependency pins differ')
        self.sources = {}
        self.route_kinds = {}
        for item in bounded(config['sources'], 64, 'source routes', 1):
            direct = self.routing_version == 3
            _keys(item, {'pool_id','source_asset','asset_policy_id'} if direct else
                  {'pool_id', 'source_asset', 'route_id', 'asset_policy_id'} |
                  ({'route_kind'} if self.routing_version == 2 else set()), 'source route')
            pool = _hash(item['pool_id'])
            source = ZERO if item['source_asset'] == ZERO else address(item['source_asset'])
            route = ZERO_HASH if direct or item['route_id'] == ZERO_HASH else _hash(item['route_id'])
            kind = 0 if direct else item['route_kind'] if self.routing_version == 2 else (0 if route == ZERO_HASH else 1)
            if type(kind) is not int or kind not in (0, 1, 2) or ((kind == 0) != (route == ZERO_HASH)):
                raise ValueError('Invalid explicit route kind')
            if ((pool, source) in self.sources or source != ZERO and source not in self.tokens or
                    source == ZERO and route != ZERO_HASH and kind != 2):
                raise ValueError('Ambiguous or unsupported source route')
            self.sources[(pool, source)] = (route, _hash(item['asset_policy_id']))
            self.route_kinds[(pool, source)] = kind
        self.fee_intake_version = getattr(projection, 'fee_intake_version', 0)
        self.zzz_input = None
        if self.fee_intake_version == 1:
            currencies = {source for _pool, source in self.sources}
            if ZERO not in currencies or len(currencies) != 2:
                raise ValueError('Current activation sources must contain only native ETH and one reviewed ZZZ identity')
            self.zzz_input = next(source for source in currencies if source != ZERO)
        self.range_policies = {}
        if self.range_policy_version == 1:
            from zzz_ops.range_policy import intended
            for item in bounded(config['range_policies'],16,'range policies',1):
                _keys(item, {'pool_id','orientation','keeper'}, 'range policy')
                pool = _hash(item['pool_id'])
                if pool in self.range_policies: raise ValueError('Repeated range-policy pool')
                self.range_policies[pool] = intended({key:item[key] for key in ('orientation','keeper')})
            if set(self.range_policies) != {pool for pool,_source in self.sources}:
                raise ValueError('Every reviewed activation pool needs its explicit range policy')
        _keys(config['sequencer'], {'address', 'policy_id'}, 'sequencer')
        self.sequencer = dict(config['sequencer'])
        if self.sequencer['address'] == ZERO:
            if self.sequencer['policy_id'] != ZERO_HASH: raise ValueError('Invalid absent sequencer policy')
        else:
            self.sequencer['address'] = address(self.sequencer['address'])
            self.sequencer['policy_id'] = _hash(self.sequencer['policy_id'])
            if self.sequencer['address'] not in self.dependencies: raise ValueError('Sequencer code pin is required')
        price_sources = ({t['feed'] for t in self.tokens.values()} if self.pricing_version == 1 else
            {t['price_policy']['policy'][role]['source'] for t in self.tokens.values() for role in ('primary','secondary')})
        allowed = set(addresses) | set(self.tokens) | set(self.dependencies) | price_sources
        self.call_pins = []
        for item in bounded(config['call_pins'], 128, 'call pins'):
            _keys(item, {'target', 'data', 'expected'}, 'call pin')
            pin = (address(item['target']), hex_bytes(item['data'], 1024), hex_bytes(item['expected'], 4096))
            if pin[0] not in allowed or len(pin[1]) < 10: raise ValueError('Unpinned call target or selector')
            self.call_pins.append(pin)
        self.storage_pins = []
        for item in bounded(config['storage_pins'], 64, 'storage pins'):
            _keys(item, {'target', 'slot', 'expected'}, 'storage pin')
            pin = (address(item['target']), _hash(item['slot']), hex_bytes(item['expected'], 32))
            if pin[0] not in allowed or len(pin[2]) != 66: raise ValueError('Invalid pinned storage word')
            self.storage_pins.append(pin)
        fee = config['fee_policy']
        fee_fields = {'estimate_includes_all_fees', 'review_hash', 'max_gas_price_wei'}
        if self.schema == 2:
            fee_fields |= {'max_gas_limit', 'max_network_fee_wei'}
        _keys(fee, fee_fields, 'fee policy')
        self.max_gas_limit = configured_limit(fee['max_gas_limit']) if self.schema == 2 else DEFAULT_GAS_LIMIT
        self.max_network_fee = None
        if fee['estimate_includes_all_fees'] is not True:
            raise ValueError('Network fee semantics must be explicitly reviewed; no fee omission fallback')
        self.fee_review = _hash(fee['review_hash'])
        if not isinstance(fee['max_gas_price_wei'], str) or not re.fullmatch(r'[1-9][0-9]{0,19}', fee['max_gas_price_wei']):
            raise ValueError('A bounded reviewed gas price ceiling is required')
        self.max_gas_price = int(fee['max_gas_price_wei'])
        if self.schema == 2:
            if not isinstance(fee['max_network_fee_wei'], str) or not re.fullmatch(r'[1-9][0-9]{0,19}', fee['max_network_fee_wei']):
                raise ValueError('A bounded reviewed network fee ceiling is required')
            self.max_network_fee = int(fee['max_network_fee_wei'])
        self.identity = hashlib.sha256(json.dumps(config,sort_keys=True,separators=(',', ':')).encode()).hexdigest()

    def verify(self, p, block, used_tokens, *, include_bounds=False, timestamp=None, execution_observation=None):
        """All reads use the parent's one confirmed canonical hash."""
        pins = {role: c.address for role, c in {**p.contracts, **self.contracts}.items()}
        original = p
        if self.entry_rpc_batch:
            from frontend_api.entry_rpc_batch import configuration
            p = configuration(p, self, block, pins, MODULES)
        def read(role, signature, *args, count=1):
            return p._call(pins[role], signature, *args, block=block, words=count)
        for role, contract in self.contracts.items():
            p._code(contract.address, contract.code_hash, block)
            if role not in ('v4_executor','lp_balance_math') and _address_word(read(role, 'access()')[0]) != pins['access']:
                raise ProjectionError('Activation controller binding changed')
            if role in MODULES and _address_word(read('access', 'module(bytes32)', '0x'+keccak256(MODULES[role].encode()).hex())[0]) != contract.address:
                raise ProjectionError('Activation module differs from sealed binding')
        bindings = [('pools', 'activationEntry()', 'entry'), ('pools','activationAssets()','activation_assets'),
                    ('entry','registry()','pools'), ('entry','activationAssets()','activation_assets'),
                    ('activation_assets','registry()','pools'), ('vault','migrationBudget()','budget'),
                    ('budget','vault()','vault')]
        if self.routing_version == 2:
            bindings += [('entry', 'v4Executor()', 'v4_executor'), ('v4_executor', 'parent()', 'entry')]
        if self.routing_version == 3 and int(read('entry','ENTRY_ROUTING_VERSION()')[0],16) != 3:
            raise ProjectionError('Direct Entry ABI differs from explicit routing3; no routed fallback')
        for role, method, expected in bindings:
            if _address_word(read(role,method)[0]) != pins[expected]: raise ProjectionError('Activation helper binding changed')
        if self.maintenance_policy_version in (2,3):
            for role,method,version in (('strategy','MAINTENANCE_POLICY_VERSION()',self.maintenance_policy_version),
                    ('budget','IDLE_COMPOUNDING_VERSION()',4 if self.portfolio_version else 3)):
                if int(read(role,method)[0],16) != version:
                    raise ProjectionError('Outside-only maintenance/compound capability differs from the reviewed profile')
        if self.fee_intake_version == 1:
            if int(read('activation_assets', 'SOURCE_POLICY_VERSION()')[0],16) != 1 or \
                    _address_word(read('activation_assets', 'zzz()')[0]) != self.zzz_input:
                raise ProjectionError('ETH/ZZZ contribution identity differs from the reviewed source policy')
            for token in {source for _pool, source in self.sources}:
                if not _bool(read('activation_assets', 'isContributionAsset(address)',token)[0]):
                    raise ProjectionError('Contribution currency is not admitted by the ETH/ZZZ-only policy')
        for target, digest in self.dependencies.items(): p._code(target, digest, block)
        for method, label in (('positionManager()','position_manager'), ('poolManager()','pool_manager'),
                              ('stateView()','state_view'), ('permit2()','permit2')):
            value = _address_word(read('liquidity',method)[0])
            if value not in self.dependencies: raise ProjectionError('Unreviewed liquidity venue dependency')
            pins[label] = value
        for role, method, expected in (('position_manager','poolManager()','pool_manager'),
                                       ('position_manager','permit2()','permit2'),('state_view','poolManager()','pool_manager')):
            if _address_word(read(role,method)[0]) != pins[expected]: raise ProjectionError('Liquidity venue binding changed')
        if self.lp_routing_version in (1,2,3):
            from zzz_ops.lp_execution import observe
            try:
                execution = observe(
                    lambda target, method, *args: p._call(target,method,*args,block=block),
                    liquidity=pins['liquidity'], router=pins['balancing_router'],
                    pool_manager=pins['pool_manager'], state_view=pins['state_view'],
                    access=pins['access'], pools=pins['pools'],quality_version=self.execution_quality_version,
                    strategy=pins['strategy'],routing_version=self.lp_routing_version,
                    math_helper=pins.get('lp_balance_math'),
                    position_executor=pins.get('lp_position_executor'),portfolio_version=self.portfolio_version or 1,
                    execution_price_version=self.execution_price_version)
                if execution_observation is not None: execution_observation.update(execution)
            except (ValueError, TypeError, KeyError) as exc:
                raise ProjectionError('LP execution capability differs from the reviewed profile') from exc
        if self.rebalance_confirmation_version in (1,2,3):
            from zzz_ops.rebalance_confirmation import observe as observe_confirmation
            try:
                policy = observe_confirmation(
                    lambda target, method, *args, count: p._call(target,method,*args,block=block,words=count),
                    strategy=pins['strategy'],budget=pins['budget'],
                    confirmation=pins['rebalance_confirmation'],access=pins['access'],version=self.rebalance_confirmation_version,
                    portfolio_policy=pins.get('portfolio_policy'),accounting_version=self.accounting_version)
                if execution_observation is not None:
                    execution_observation['rebalance_confirmation_policy']=policy
            except (ValueError,TypeError,KeyError) as exc:
                raise ProjectionError('Rebalance-confirmation capability differs from the reviewed profile') from exc
        if (_address_word(read('oracle','sequencerFeed()')[0],native=True) != self.sequencer['address'] or
                '0x'+read('oracle','activeSequencerPolicy()')[0] != self.sequencer['policy_id']):
            raise ProjectionError('Reviewed sequencer policy changed')
        if self.pricing_version == 2:
            bindings += [('oracle','contributionPricing()','contribution_pricing'),('contribution_pricing','oracle()','oracle')]
            for role,method,expected in bindings[-2:]:
                if _address_word(read(role,method)[0]) != pins[expected]: raise ProjectionError('Contribution pricing helper binding differs')
            if _bool(read('contribution_pricing','active()')[0]): raise ProjectionError('Contribution pricing context is unexpectedly active')
        if self.execution_price_version:
            from zzz_ops.execution_price import observe as observe_execution_price
            try:
                observed = observe_execution_price(
                    lambda target, method, *, count: p._call(target, method, block=block, words=count), pins)
            except (ValueError, TypeError, KeyError) as exc:
                raise ProjectionError('Execution-price capability differs from the reviewed profile') from exc
            if execution_observation is not None: execution_observation['execution_price'] = observed
        if self.review_policy_version in (1,2):
            for role,method in (('entry','REVIEW_POLICY_VERSION()'),('contribution_pricing','ENTRY_REVIEW_VERSION()')):
                if int(read(role,method)[0],16) != self.review_policy_version:
                    raise ProjectionError('Reviewed Entry/Pricing version is unsupported; no legacy fallback is permitted')
        if self.accounting_version in (6,7):
            from zzz_ops.protocol_policy import observe as observe_policy
            try:
                observe_policy(lambda target,method,*args,count:p._call(target,method,*args,block=block,words=count),
                    policy=pins['protocol_policy'],access=pins['access'],domain='entry',
                    expected_version=getattr(p, 'protocol_policy_version', 1))
            except (ValueError,TypeError,KeyError) as exc:
                raise ProjectionError('Reviewed contribution-policy binding differs') from exc
        assets = set(used_tokens)
        if self.entry_rpc_batch:
            p.rpc.finish()
            if not assets.issubset(self.tokens):
                raise ProjectionError('Input/pool currency is not reviewed')
            from frontend_api.entry_rpc_batch import prices as price_view
            p = price_view(original, self, block, pins['oracle'], assets)
        prices = {}; bounds = {}
        for target in assets:
            if target not in self.tokens: raise ProjectionError('Input/pool currency is not reviewed')
            t = self.tokens[target]
            if target != ZERO:
                p._code(target,t['code_hash'],block)
            if self.pricing_version == 1: p._code(t['feed'],t['feed_code_hash'],block)
            if target != ZERO and int(p._call(target,'decimals()',block=block)[0],16) != t['decimals']:
                raise ProjectionError('Token decimals changed')
            if self.pricing_version == 2:
                from zzz_ops.price_policy import observe
                def read_price(contract, method, *args, count=1):
                    return p._call(contract, method, *args, block=block, words=count)
                try:
                    observed = observe(read_price, lambda contract, digest: p._code(contract,digest,block),
                        pins['oracle'],target,t['decimals'],t['price_policy'],p.chain,self.sequencer['policy_id'],timestamp)
                except (ValueError, TypeError, KeyError) as exc:
                    raise ProjectionError('Dual-price policy or confirmed observation differs') from exc
                price = observed['lower']; bounds[target] = observed
            else:
                feed = read('oracle','feeds(address)',target,count=4)
                if (_address_word(feed[0]) != t['feed'] or [int(x,16) for x in feed[1:]] != [t['max_age'],t['feed_decimals'],t['decimals']] or
                        int(p._call(t['feed'],'decimals()',block=block)[0],16) != t['feed_decimals']):
                    raise ProjectionError('Price configuration differs from reviewed feed')
                price = int(read('oracle','price(address)',target)[0],16)
                if not 0 < price <= 10**36: raise ProjectionError('Invalid governed oracle price')
            prices[target] = price
        if self.entry_rpc_batch:
            p.rpc.finish()
            p = original
        for target, data, expected in self.call_pins:
            if p.rpc.call('eth_call',[{'to':target,'data':data},block]) != expected:
                raise ProjectionError('Reviewed dependency getter changed')
        for target, slot, expected in self.storage_pins:
            if p.rpc.call('eth_getStorageAt',[target,slot,block]) != expected:
                raise ProjectionError('Reviewed proxy/storage pin changed')
        return (pins,prices,bounds) if include_bounds else (pins,prices)
