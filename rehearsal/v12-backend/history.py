"""Synthetic V12 log history and independent arithmetic for isolated read rehearsals.

Real Indexer schema, fresh SQLite file, byte-encoded contract events. Emissions
and getter answers are fixtures, not a deployment, a chain or a performance
claim. Price descriptors are intentionally absent. There is no HTTP or signer
entry point here. The caller provides the fixed-artwork RPC identities.
"""
from functools import lru_cache
import json
from pathlib import Path
import sqlite3

from frontend_api.history import ZERO
from indexer.monitor import Indexer
from tests_python.v12_wallet_fixture import artwork
from zzz_ops.abi import keccak256

CHAIN, SIZE, BUCKET, SHARES = 31337, 1000, 7, 1000
CP, TIP = 21, 99


def _address(n):
    return f'0x{n:040x}'


def _words(*args):
    return '0x' + ''.join(f'{int(x, 16) if isinstance(x, str) else x:064x}' for x in args)


@lru_cache(maxsize=128)
def _topic(signature):
    return '0x' + keccak256(signature.encode('ascii')).hex()


class _Responses(dict):
    """Finite exact royalty matrix, without duplicating 130,000 calldata keys."""
    def __init__(self, base, ledger, weights, currencies, units):
        super().__init__(base)
        self.ledger, self.weights, self.currencies, self.units = ledger, weights, currencies, units

    def copy(self):
        return type(self)(self, self.ledger, self.weights, self.currencies, self.units)

    def __missing__(self, key):
        target, data = key
        if target == self.ledger and len(data) == 138 and data[74:] in self.currencies:
            weight = self.weights.get(data[10:74])
            if weight:
                if data[:10] == _topic('claimable(uint256,address)')[:10]:
                    return _words(weight * self.units)
                if data[:10] == _topic('eligibleFor(uint256,address)')[:10]:
                    return _words(1)
        raise KeyError(key)


