"""Focused RC1 wallet-draft comparisons against rc_payout_draft.py output.

Use only the synthetic fixtures. The historical clock is supplied in tests only.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from zzz_ops import principal_draft as check


class Draft(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(self.whole)
        self.review = self.plan['next_unsigned_review']
        self.tx = dict(self.review['transaction'], nonce='0x12', gasPrice='0x2')

    def test_direct_and_dynamic_limits(self):
        old = check.compare(self.plan, self.tx, '18', clock=lambda:4119.999)
        self.assertEqual((old['selected_ids'], old['transaction_gas'], old['maximum_execution_fee_wei']),
                         (2, '1000000', '2000000'))
        self.assertFalse(old['ready_for_submission'] or old['production_approved'])
        self.assertFalse(old['contract_deadline_enforced'])
        dynamic = dict(self.tx, type='0x2', maxFeePerGas='0x2', maxPriorityFeePerGas='0x1', accessList=[])
        del dynamic['gasPrice']
        dynamic['gasLimit'] = dynamic.pop('gas')
        self.assertEqual(check.compare(self.plan, dynamic, '18', clock=lambda:4000), old)
        for changes in (dict(gasPrice='0x1'), dict(maxPriorityFeePerGas='0x3'), dict(maxFeePerGas='0x3'),
                        dict(accessList=[{}]), dict(type='0x1'), dict(gas='0xf4240')):
            with self.assertRaises(check.Refused):
                check.compare(self.plan, dict(dynamic, **changes), '18', clock=lambda:4000)

    def test_only_the_planned_subset(self):
        part = json.loads(self.partial)
        tx = dict(part['next_unsigned_review']['transaction'], nonce='0x12', gasPrice='0x2')
        result = check.compare(part, tx, '18', clock=lambda:4000)
        self.assertEqual(result['selected_ids'], 1)
        self.assertEqual(len(part['isolated_no_progress']), 1)
        with self.assertRaisesRegex(check.Refused, 'changed_call'):
            check.compare(part, self.tx, '18', clock=lambda:4000)

    def test_wallet_auto_estimates(self):
        for gas in (100000, 125000, 999999, 1000001):
            with self.assertRaisesRegex(check.Refused, 'wallet_gas_changed'):
                check.compare(self.plan, dict(self.tx, gas=hex(gas)), '18', clock=lambda:4000)

    def test_wallet_shape_and_transaction_binding(self):
        data = self.tx['data']
        reverse = data[:-128] + data[-64:] + data[-128:-64]
        for changes in (dict(chainId='0x1'), dict(value='0x1'), {'from':self.tx['to']},
                        dict(to=self.tx['from']), dict(nonce='0x13'), dict(gasPrice='0x3'),
                        dict(data=reverse), dict(data=data+'00'), dict(gasLimit=self.tx['gas']),
                        dict(authorizationList=[]), dict(r='0x1'), dict(type='0x4'),
                        dict(gasPrice=True), dict(gas=1000000), dict(nonce='0x012'),
                        dict(gas='0x1'+'0'*64), dict(value='0x00')):
            with self.assertRaises(check.Refused):
                check.compare(self.plan, dict(self.tx, **changes), '18', clock=lambda:4000)
        with self.assertRaisesRegex(check.Refused, 'nonce_changed'):
            check.compare(self.plan, self.tx, '17', clock=lambda:4000)

    def test_original_expiry_binds_both_reads(self):
        for now in (3999, 4120, 4121):
            with self.assertRaisesRegex(check.Refused, 'stale_plan'):
                check.compare(self.plan, self.tx, '18', clock=lambda:now)
        self.plan['valid_until'] = 4010
        with self.assertRaisesRegex(check.Refused, 'stale_plan'):
            check.compare(self.plan, self.tx, '18', clock=lambda:4010)

    def test_wallet_cannot_rescue_partial_or_missing_review(self):
        for phase in ('initial', 'final'):
            for count in (0, 1, True):
                plan = copy.deepcopy(self.plan)
                result = plan['next_unsigned_review']['simulation'][phase]['result']
                result.update(paid_count=count, partial=False)
                with self.assertRaisesRegex(check.Refused, 'incomplete_distribution'):
                    check.compare(plan, self.tx, '18', clock=lambda:4000)
        self.plan['next_unsigned_review'] = None
        with self.assertRaisesRegex(check.Refused, 'no_reviewed_batch'):
            check.compare(self.plan, self.tx, '18', clock=lambda:4000)

    def test_mixed_profiles_mutated_ownership_and_fee_controls(self):
        for path, replacement in [
            ('review.manifest.profile', 'guarded-fixed-artwork-20261214'),
            ('preparer_source_sha256', {}), ('review.review_hash', '0x'+'0'*64),
            ('original_fee_policy.max_network_fee_wei', '1999999'),
            ('original_fee_policy.estimate_includes_all_fees', False),
            ('final_snapshot.controls.payout.selected_entries', []),
            ('simulation.initial.minimum_25_percent_padded_gas', '124999'),
            ('simulation.final.governance_balance_wei', '0'),
            ('simulation.final.gas_strategy', 'frozen_initial_padded_estimate'),
            ('simulation.final.block_gas_limit', '999999'),
            ('network_gas.transaction_gas', '125000'), ('transaction.data', '0x'),
            ('last_head.hash', '0x'+'a1'*32)]:
            plan = copy.deepcopy(self.plan)
            obj = plan['next_unsigned_review']
            *keys, field = path.split('.')
            for key in keys:
                obj = obj[key]
            obj[field] = replacement
            with self.subTest(field=path), self.assertRaises(check.Refused):
                check.compare(plan, self.tx, '18', clock=lambda:4000)

    def test_files_digest_duplicate_keys_and_clock(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan, draft = Path(tmp)/'plan.json', Path(tmp)/'draft.json'
            plan.write_bytes(self.whole)
            pin = hashlib.sha256(self.whole).hexdigest()
            raw = json.dumps(self.tx).encode()
            draft.write_bytes(raw)
            result = check.inspect(plan, pin, draft, '18', clock=lambda:4000)
            self.assertEqual(result['draft_sha256'], hashlib.sha256(raw).hexdigest())
            self.assertEqual(result['plan_sha256'], pin)
            # CLI has no clock override. An expired fixture must be refused.
            cli = subprocess.run([sys.executable, '-I', '-B', str(ROOT/'scripts/check-principal-draft.py'),
                                 '--plan', str(plan), '--plan-sha256', pin, '--draft', str(draft),
                                 '--expected-nonce', '18'], capture_output=True, timeout=15)
            self.assertEqual((cli.returncode, cli.stdout, json.loads(cli.stderr)['error']),
                             (1, b'', 'stale_plan'))
            for malformed in (b'{"gas":"0x1",'+raw[1:], b' '*(check.MAX_DRAFT+1), b'{"value":0.0}'):
                draft.write_bytes(malformed)
                with self.assertRaises(ValueError):
                    check.inspect(plan, pin, draft, '18', clock=lambda:4000)
            draft.write_bytes(raw)
            plan.write_bytes(self.whole + b' ')
            with self.assertRaisesRegex(check.Refused, 'plan_digest_mismatch'):
                check.inspect(plan, pin, draft, '18', clock=lambda:4000)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--fixtures', type=Path, required=True)
    fixtures = parser.parse_args().fixtures
    for name in ('whole', 'partial'):
        raw = check.read_bounded(fixtures/(name+'.json'), check.offline.MAX_ARTIFACT)
        setattr(Draft, name, raw)
    unittest.main(argv=[sys.argv[0]], verbosity=2)
