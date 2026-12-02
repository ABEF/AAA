"""NEW pure codec checks; no economic admission or provider qualification."""
from copy import deepcopy
from types import MappingProxyType
import unittest
from unittest.mock import patch

from frontend_api import checkpoint_admission as codec
from frontend_api.history import HistoryError
from zzz_ops.errors import WorkLimit
from zzz_ops.work_budget import Budget, checkpoint, request_scope

ETH = '0x' + '0' * 40
ZZZ = '0x' + '12' * 20
OTHER = '0x' + '34' * 20


def payload():
    return {'shared': {'mints': [1, 2, 3], 'weights': {1: 1, 2: 2},
                       'cohorts': {ETH: {1, 2}}, 'opening': (100, 2, 3)},
            'accounts': {1: {('royalties', ETH): 10**36, ('lp_individual', ZZZ): 1 << 500},
                         2: {('royalties', ETH): 2 * 10**36}, 3: {}},
            'collection': {('lp_processed', ZZZ): 0},
            'history': {'owners': {1: 'owner-one', 2: 'owner-two', 3: 'owner-three'},
                        'claims': {(1, ETH): (0, 0)}, 'conversions': {}},
            'emitters': {'nft': 'nft'}, 'lp_assets': [ETH, ZZZ], 'royalty_assets': [ETH],
            'exact_lp': {'direct': {(1, ZZZ): [0, 7]}, 'pending': {1: 0},
                         'carry': {1: ((1 << 128) - 1, (1 << 255) - 1)}}}


