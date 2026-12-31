"""Cross-check RC1 liquid LP balances against their separate on-chain books.

This review covers one confirmed block, never pair valuation, individual debt
ownership, transactions in a block, proof of a burn or permission to spend.
"""
from time import time

from zzz_ops import operator_review as docs, production_observer as chain
from zzz_ops.abi import address, decode_words, keccak256
from zzz_ops.work_budget import Budget, request_scope

MODULES = {'nft': 'ZZZNFT', 'membership': 'ZZZMembership', 'vault': 'ZZZVault', 'migration': 'ZZZMigration',
           'fees': 'ZZZFeeController', 'rewards': 'ZZZRewards', 'buyback': 'ZZZBuyback'}
BOOKS = ('vault', 'migration', 'fees', 'rewards', 'buyback')
PHASES = ('operating', 'closing', 'allocating', 'ready')
STATES = {0: 'unused', 1: 'active', 4: 'parked', 5: 'exited'}
ZERO = chain.ZERO


class Mismatch(ValueError):
    """Only locally defined check names may cross the command-line boundary."""


def require(ok, label):
    if not ok:
        raise Mismatch('LP reserve review: '+label)


def template():
    return dict(schema=1, chain_id=None, genesis_hash=None, minimum_confirmations=None,
                observed_block=dict(number=None, hash=None),
                contracts={k: dict(address=None, runtime_hash=None) for k in ('access', *MODULES, 'zzz')})


def pins(cfg):
    def fields(data, model):
        require(type(data) is dict and data.keys() == model.keys(), 'configuration fields')
        for k, v in model.items():
            if isinstance(v, dict):
                fields(data[k], v)
    fields(cfg, template())
    for value, maximum in ((cfg['schema'], 1), (cfg['chain_id'], 2**64-1),
                           (cfg['minimum_confirmations'], 1024), (cfg['observed_block']['number'], 2**64-1)):
        require(type(value) is int and 1 <= value <= maximum, 'configuration number')
    contracts = cfg['contracts']
    targets = {k: address(v['address']) for k, v in contracts.items()}
    require(len(set(targets.values())) == len(targets), 'overlapping targets')
    for h in (cfg['genesis_hash'], cfg['observed_block']['hash'],
              *(v['runtime_hash'] for v in contracts.values())):
        require(int(chain._hash(h), 16) != 0, 'empty hash')
    return targets