class History:
    def __init__(self, root, inner, config, c, owners):
        if config['chain_id'] != CHAIN or config['canonical_schema'] != 12 or config['deployment_block'] != 10:
            raise ValueError('Requires the synthetic V12 chain')
        self.inner, self.config, self.c = inner, config, c
        self.epoch, self.tip_time = inner.epoch, None
        self.path = Path(root) / 'history.sqlite'
        self.ids = tuple(int.from_bytes(keccak256(bytes.fromhex(_words(CHAIN, c['vault'], n)[2:])), 'big')
                         for n in range(1, SIZE + 1))
        if set(self.ids) != set(owners) or len(owners) != SIZE or ZERO in owners.values():
            raise ValueError('Require all 1000 original-namespace owners')
        self.weights = {i: artwork(n)[0]+1 for n, i in enumerate(self.ids, 1)}
        self.total_weight, self.owners = sum(self.weights.values()), dict(owners)
        self.pair = [ZERO, _address(20)]
        self.royalties = [ZERO, _address(21), *(_address(n) for n in range(20001, 20064))]
        self.end = self.timestamp(14)
        self._profile()
        self._create_db()
        self.install(CP)

    def hash(self, number):
        return self.inner.anchor if number == 10 else self.inner.hash if number == TIP else _words(100000+number)

    def timestamp(self, number):
        if number == TIP and self.tip_time is not None:
            return self.tip_time
        return self.epoch + number*1200

    def _put(self, role, signature, args, *values):
        target = self.c.get(role, role)
        self.inner.responses[target, _topic(signature)[:10]+_words(*args)[2:]] = _words(*values)

    def _profile(self):
        extra = {}
        for n, role, label in ((40, 'fees', b'ZZZFeeController'), (41, 'membership', b'ZZZMembership')):
            self.c[role] = _address(n)
            code = bytes([0x60, n, 0])
            self.inner.codes[self.c[role]] = '0x'+code.hex()
            extra[role] = dict(address=self.c[role], code_hash='0x'+keccak256(code).hex())
            self._put(role, 'access()', (), self.c['access'])
            self._put('access', 'module(bytes32)', ('0x'+keccak256(label).hex(),), self.c[role])
        self._put('fees', 'FEE_INTAKE_VERSION()', (), 1)
        self.roles = {r: self.c[r] for r in ('nft', 'vault', 'rewards', 'royalties', 'handoff', 'fees', 'membership')}
        if set(a['address'] for a in self.config['assets']) != {ZERO, _address(20), _address(21)}:
            raise ValueError('Unexpected synthetic base asset profile')
        for n, asset in enumerate(self.royalties[2:], 1):
            code = bytes((0x60, 0xaa, n))
            self.inner.codes[asset] = '0x'+code.hex()
            self.config['assets'].append(dict(address=asset, symbol=f'R{n}', decimals=6,
                                              code_hash='0x'+keccak256(code).hex()))
        for asset in self.config['assets']:
            if asset['address'] != ZERO:
                self._put(asset['address'], 'decimals()', (), asset['decimals'])
        for role, assets in (('rewards', self.pair), ('royalties', self.royalties)):
            self._put(role, 'assetCount()', (), len(assets))
            for n, asset in enumerate(assets):
                self._put(role, 'assets(uint256)', (n,), asset)
        self.config['history'] = dict(database=str(self.path), start_block=10, start_parent_hash=self.hash(9),
                                      contracts=sorted(self.roles.values()), max_events=10000)
        self.config['earnings_history'] = dict(schema=1, deployments=[dict(controller=self.c['access'], **extra)],
                                               prices=None)

    def _events(self):
        # Distinct transaction per mint and per activation. The mock block
        # grouping exercises read ordering only and conveys no real gas fit.
        for n, asset in enumerate(self.royalties):
            yield 10, n, 'royalties', 'AssetAdded(address,uint256)', (asset,), (0,)
        yield 10, 65, 'royalties', 'MintEndConfigured(uint64,uint256)', (), (self.end, self.end+3600)
        for n, i in enumerate(self.ids):
            yield 11, n, 'nft', 'Transfer(address,address,uint256)', (ZERO, self.owners[i], i), ()
        for n, i in enumerate(self.ids, 1):
            yield 13, n, 'rewards', 'ShareWeightSynchronized(uint256,uint256,uint256,uint256,uint256,uint256)', (
                i, BUCKET), (n, 0, SHARES, n*SHARES)
            yield 13, n, 'rewards', 'CollectiveWeightSynchronized(uint256,uint256,uint256,uint256,uint256)', (
                i,), (n, 0, 1, n)
            yield 13, n, 'membership', 'MembershipActivated(uint256)', (i,), ()
            yield 13, n, 'royalties', 'Activated(uint256,uint256)', (i,), (self.weights[i],)
            yield 13, n, 'vault', 'SharesAdded(uint256,uint256,uint256,uint256)', (i, BUCKET), (SHARES, 100*10**18)
        for n, asset in enumerate(self.royalties):
            yield 14, n, 'royalties', 'RoyaltiesReceived(address,uint256,bool)', (asset,), (7*self.total_weight, 0)
        yield 20, 0, 'royalties', 'RoyaltyOpeningFinalized(uint256,uint256,uint256)', (), (
            self.end+3600, SIZE, self.total_weight)
        # All quantities are raw integer units. Uniform whole-ticket credits
        # give a closed-form oracle independent of exact-tree/ticket replay.
        for block, lots, tickets in ((20, SIZE, 7), (43, SIZE*3, 9)):
            for asset in self.pair:
                yield block, 1, 'rewards', 'PoolRewardsCredited(uint256,address,uint256,uint256)', (
                    BUCKET, asset), (16*lots, 2*lots)
                yield block, 1, 'fees', 'FeesAllocated(uint256,address,uint256,uint256)', (BUCKET, asset), (20*lots, 0)
            amount = tickets*self.total_weight
            for n, asset in enumerate(self.royalties, 2):
                yield block, n, 'royalties', 'RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)', (
                    asset,), (amount, SIZE, self.total_weight, 0, 0)
                if block == 20:
                    yield block, n, 'royalties', 'InitialRoyaltiesAllocated(address,uint256,uint256,uint256)', (
                        asset,), (amount, SIZE, self.total_weight)
                else:
                    yield block, n, 'royalties', 'RoyaltiesReceived(address,uint256,bool)', (asset,), (amount, 1)

    def _logs(self):
        last, index = None, 0
        for block, tx, role, signature, indexed, values in self._events():
            index = index + 1 if block == last else 0
            last = block
            emitter, digest, transaction = self.roles[role], self.hash(block), _words(1000000+10000*block+tx)
            row = dict(address=emitter, blockNumber=hex(block), blockHash=digest, transactionHash=transaction,
                       transactionIndex=hex(tx), logIndex=hex(index), removed=False,
                       topics=[_topic(signature), *(_words(value) for value in indexed)], data=_words(*values))
            yield CHAIN, block, digest, transaction, index, emitter, None, None, json.dumps(row, separators=(',', ':'))

    def _header(self, n):
        return CHAIN, n, self.hash(n), self.hash(n-1), self.timestamp(n)

    def _create_db(self):
        # Do not let SQLite open a pre-existing DB or adopt old journals.
        directory = self.path.parent
        directory.mkdir(parents=True, exist_ok=True)
        if any(directory.glob(self.path.name+'*')):
            raise FileExistsError('History fixture requires a fresh location')
        self.path.touch(exist_ok=False)
        index = Indexer(dict(self.config['history'], chain_id=CHAIN), self.inner)
        try:
            with index.db:
                index.db.executemany('INSERT INTO blocks VALUES(?,?,?,?,?)', (self._header(n) for n in range(10, TIP)))
                index.db.executemany('INSERT INTO logs VALUES(?,?,?,?,?,?,?,?,?)', self._logs())
                index.db.execute('UPDATE cursors SET next_block=? WHERE chain=?', (TIP, CHAIN))
        finally:
            index.close()

    def finalize(self, tip_time):
        # Append an eventless confirmed block after slow offline preparation.
        # Never backdate a header or refresh an existing old snapshot.
        if (self.tip_time is not None or type(tip_time) is not int or
                not self.timestamp(TIP-1) < tip_time < self.timestamp(43) + 86400):
            raise ValueError('History tip must be new and keep all day events in the full rolling window')
        db = sqlite3.connect(self.path.resolve(strict=True).as_uri()+'?mode=rw', uri=True)
        try:
            with db:
                db.execute('BEGIN IMMEDIATE')
                if (db.execute('SELECT next_block FROM cursors WHERE chain=?', (CHAIN,)).fetchone() != (TIP,) or
                        db.execute('SELECT * FROM blocks WHERE chain=? AND number=?',
                                   (CHAIN, TIP-1)).fetchone() != self._header(TIP-1)):
                    raise ValueError('Synthetic predecessor or cursor changed before finalization')
                db.execute('INSERT INTO blocks VALUES(?,?,?,?,?)', (*self._header(TIP)[:-1], tip_time))
                db.execute('UPDATE cursors SET next_block=? WHERE chain=?', (TIP+1, CHAIN))
            self.tip_time = tip_time
        finally:
            db.close()

    def install(self, block=TIP):
        if block not in (CP, TIP):
            raise ValueError('Unmodelled synthetic history anchor')
        if block == CP:
            self._static()
        # Distinct immutable versions of variable financial responses. The
        # RPC wrapper retains each hash-specific response set independently.
        self.inner.responses = _Responses(self.inner.responses, self.c['royalties'],
                                          {_words(i)[2:]: w for i, w in self.weights.items()},
                                          frozenset(_words(a)[2:] for a in self.royalties),
                                          7 if block == CP else 16)
        lots = 1 if block == CP else 4
        self._put('rewards', 'allocationTree(uint256)', (0,), SIZE, 2*SIZE*lots, 2*SIZE*lots)
        self._put('rewards', 'allocationTree(uint256)', (BUCKET,), SHARES*SIZE, 16*SIZE*lots, 16*SIZE*lots)
        for asset in self.pair:
            self._put('rewards', 'liabilities(address)', (asset,), 18*SIZE*lots)
            for i in self.ids:
                self._put('rewards', 'claimableComponents(uint256,address)', (i, asset), 16*lots, 2*lots)
                self._put('rewards', 'claimable(uint256,address)', (i, asset), 18*lots)

    def _static(self):
        self._put('nft', 'mintedCount()', (), SIZE)
        self._put('membership', 'totalEligible()', (), SIZE)
        self._put('vault', 'bucketTotalShares(uint256)', (BUCKET,), SHARES*SIZE)
        for sig, value in (('totalWeight()', self.total_weight), ('activationCount()', SIZE),
                           ('mintEnd()', self.end), ('royaltiesOpenAt()', self.end+3600), ('royaltiesOpen()', 1)):
            self._put('royalties', sig, (), value)
        for asset in self.pair:
            self._put('rewards', 'directLiabilities(address)', (asset,), 0)
            self._put('rewards', 'orphaned(address)', (asset,), 0)
            self._put('fees', 'dust(uint256,address)', (BUCKET, asset), 0)
        for asset in self.royalties:
            for sig, value in (('eligibleCount(address)', SIZE), ('effectiveEligibleCount(address)', SIZE),
                               ('eligibleWeight(address)', self.total_weight), ('allocationCursor(address)', 0),
                               ('pending(address)', 0), ('openingPool(address)', 0)):
                self._put('royalties', sig, (asset,), value)
        ticket = 1
        for n, i in enumerate(self.ids, 1):
            self._put('vault', 'sharesOf(uint256)', (i,), SHARES)
            self._put('vault', 'nftBucket(uint256)', (i,), BUCKET)
            self._put('rewards', 'rewardBucket(uint256)', (i,), BUCKET)
            self._put('royalties', 'weightOf(uint256)', (i,), self.weights[i])
            self._put('royalties', 'ticketStart(uint256)', (i,), ticket)
            self._put('royalties', 'activationOrdinal(uint256)', (i,), n)
            ticket += self.weights[i]


def build(root, inner, config, c, owners):
    """Create one isolated owner scenario, leaving the CP21 replies selected."""
    return History(root, inner, config, c, owners)
