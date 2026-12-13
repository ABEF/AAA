"""Fixed-artwork V12 exact replay against synthetic immutable RPC responses.

Uses real SQLite ingestion/readback, precise checkpoints, raw event suffixes
and separately checked synthetic code bodies. No deployed V12 state is used.
"""
from pathlib import Path
import copy
import json
import unittest

from frontend_api import history_recovery, runtime_catalogue
from frontend_api.earnings_checkpoint import decode, encode
from frontend_api.earnings_checkpoint_build import build
from frontend_api.history import HistoryError, ZERO
from frontend_api.service import Projection, ProjectionError
from tests_python import test_earnings_checkpoint_v2 as base
from tests_python.test_frontend_api import addr, words
from zzz_ops.abi import keccak256
from tests_python.test_wallet_aggregate_v2 import WrappedConstructorRPC
from tests_python.v12_wallet_fixture import artwork, bind_v12, put_artwork, ORDER_HASH


def identifiers(vault):
    return tuple(int.from_bytes(keccak256(bytes.fromhex(words(31337, vault, n)[2:])), 'big')
                 for n in range(1, 4))


def fixture(case, *, wrong_origin=False):
    # Reuse only the SQLite and event constructors. Generate new synthetic
    # receipts before insertion using the actual first two V12 rarities.
    class FreshPrefix(base.Checkpoint2APITests):
        def activate(self, identifier, shares, weight, block):
            ordinal = self.ids.index(identifier) + 1
            super().activate(identifier, shares, artwork(ordinal)[0] + 1, block)

        def emit(self, role, signature, indexed=(), data=(), block=20):
            if not self.rows:
                self.ids = identifiers(self.c['vault'])
                if wrong_origin:
                    self.ids = (*self.ids[:2], identifiers(addr(500))[2])
                self.i, self.j, self.k = self.ids
                self.owners = {self.i: addr(30), self.j: addr(31), self.k: addr(31)}
            if signature == 'RoyaltyOpeningFinalized(uint256,uint256,uint256)':
                data = (data[0], 1, 2)
            if signature == 'RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)' and block == 20:
                # A sole Rare NFT has weight 2 and ticket unit 2. Its cursor
                # is zero before and after the entire seven-raw-unit receipt.
                data = (7, 1, 2, 0, 0)
            return super().emit(role, signature, indexed, data, block)

    f = FreshPrefix('runTest')
    case.addCleanup(f.doCleanups)
    f.setUp()
    bind_v12(f.config, f.c, f.put, f.inner.codes)
    for ordinal, identifier in enumerate(f.ids, 1):
        put_artwork(f.c, f.put, ordinal, identifier)
    return f


def install_catalogue(f):
    f.config['wallet_read_batch'] = 1
    rpc = WrappedConstructorRPC(f.rpc, f.c)
    block = dict(blockHash=f.rpc.hash(21), requireCanonical=True)
    path = Path(f.tmp.name) / 'runtime.json'
    candidate = runtime_catalogue.create(f.config, rpc, block)
    digest = runtime_catalogue.publish(candidate, path)
    reviewed = runtime_catalogue.check(f.config, path, digest)
    f.config['runtime_catalogue'] = dict(schema=1, path=str(path), sha256=digest)
    return reviewed


def batched(f, config=None, **options):
    return Projection(f.config if config is None else config, WrappedConstructorRPC(f.rpc, f.c),
                      clock=lambda: f.now, **options)


