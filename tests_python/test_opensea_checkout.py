"""V12 source admission and synthetic raw wire evidence, no platform connection."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import io
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

from tests_python.test_opensea_drop import addr
from tests_python.test_opensea_mint_review import allow_data, public_data
from zzz_ops import deployment_plan as deployment
from zzz_ops import opensea_drop as drop
from zzz_ops import preseal_plan as preseal


ROOT = Path(__file__).resolve().parents[1]
checkout = runpy.run_path(str(ROOT / 'scripts/review-opensea-checkout.py'))


def iso8601(seconds):
    return datetime.fromtimestamp(int(seconds), timezone.utc).isoformat()


class OpenSeaCheckoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(work.cleanup)
        cls.capsule = Path(work.name) / 'v12'
        assembler = runpy.run_path(str(ROOT / 'scripts/prepare-fixed-artwork-source.py'))
        with redirect_stdout(io.StringIO()):
            if assembler['main'](['--output', str(cls.capsule)]):
                raise RuntimeError('No fresh fixed-artwork source capsule')
        cls.manifest = drop.prepare(dict(
            schema=1, chain_id='4663', nft_contract=addr(81), seadrop=deployment.SEADROP,
            seadrop_runtime_keccak256=deployment.SEADROP_HASH, creator_payout_address=addr(82),
            fee_bps='333', fee_recipient=addr(83), mint_price_wei='50000000000000011',
            public_wallet_limit='4', max_batch='4', allowed_payers=[addr(90)],
            team=[dict(address=addr(84), quantity='20')], allowlist=[addr(85), addr(86)],
            team_window=dict(start='100', end='199'), allowlist_window=dict(start='200', end='299'),
            public_window=dict(start='300', end='399'), release_unused_team_to_public=False,
            review_notes_sha256='3' * 64, source_sha256=drop.source_identity(source_capsule=cls.capsule)
        ), source_capsule=cls.capsule)

    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name)
        self.output = self.directory / 'new.json'
        self.write('manifest', self.manifest)
        self.plan = dict(schema=1, slug='fixture-v12', mint_end='399',
                         manifest_review_hash=self.manifest['review_hash'], stages={})
        for i, phase in enumerate(('team', 'allowlist', 'public'), 1):
            quantity = (2, 1, 3)[i - 1]
            minter = addr((84, 85, 87)[i - 1])
            caller = addr(90) if i == 2 else minter
            uuid = f'{i:032x}'
            window = self.manifest['request'][phase + '_window']
            self.plan['stages'][phase] = dict(
                stage_uuid=uuid, path='/api/v2/drops/fixture-v12/mint', caller=caller, minter=minter,
                quantity=str(quantity), review_timestamp=window['end'])
            value = str(0 if i == 1 else quantity * 50000000000000011)
            self.write(phase + '.request', dict(minter=minter, quantity=quantity,
                       expected_stage_uuid=uuid, max_mint_price=value, skip_balance_check=False))
            if phase == 'public':
                data = public_data(addr(81), addr(83), 0, quantity)
            else:
                row = next(r for r in self.manifest['proofs'] if r['minter'] == minter)
                data = allow_data(addr(81), addr(83), minter if caller != minter else 0, quantity, row)
            self.write(phase + '.response', dict(
                chain='robinhood', to=deployment.SEADROP, value=value, data=data,
                stage_type='public_sale' if phase == 'public' else 'merkle_presale', stage_uuid=uuid,
                stage_start_time=iso8601(window['start']).replace('+00:00', '.000Z'),
                stage_end_time=iso8601(window['end'])))

    def write(self, name, data):
        (self.directory / (name + '.json')).write_bytes(drop.render(data))

    def run_review(self, *, capsule=None, public_only=False, current=False):
        self.write('plan', self.plan)
        self.error = io.StringIO()
        with redirect_stderr(self.error), patch('socket.create_connection', side_effect=AssertionError):
            args = [
                str(self.directory / 'plan.json'), '--manifest', str(self.directory / 'manifest.json'),
                '--source-capsule', str(capsule or self.capsule), '--captures', str(self.directory),
                '--output', str(self.output)] + (['--public-only'] if public_only else [])
            if current:
                return checkout['main'](args)
            # Retain this fixture's original compiler and payment proofs.
            return checkout['_review'](args, deployment.FIXED_ARTWORK_BUILD_PROFILE)

    def test_selected_cli_refuses_the_prior_capsule(self):
        self.assertEqual(self.run_review(current=True), 1)
        self.assertFalse(self.output.exists())

    def test_scoped_public_uses_only_original_pair_and_never_qualifies_presales(self):
        for phase in ('team', 'allowlist'):
            for kind in ('request', 'response'):
                (self.directory / f'{phase}.{kind}.json').unlink()
        self.assertEqual(self.run_review(), 1)
        self.assertEqual(self.run_review(public_only=True), 1)
        self.plan['schema'] = 2
        self.assertEqual(self.run_review(public_only=True), 1)
        self.plan['stages'] = {'public': self.plan['stages']['public']}
        self.assertEqual(self.run_review(), 1)
        self.assertFalse(self.output.exists())
        self.assertEqual(self.run_review(public_only=True), 0, self.error.getvalue())
        report = drop.decode(self.output.read_bytes())
        self.assertEqual((report['schema'], report['kind']), (2, 'popl_v12_public_checkout_only'))
        self.assertEqual(report['missing_phases'], ['team', 'allowlist'])
        self.assertEqual(set(report['stages']), {'public'})
        self.assertFalse(any(v for k, v in report['boundaries'].items() if k != 'offline_only'))
        self.assertFalse(report['boundaries']['three_stage_review_complete'])
        row = report['stages']['public']
        self.assertEqual(row['expected_fee_wei'], '4995000000000001')
        self.assertEqual(row['response_body_sha256'], hashlib.sha256(
            (self.directory / 'public.response.json').read_bytes()).hexdigest())
        review_hash = report.pop('review_hash')
        self.assertEqual(review_hash, '0x' + hashlib.sha256(
            b'ZZZ_POPL_V12_OPENSEA_PUBLIC_ONLY_V1\n' + drop.canonical(report)).hexdigest())

    def test_scoped_public_keeps_price_window_and_calldata_guards(self):
        self.plan.update(schema=2, stages={'public': self.plan['stages']['public']})
        original = drop.decode((self.directory / 'public.response.json').read_bytes())
        for field, value in (('stage_type', 'signed_presale'), ('value', str(int(original['value']) + 1)),
                             ('stage_start_time', iso8601(299)), ('data', original['data'] + '00')):
            self.write('public.response', dict(original, **{field: value}))
            with self.subTest(field=field):
                self.assertEqual(self.run_review(public_only=True), 1)
                self.assertFalse(self.output.exists())

    def test_known_payment_targets_refused_even_with_a_rebuilt_manifest(self):
        for field, target in (('fee_recipient', addr(81)), ('creator_payout_address', deployment.NATIVE['zzz'])):
            manifest = drop.prepare(dict(self.manifest['request'], **{field: target}),
                                    source_capsule=self.capsule)
            plan = dict(self.plan, manifest_review_hash=manifest['review_hash'])
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'Settlement recipient'):
                checkout['check_plan'](plan, manifest)

    def test_preseal_rejects_team_rollover_and_payments_to_actual_children(self):
        value = preseal.example(profile=deployment.FIXED_ARTWORK_PROFILE)
        value['child_addresses']['royalty_rewards'] = addr(111)
        for changes, error in (({'release_unused_team_to_public': True}, 'preseal_team_reservation'),
                               ({'fee_recipient': addr(111)}, 'preseal_sale_payment_collision'),
                               ({'creator_payout_address': addr(111)}, 'preseal_sale_payment_collision')):
            req = dict(self.manifest['request'], mint_price_wei=preseal.INITIAL_MINT_PRICE, **changes)
            raw = drop.render(drop.prepare(req, source_capsule=self.capsule))
            path = self.directory / 'sale.json'
            path.write_bytes(raw)
            value['settings']['seadrop_terms'] = dict(artifact_path=str(path), artifact_sha256=deployment.sha(raw))
            with self.subTest(changes=changes), self.assertRaisesRegex(deployment.PlanError, error):
                preseal.prepare(value, build_profile=deployment.FIXED_ARTWORK_BUILD_PROFILE, source_capsule=self.capsule)

    def test_exact_v12_three_stages_bind_wire_and_round_fee_on_batch(self):
        self.assertEqual(self.run_review(), 0, self.error.getvalue())
        raw = self.output.read_bytes()
        result = drop.decode(raw)
        self.assertEqual(result['build'], 'fixed-artwork-20261212')
        self.assertEqual(result['order_hash'], deployment.FIXED_ARTWORK_ORDER_HASH)
        self.assertTrue(result['boundaries']['offline_only'])
        self.assertFalse(any(v for k, v in result['boundaries'].items() if k != 'offline_only'))
        for name, row in result['stages'].items():
            for kind in ('request', 'response'):
                wire = (self.directory / f'{name}.{kind}.json').read_bytes()
                self.assertEqual(row[kind + '_body_sha256'], hashlib.sha256(wire).hexdigest())
            self.assertEqual(int(row['gross_wei']),
                             int(row['expected_net_wei']) + int(row['expected_fee_wei']))
        rows = result['stages']
        self.assertEqual(rows['team']['gross_wei'], '0')
        self.assertEqual(rows['allowlist']['expected_fee_wei'], '1665000000000000')
        self.assertEqual(rows['public']['expected_fee_wei'], '4995000000000001')
        self.assertNotIn(addr(85).encode(), raw)
        self.assertNotIn(b'"data":', raw)
        with self.assertRaises(FileExistsError):
            drop.publish(self.output, b'different')
        self.assertEqual(self.output.read_bytes(), raw)

    def test_no_bypass_of_reviewed_sale_end_uuid_reservation_or_build(self):
        for key, value in (('mint_end', '398'), ('manifest_review_hash', '0x' + '1' * 64),
                           ('schema', True), ('slug', 'other')):
            with self.subTest(key=key), self.assertRaises(ValueError):
                checkout['check_plan'](dict(self.plan, **{key: value}), self.manifest)
        stages = deepcopy(self.plan['stages'])
        stages['team']['stage_uuid'] = '00000000-0000-0000-0000-000000000002'
        with self.assertRaises(ValueError):
            checkout['check_plan'](dict(self.plan, stages=stages), self.manifest)
        for key, value in (('release_unused_team_to_public', True), ('seadrop', addr(333)),
                           ('seadrop_runtime_keccak256', '0x' + '3' * 64)):
            changed = deepcopy(self.manifest)
            changed['request'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                checkout['check_plan'](self.plan, changed)
        self.assertEqual(self.run_review(capsule=ROOT), 1)
        self.assertFalse(self.output.exists())

    def test_invalid_wire_guards_and_stage_boundaries_are_not_normalized(self):
        for name, changes in (
            ('request', (('minter', addr(1)), ('quantity', True), ('quantity', 2),
                         ('expected_stage_uuid', '0' * 32), ('max_mint_price', '50000000000000012'),
                         ('skip_balance_check', True), ('token_id', '1'))),
            ('response', (('chain', 'ethereum'), ('stage_uuid', '1' * 32), ('stage_type', 'signed_presale'),
                          ('stage_start_time', iso8601(201)), ('stage_end_time', iso8601(300)),
                          ('stage_end_time', '1970-01-01T00:04:59.000000001Z'),
                          ('stage_end_time', '1970-01-01T00:04:59'), ('from', addr(90)))),
        ):
            key = 'allowlist.' + name
            original = drop.decode((self.directory / (key + '.json')).read_bytes())
            for field, value in changes:
                self.write(key, dict(original, **{field: value}))
                with self.subTest(field=field), self.assertRaises(ValueError):
                    checkout['review_stage']('allowlist', self.plan['stages']['allowlist'],
                                             self.manifest, self.directory, self.capsule)
            self.write(key, original)

    def test_real_proof_review_rejects_an_unapproved_delegated_sender(self):
        self.plan['stages']['allowlist']['caller'] = addr(92)
        self.assertEqual(self.run_review(), 1)
        self.assertIn('allowlist', self.error.getvalue())
        self.assertFalse(self.output.exists())

    def test_last_phase_short_payment_cannot_publish_partial_results(self):
        key = 'public.response'
        response = drop.decode((self.directory / (key + '.json')).read_bytes())
        self.write(key, dict(response, value=str(int(response['value']) - 1)))
        self.assertEqual(self.run_review(), 1)
        self.assertIn('public', self.error.getvalue())
        self.assertFalse(self.output.exists())

    def test_bounded_duplicate_or_incomplete_capture_fails_without_echo(self):
        path = self.directory / 'team.response.json'
        for raw in (b'{"chain":"PRIVATE","chain":"robinhood"}', b' ' * 65537, b'{}'):
            path.write_bytes(raw)
            self.assertEqual(self.run_review(), 1)
            self.assertNotIn('PRIVATE', self.error.getvalue())
        path.unlink()
        self.assertEqual(self.run_review(), 1)
        self.assertFalse(self.output.exists())