class CheckpointAdmissionCodecTests(unittest.TestCase):
    def test_roundtrip_preserves_builtin_types_wide_phase_and_zero_rows(self):
        value = {'nested': [None, True, False, -1, 1 << 511, ('map', 'set')],
                 (1, ETH): {1, 2, 3}, 'state': payload()}
        frozen = codec.freeze(value)
        actual = codec.thaw(frozen)
        self.assertEqual(value, actual)
        self.assertIs(type(actual), dict)
        self.assertIs(type(actual['nested']), list)
        self.assertIs(type(actual['nested'][-1]), tuple)
        self.assertIs(type(actual[(1, ETH)]), set)
        self.assertEqual(actual['state']['exact_lp']['pending'], {1: 0})

    def test_input_and_two_materialisations_share_no_mutable_container(self):
        original = payload()
        frozen = codec.freeze(original)
        original['shared']['cohorts'][ETH].clear()
        original['exact_lp']['direct'][1, ZZZ][1] = 999
        first = codec.thaw_payload(frozen)
        second = codec.thaw_payload(frozen)
        self.assertEqual(first, payload())
        first['shared']['mints'].append(4)
        first['shared']['cohorts'][ETH].add(4)
        first['history']['owners'][1] = 'changed'
        first['exact_lp']['direct'][1, ZZZ][1] = 0
        first['accounts'][1]['royalties', ETH] = 0
        self.assertEqual(second, payload())
        self.assertEqual(codec.thaw_payload(frozen), payload())

    def test_account_currency_selection_retains_all_globals_and_full_lp_state(self):
        original = payload()
        selected = codec.thaw_payload(codec.freeze(original), selected_ids=(1, 3), tracked_assets=(ETH,))
        self.assertEqual(selected['accounts'], {1: {('royalties', ETH): 10**36}, 3: {}})
        for field in set(original) - {'accounts'}:
            self.assertEqual(selected[field], original[field])
        self.assertEqual(selected['exact_lp']['direct'], {(1, ZZZ): [0, 7]})
        self.assertEqual(selected['shared']['mints'], [1, 2, 3])

    def test_none_means_all_but_empty_selection_and_empty_assets_mean_none(self):
        value = codec.freeze(payload())
        self.assertEqual(codec.thaw_payload(value), payload())
        self.assertEqual(codec.thaw_payload(value, selected_ids=())['accounts'], {})
        self.assertEqual(codec.thaw_payload(value, tracked_assets=())['accounts'], {1: {}, 2: {}, 3: {}})

    def test_history_only_is_full_independent_history_without_financial_fields(self):
        frozen = codec.freeze(payload())
        first = codec.thaw_payload(frozen, history_only=True)
        self.assertEqual(set(first), {'history', 'lp_assets', 'royalty_assets'})
        first['history']['owners'].clear()
        self.assertEqual(codec.thaw_payload(frozen, history_only=True)['history'], payload()['history'])
        with self.assertRaises(HistoryError):
            codec.thaw_payload(frozen, history_only=True, selected_ids=())

    def test_selection_rejects_missing_prefix_accounts_and_invalid_selector_shapes(self):
        frozen = codec.freeze(payload())
        for selected in ([1], (True,), (0,), (1 << 256,), (1, 1), tuple(range(1, 1002))):
            with self.subTest(selected=str(selected)[:60]), self.assertRaises(HistoryError):
                codec.thaw_payload(frozen, selected_ids=selected)
        for assets in ([ETH], (ETH, ETH), (ETH.upper(),), ('not-an-address',),
                       tuple('0x' + format(i, '040x') for i in range(67))):
            with self.subTest(assets=str(assets)[:60]), self.assertRaises(HistoryError):
                codec.thaw_payload(frozen, tracked_assets=assets)
        broken = payload()
        del broken['accounts'][1]
        with self.assertRaisesRegex(HistoryError, 'Existing selected'):
            codec.thaw_payload(codec.freeze(broken), selected_ids=(1,))

    def test_suffix_only_new_nft_and_new_currency_have_no_invented_prefix_income(self):
        frozen = codec.freeze(payload())
        current = codec.thaw_payload(frozen, selected_ids=(1, 4), tracked_assets=(ETH, OTHER))
        self.assertEqual(current['accounts'], {1: {('royalties', ETH): 10**36}})
        self.assertEqual(current['shared']['mints'], [1, 2, 3])
        self.assertEqual(codec.thaw_payload(frozen, selected_ids=(4,))['accounts'], {})
        self.assertEqual(codec.thaw_payload(frozen, tracked_assets=(OTHER,))['accounts'], {1: {}, 2: {}, 3: {}})
        # A caller must still verify the raw suffix/current NFT and currency
        # admission. This codec cannot establish whether NFT4/OTHER now exist.

    def test_unsupported_classes_scalars_and_malformed_immutable_grammar_refuse(self):
        for value in (1.0, b'bytes', object(), MappingProxyType({}), 1 << 512, -2, 'x' * 1025):
            with self.subTest(kind=type(value).__name__), self.assertRaises(HistoryError):
                codec.freeze(value)
        for value in (('bad', ()), ('map', (('x',),)), ('map', (('x', 1), ('x', 2))),
                      ('set', (1, 1)), ('map', ((('list', ()), 1),))):
            with self.subTest(value=value), self.assertRaises(HistoryError):
                codec.thaw(value)
        changed = payload()
        changed['unexpected'] = 1
        with self.assertRaises(HistoryError):
            codec.thaw_payload(codec.freeze(changed))

    def test_existing_node_depth_bounds_apply_without_a_new_budget(self):
        value = 0
        for _ in range(12):
            value = [value]
        self.assertEqual(codec.thaw(codec.freeze(value)), value)
        with self.assertRaises(HistoryError):
            codec.freeze([value])
        with patch.object(codec, 'MAX_NODES', 10), self.assertRaises(HistoryError):
            codec.freeze(list(range(10)))
        frozen = codec.freeze(list(range(10)))
        with patch.object(codec, 'MAX_NODES', 10), self.assertRaises(HistoryError):
            codec.thaw(frozen)
        budget = Budget()
        with request_scope(budget):
            codec.thaw_payload(codec.freeze(payload()), selected_ids=(1,), tracked_assets=(ETH,))
        self.assertEqual((budget.calls, budget.posts), (1024, 2048))

    def test_freeze_and_thaw_obey_cancellation_and_the_existing_outer_deadline(self):
        frozen = codec.freeze(list(range(1000)))
        for operation, argument in ((codec.freeze, list(range(1000))), (codec.thaw, frozen)):
            now = [0.]
            observations = [0]
            def observed():
                observations[0] += 1
                if observations[0] == 3:
                    now[0] = 25.
                return checkpoint()
            with self.subTest(operation=operation.__name__), self.assertRaisesRegex(WorkLimit, 'deadline'):
                with request_scope(Budget(clock=lambda: now[0])), patch.object(codec, 'checkpoint', observed):
                    operation(argument)
            self.assertGreaterEqual(observations[0], 3)

    def test_codec_is_not_authentication_of_economic_state_or_an_artifact_hash(self):
        forged = deepcopy(payload())
        forged['accounts'][1]['royalties', ETH] += 999
        # Structurally valid fake money can round-trip: ONLY the independent
        # existing parent validator/private integration may authorize its use.
        self.assertEqual(codec.thaw_payload(codec.freeze(forged)), forged)
        self.assertNotEqual(forged, payload())


if __name__ == '__main__':
    unittest.main()