class V12CheckpointTests(unittest.TestCase):
    def test_exact_funded_prefix_and_day_with_transfer_growth_conversion_and_payment(self):
        f = fixture(self)
        path = f.install()
        data = json.loads(path.read_bytes())
        self.assertIn('frontend_api/fixed_artwork.py', data['sources'])
        bound = decode(data['identity'])
        self.assertEqual((3, 3, 2, 12, 1, ORDER_HASH), tuple(bound[k] for k in (
            'mint_integration_version', 'mint_artwork_profile', 'protocol_policy_version',
            'canonical_schema', 'execution_price_version', 'artwork_order_hash')))
        prefix = decode(data['state'])
        self.assertEqual(2, prefix['shared']['weights'][f.i])
        self.assertEqual((5, 101), prefix['shared']['shares'][f.i])
        f.suffix()
        p = f.projection()
        full = f.projection(f.full_config())
        for identifier in (None, *map(str, f.ids)):
            seeded, replayed = p.earnings(identifier), full.earnings(identifier)
            self.assertEqual(ORDER_HASH, seeded['provenance']['artwork_order_hash'])
            for key in ('all_time', 'last_24h', 'window', 'event_count', 'owner'):
                self.assertEqual(replayed[key], seeded[key])
        first = p.earnings(str(f.i))
        self.assertEqual(addr(32), first['owner'])
        self.assertEqual(86400, first['window']['through_timestamp_inclusive'] -
                         first['window']['after_timestamp_exclusive'])
        self.assertEqual(first['all_time'], p.wallet_earnings(addr(32), 99)['all_time'])
        self.assertEqual(first['provenance']['canonical_schema'], 12)
        # Exact paid or converted credits remain earnings. Previous holder
        # ownership does not reduce the NFT's lifetime totals.
        for key, first_amount, second_amount in [('all_time', 13, 3), ('last_24h', 6, 3)]:
            for i, amount in ((f.i, first_amount), (f.j, second_amount), (f.k, 0)):
                actual = p.earnings(str(i))[key]
                self.assertEqual([amount, amount], [int(row['royalties_raw']) for row in actual
                                                    if row['asset'] in f.royalties])
            for row in p.earnings()[key]:
                if row['asset'] in f.pair:
                    self.assertEqual((64, 8) if key == 'all_time' else (48, 6),
                                     (int(row['lp_owner_allocated_raw']), int(row['lp_collective_allocated_raw'])))

    def test_wrong_ordinal_even_with_repeated_getters_and_wrong_rarity_are_refused(self):
        f = fixture(self)
        f.put(f.c['nft'], 'traitsReady(uint256)', (f.k,), (0,))
        with self.assertRaisesRegex(ProjectionError, 'V12 ordinal'):
            f.candidate()
        put_artwork(f.c, f.put, 3, f.k)
        raw = f.candidate()
        data = json.loads(raw)
        # Recompute file digest around inconsistent state. A SHA match
        # must not hide an obsolete identity or forged cohort weight.
        for field in ('identity', 'state'):
            altered = copy.deepcopy(data)
            value = decode(altered[field])
            if field == 'identity':
                value.pop('artwork_order_hash')
            else:
                value['shared']['weights'][f.i] = 1
            altered[field] = encode(value)
            f.install(json.dumps(altered).encode(), field+'.json')
            with self.assertRaisesRegex(HistoryError, 'identity changed|fixed mint rarity'):
                f.projection()
        f.install(raw, 'valid.json')
        # Two same-rarity dormants with internally consistent ABI replies,
        # but their ordinals contradict original indexed Transfer order.
        put_artwork(f.c, f.put, 2, f.k)
        put_artwork(f.c, f.put, 3, f.j)
        with self.assertRaisesRegex(HistoryError, 'fixed mint history'):
            f.projection().earnings(str(f.k))

    def test_portable_history_recovery_retains_checked_catalogue_and_aggregate(self):
        f = fixture(self)
        checked = install_catalogue(f)
        self.assertTrue(checked['all_ethereum_keccak_recomputed'])
        path = f.install(build(batched(f).earnings_history, 21))
        f.suffix()
        p = batched(f)
        summary = p.wallet_aggregate(addr(32), 99)
        self.assertTrue(summary['complete'])
        self.assertEqual(ORDER_HASH, summary['provenance']['artwork_order_hash'])
        self.assertEqual(12, summary['earnings']['provenance']['canonical_schema'])
        base_dir = Path(f.tmp.name)
        folder, restored = base_dir/'backup', base_dir/'restored'
        manifest, digest = history_recovery.backup(f.config, folder)
        history_recovery.restore(folder, digest, restored)
        self.assertFalse(manifest['approved'])
        self.assertEqual(path.read_bytes(), (restored/'checkpoint.json').read_bytes())
        portable = json.loads((restored/'profile.json').read_bytes())
        self.assertNotIn(str(base_dir), portable['runtime_catalogue']['path'])
        cfg = history_recovery._materialize(portable, restored)
        cfg['rpc_urls'] = f.config['rpc_urls']
        # The external reviewed runtime package has to be present separately.
        with self.assertRaises((ValueError, ProjectionError, OSError, HistoryError)):
            batched(f, cfg).wallet_aggregate(addr(32), 99)
        cfg['runtime_catalogue']['path'] = f.config['runtime_catalogue']['path']
        self.assertEqual(checked, runtime_catalogue.check(cfg, cfg['runtime_catalogue']['path'],
                                                        cfg['runtime_catalogue']['sha256']))
        relocated = batched(f, cfg)
        self.assertNotEqual(p.identity, relocated.identity)
        self.assertEqual(summary['earnings']['all_time'], relocated.wallet_aggregate(addr(32), 99)['earnings']['all_time'])
        changed = copy.deepcopy(cfg)
        changed['history']['max_events'] += 1
        with self.assertRaisesRegex(ValueError, 'source/configuration'):
            runtime_catalogue.check(changed, cfg['runtime_catalogue']['path'], cfg['runtime_catalogue']['sha256'])
        f.rpc.reorg = 21
        with self.assertRaises(HistoryError):
            relocated.wallet_aggregate(addr(32), 99)

    def test_prepared_parent_admission_keeps_live_child_checks_and_exact_earnings(self):
        # Exercise admission with the summary flag already bound. The fixture
        # tests earnings and aggregate reads, not the summary helper bytecode.
        f = fixture(self)
        f.config['wallet_summary_batch'] = 1
        checked = install_catalogue(f)
        self.assertTrue(checked['all_ethereum_keccak_recomputed'])
        path = f.install(build(batched(f).earnings_history, 21))
        before = path.read_bytes()
        self.assertEqual(1, decode(json.loads(before)['identity'])['wallet_summary_batch'])
        parent = batched(f, _prepare_checkpoint_admission=True)
        prepared = parent.earnings_history.checkpoint.worker_admission()
        # The transfer and activation happen after the immutable admission.
        f.suffix()
        child = batched(f, _checkpoint_admission=prepared)
        raw = batched(f, f.full_config())
        for identifier in (None, *map(str, f.ids)):
            actual, expected = child.earnings(identifier), raw.earnings(identifier)
            for key in ('last_24h', 'all_time', 'owner', 'window', 'event_count'):
                self.assertEqual(expected[key], actual[key])
        wallet = child.wallet_aggregate(addr(32), 99)
        self.assertTrue(wallet['complete'])
        first = raw.earnings(str(f.i))
        for key in ('all_time', 'last_24h'):
            self.assertEqual(first[key], wallet['earnings'][key])
        self.assertEqual(before, path.read_bytes())
        f.rpc.reorg = 21
        with self.assertRaises(HistoryError):
            batched(f, _checkpoint_admission=prepared).earnings(str(f.i))

    def test_explicit_matched_epochs_preserve_window_without_inheriting_wallet_or_catalogue(self):
        # Reuse the two-epoch synthetic receipt and SQL builder. Lifecycle and
        # scalar contract getters are substituted here. No historical V10
        # checkpoint or deployed runtime is imported into this synthetic graph.
        from tests_python.test_earnings_checkpoint_lineage import EpochFixture

        class FixedEpochs(EpochFixture):
            def _populate(self):
                for cfg in self.configs:
                    c = {name: pin['address'] for name, pin in cfg['contracts'].items()}
                    bind_v12(cfg, c, lambda *args: None, self.codes)
                self.ids = identifiers(self.configs[0]['contracts']['vault']['address'])
                super()._populate()

            def verify(self, p, block, allow_locked=False):
                life = super().verify(p, block, allow_locked)
                life['origin'] = dict(chain_id=31337, vault=self.configs[0]['contracts']['vault']['address'])
                return life

            def activate(self, e, i, shares, weight, n):
                super().activate(e, i, shares, artwork(self.ids.index(i)+1)[0]+1, n)

            def emit(self, epoch, role, signature, indexed=(), data=(), number=20, **options):
                if signature == 'RoyaltyOpeningFinalized(uint256,uint256,uint256)':
                    data = (data[0], 1, 2)
                if signature == 'RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)' and number == 20:
                    data = (7, 1, 2, 0, 0)
                return super().emit(epoch, role, signature, indexed, data, number, **options)

            def read_call(self, p, target, signature, *args, **kwargs):
                if target == p.contracts['nft'].address:
                    if signature == 'artworkAtOrdinal(uint256)':
                        return [words(v)[2:] for v in artwork(args[0])]
                    if signature == 'traitsReady(uint256)':
                        return [words(1)[2:]]
                    fields = ('rarityOf(uint256)', 'paletteOf(uint256)', 'patternOf(uint256)', 'colorOf(uint256)')
                    if signature in fields:
                        return [words(artwork(self.ids.index(args[0])+1)[fields.index(signature)])[2:]]
                return super().read_call(p, target, signature, *args, **kwargs)

        f = FixedEpochs(self, 2)
        for key in ('protocol_policy_version', 'mint_artwork_profile', 'canonical_schema', 'execution_price_version'):
            f.config['predecessors'][0][key] = f.configs[0][key]
        for field in ('mint_integration_version', 'mint_artwork_profile', 'canonical_schema',
                      'protocol_policy_version', 'execution_price_version'):
            missing = copy.deepcopy(f.config)
            missing['predecessors'][0].pop(field)
            with self.assertRaises(ValueError):
                f.projection(missing)
        wrong = copy.deepcopy(f.config)
        wrong['predecessors'][0]['mint_integration_version'] = 2
        with self.assertRaisesRegex(ValueError, 'matching V12'):
            f.projection(wrong)
        local = copy.deepcopy(f.config)
        local.update(wallet_read_batch=1, wallet_summary_batch=0,
                     runtime_catalogue=dict(schema=1, path='unused.json', sha256='1'*64))
        previous = f.projection(local).lineage.entries[0].projection
        self.assertIsNone(previous.runtime_catalogue)
        self.assertEqual(0, previous.wallet_read_batch)
        cp = f.install(f.candidate(71))
        self.assertEqual(3, json.loads(cp.read_bytes())['schema'])
        self.assertGreater(f.timestamp(f.edges[0]), f.timestamp(f.safe)-86400)
        for i in [None, *map(str, f.ids)]:
            seeded = f.projection().earnings(i)
            full = f.projection(f.full_config()).earnings(i)
            self.assertEqual(2, len(seeded['provenance']['epochs']))
            for key in ('all_time', 'last_24h', 'window', 'event_count', 'owner'):
                self.assertEqual(full[key], seeded[key])

    def test_bad_namespace_even_for_dormant_mint_and_equal_weight_total_switch(self):
        f = fixture(self, wrong_origin=True)
        for action in (f.candidate, f.projection().earnings):
            with self.assertRaisesRegex(ProjectionError, 'original V12 Vault'):
                action()
        from frontend_api.earnings import check_artwork_weights
        p = f.projection()
        with self.assertRaisesRegex(HistoryError, 'fixed mint rarity'):
            check_artwork_weights(p, f.ids, {f.i: 1, f.j: 2})

    def test_window_rejects_one_block_short_but_accepts_exact_day_and_refuses_prior_sources(self):
        f = fixture(self)
        valid, too_recent = f.candidate(27), f.candidate(28)
        f.install(too_recent, 'short.json')
        with self.assertRaisesRegex(HistoryError, 'rolling day'):
            f.projection().earnings()
        old = json.loads(valid)
        old['sources'].pop('frontend_api/fixed_artwork.py')
        f.install(json.dumps(old).encode(), 'old.json')
        with self.assertRaisesRegex(HistoryError, 'semantic source'):
            f.projection()
        f.install(valid)
        f.suffix()
        result = f.projection().earnings()
        self.assertEqual(decode(json.loads(valid)['anchor'])['timestamp'], result['window']['after_timestamp_exclusive'])
        self.assertEqual(f.projection(f.full_config()).earnings()['last_24h'], result['last_24h'])
