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

    def run_review(self, *, capsule=None):
        self.write('plan', self.plan)
        self.error = io.StringIO()
        with redirect_stderr(self.error), patch('socket.create_connection', side_effect=AssertionError):
            return checkout['main']([
                str(self.directory / 'plan.json'), '--manifest', str(self.directory / 'manifest.json'),
                '--source-capsule', str(capsule or self.capsule), '--captures', str(self.directory),
                '--output', str(self.output)])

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