class Reader(chain.Observer):
    def uint(self, who, signature, *args):
        return int(self.read(who, signature, *args)[0], 16)

    def toggle(self, who, signature, *args):
        return chain._decode(self.read(who, signature, *args)[0], False)

    def fee(self, who, name, bucket, asset):
        # The shared observer permits single-argument getters. Restrict its
        # two-argument extension to the fee controller's two reserve mappings.
        require(name in ('compoundBalance', 'dust'), 'fee getter')
        selector = keccak256((name+'(uint256,address)').encode()).hex()[:8]
        call = dict(to=who, data='0x'+selector+chain._word(bucket)+chain._word(asset),
                    gas=hex(chain.MAX_GETTER_GAS))
        word, = decode_words(self.request('eth_call', [call, self.block]))
        return int(word, 16)

    def bind(self, contracts):
        a, n, z = (contracts[k] for k in ('access','nft','zzz'))
        for key, who in contracts.items():
            require(self.code(who) == chain._hash(self.chain['contracts'][key]['runtime_hash']), 'code '+key)
        require(self.toggle(a,'isSealed()') and self.uint(a,'canonicalState()') == 0
                and self.uint(a,'bootstrap()') == 0, 'current sealed collection')
        for key, module in MODULES.items():
            who = contracts[key]
            require(self.uint(a, 'module(bytes32)', '0x'+keccak256(module.encode()).hex()) == int(who,16)
                    and self.uint(who, 'access()') == int(a,16), 'binding '+key)
        v, m, f, r, b = (contracts[k] for k in BOOKS)
        require(self.uint(n,'MINT_ARTWORK_PROFILE()') == 3 and self.uint(v,'ACCOUNTING_VERSION()') == 7
                and self.uint(v,'MAX_BUCKETS()') == 4 and self.uint(f,'FEE_INTAKE_VERSION()') == 1
                and self.uint(r,'LP_ALLOCATION_VERSION()') == 1, 'profile')
        require(self.uint(m,'currentZZZ()') == self.uint(b,'zzz()') == int(z,16)
                and self.uint(m,'zzzCodeHash()') == int(self.code(z),16), 'fixed ZZZ')
        require(self.uint(r,'assetCount()') == 2 and self.uint(r,'assets(uint256)',0) == 0
                and self.uint(r,'assets(uint256)',1) == int(z,16)
                and all(self.toggle(r,'isAsset(address)',x) for x in (ZERO,z)), 'LP assets')
        maximum, limit = self.uint(b,'maxTradeUSD()'), self.uint(b,'operatingTradeUSD()')
        require(0 < maximum < 2**128 and limit <= maximum, 'buyback limits')
        phase = self.uint(m,'exitPhase()')
        require(phase < len(PHASES) and self.toggle(a,'lpExitStarted()') == bool(phase), 'exit phase')
        return dict(paused=self.toggle(a,'paused()'), preparing=self.toggle(a,'preparationActive()'),
                    phase=PHASES[phase], maximum_trade_usd18=str(maximum), operating_trade_usd18=str(limit))

    def tree(self, rewards, key, expected):
        weight, eth, zzz = [int(x,16) for x in self.read(rewards,'allocationTree(uint256)',key,count=3)]
        require(weight == expected and (weight or eth == zzz == 0), 'LP reward tree')
        return dict(weight=str(weight), ETH=str(eth), ZZZ=str(zzz))

    def buckets(self, vault, rewards, phase):
        count = self.uint(vault, 'bucketCount()')
        require(count <= 4, 'bucket count')
        results = {}
        for i in range(count):
            key = self.uint(vault,'bucketAt(uint256)',i)
            require(key and key not in results, 'bucket identity')
            pool, main, eth, zzz, _, center, stamp, state = [
                int(word,16) for word in self.read(vault,'group(uint256)',key,count=8)]
            require(center < 2**160 and stamp < 2**64 and state in STATES, 'position')
            require((state == 1) == bool(main) and (state == 0 or pool), 'main')
            require(state not in (0,5) or eth == zzz == 0, 'inactive idle')
            require(phase != 'operating' or state != 5, 'premature exit')
            require(phase not in ('allocating','ready') or state in (0,5), 'unclosed LP')
            shares = self.uint(vault,'bucketTotalShares(uint256)',key)
            results[key] = dict(id=str(key), status=STATES[state], main_id=str(main),
                                individual=self.tree(rewards,key,shares),
                                idle_eth=str(eth), idle_zzz=str(zzz))
        return results

    def asset_report(self, contracts, buckets, phase, collective, asset):
        native = asset == ZERO
        v, m, f, r = (contracts[k] for k in ('vault','migration','fees','rewards'))
        def amount(who, field):
            return self.uint(who, field+'(address)', asset)
        rows = []
        attention = []
        fees, idle = 0, 0
        for key, bucket in buckets.items():
            compound = self.fee(f,'compoundBalance',key,asset)
            dust = self.fee(f,'dust',key,asset)
            require(dust < 20, 'dust')
            require(bucket['status'] not in ('unused','exited') or compound == dust == 0, 'retired reserve')
            fees += compound + dust
            idle += int(bucket['idle_eth' if native else 'idle_zzz'])
            rows.append(dict(id=str(key), compound=str(compound), dust=str(dust)))
        burn = amount(f,'buybackBalance')
        require(amount(f,'accounted') == fees+burn, 'fee classification')
        require(amount(v,'totalIdle') == idle, 'idle classification')
        owed, direct, orphaned = (amount(r,k) for k in ('liabilities','directLiabilities','orphaned'))
        token = 'ETH' if native else 'ZZZ'
        personal = sum(int(bucket['individual'][token]) for bucket in buckets.values())
        require(personal+int(collective[token])+direct == owed and owed+orphaned < 2**256,
                'reward classification')
        if orphaned:
            attention.append('unallocated_lp_rewards')
        remaining = self.uint(m,'remainingETH()' if native else 'remainingZZZ()')
        require(not remaining or phase != 'operating', 'unexpected exit principal')
        # The direct converted credits are included in liabilities. Buyback
        # execution is atomic, so its unspent reserve is held only by Fees.
        required = dict(vault=idle, migration=remaining, fees=fees+burn, rewards=owed+orphaned, buyback=0)
        balances = {}
        for key, minimum in required.items():
            who = contracts[key]
            raw = (chain._quantity(self.rpc.call('eth_getBalance',[who,self.block])) if native
                   else self.uint(asset,'balanceOf(address)',who))
            delta = raw-minimum
            if delta:
                attention.append(key+('_deficit' if delta < 0 else '_excess'))
            balances[key] = dict(balance=str(raw), required=str(minimum), delta=str(delta))
        return dict(asset=asset, buckets=rows, buyback_reserve=str(burn),
                    holder_liabilities=str(owed), included_direct=str(direct),
                    orphaned=str(orphaned), remaining_principal=str(remaining),
                    balances=balances, attention=attention)


def review(rpc, cfg):
    c = pins(cfg)
    with request_scope(Budget(seconds=60, calls=192, posts=768)):
        reader = Reader(rpc, cfg)
        reader.anchor()
        require(reader.start['timestamp'] <= reader.head['timestamp'] <= time()+60, 'chronology')
        status = reader.bind(c)
        eligible = reader.uint(c['membership'],'totalEligible()')
        require(eligible <= reader.uint(c['nft'],'mintedCount()') <= 1000, 'population')
        collective = reader.tree(c['rewards'],0,eligible)
        buckets = reader.buckets(c['vault'], c['rewards'], status['phase'])
        records = {label: reader.asset_report(c,buckets,status['phase'],collective,asset)
                   for label, asset in (('ETH', ZERO), ('ZZZ', c['zzz']))}
        reader.finish()
    return dict(schema=1, config_sha256=docs.digest(docs.canonical(cfg)), chain_id=cfg['chain_id'],
                block=reader.start, status=status, buckets=list(buckets.values()), collective=collective,
                currencies=records,
                attention=any(row['attention'] for row in records.values()),
                scope='Liquid LP books only. No pool valuation, per-NFT verification, burn or payment proof.',
                release_approved=False)
