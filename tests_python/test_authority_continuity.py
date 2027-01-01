"""Only new cross-interval cases. Use synthetic captures and actual review functions."""
from copy import deepcopy
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

from tests_python import test_authority_receipts as fixtures
from tests_python.test_authority_queue import capture, reviewed
from tests_python.test_authority_turnover import addr, changed, event, word
from zzz_ops import authority_queue as queue, authority_receipts as receipts, operator_review as docs


SCRIPT = Path(__file__).resolve().parents[1]/'scripts/check-authority-continuity.py'
review = runpy.run_path(str(SCRIPT))['compare']


class AuthorityContinuity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.AuthorityReceipts.setUpClass()

    def setUp(self):
        # Reuse input construction only. No earlier test is executed.
        self.lab = lab = fixtures.AuthorityReceipts()
        lab.setUp()
        self.addCleanup(lab.doCleanups)
        lab.next = deepcopy(lab.next)
        self.chain = fixtures.Later()

    def prepare(self):
        lab = self.lab
        lab.later = capture(self.chain, lab.next)
        lab.right['comparison_sha256'] = docs.digest(lab.later)
        need = queue.template(lab.next, lab.later, docs.digest(lab.later))
        present = {row['wallet'] for row in lab.right['wallets']}
        for row in need['wallets']:
            if row['wallet'] not in present:
                lab.right['wallets'].append(reviewed(row))
        inputs = lab.inputs()
        return (*inputs, docs.digest(lab.history.read_bytes()))

    def grant_again(self):
        self.lab.next['retiring'].remove(addr(11))
        self.lab.next['intended']['keepers'].append(addr(11))
        self.chain.tx(15, changed('Keeper', 11, 1))
        self.chain.put(16, 1, 'keepers(address)', 1, addr(11))

    def test_retirement_removed_and_grant_restored(self):
        self.grant_again()
        args = self.prepare()
        nonce_only = receipts.compare(*args[:-1])
        self.assertEqual(nonce_only['attention'], [])
        checked = review(*args)
        self.assertEqual(checked['outcomes'], nonce_only['outcomes'])
        self.assertEqual(checked['attention'], ['grant_reversed_across_intervals',
                                                'retirement_scope_reduced', 'retiring_wallet_reappeared'])
        self.assertEqual(checked['dropped_retirements'], [addr(11)])
        self.assertEqual(checked['reentries'], [dict(wallet=addr(11), action='KeeperChanged',
                                                     block=15, log=1, transaction=word(315))])
        self.assertFalse(checked['ready_for_submission'])

    def test_prior_governor_returns_as_guardian_without_retirement_list(self):
        lab = self.lab
        lab.first = deepcopy(lab.first)
        for cfg in (lab.first, lab.next):
            cfg['retiring'].remove(addr(10))
        lab.earlier = capture(fixtures.Chain(), lab.first)
        lab.left['comparison_sha256'] = docs.digest(lab.earlier)
        lab.next['intended']['guardians'].append(addr(10))
        self.chain.tx(15, changed('Guardian', 10, 1))
        self.chain.put(16, 1, 'guardians(address)', 1, addr(10))
        result = review(*self.prepare())
        self.assertEqual(result['attention'], ['former_principal_reappeared'])
        self.assertEqual(result['reentries'][0]['wallet'], addr(10))

    def test_second_accepted_nomination_crosses_review_boundary(self):
        # Keep governance changes visible even when each comparison individually
        # records a single, expected acceptance by the intended wallet.
        self.chain.tx(15, event(1, 'GovernanceProposed(address,address)', [14, 18], []))
        self.chain.tx(16, event(1, 'GovernanceAccepted(address,address)', [14, 18], []))
        self.chain.put(16, 1, 'governance()', 18)
        self.lab.next['intended']['governance'] = addr(18)
        result = review(*self.prepare())
        self.assertEqual(result['attention'], ['repeated_acceptance_across_intervals'])

    def test_dropped_retirement_without_return_and_saved_approval(self):
        self.lab.next['retiring'].remove(addr(11))
        self.lab.current['operations'] = [dict(fixtures.CALL, source='saved')]
        result = review(*self.prepare())
        self.assertEqual(result['attention'], ['outstanding_operations', 'retirement_scope_reduced'])
        self.assertFalse(result['reentries'])

    def test_repeated_earlier_transaction_or_block(self):
        self.lab.blocks[2]['transactions'].append(word(312))
        with self.assertRaisesRegex(ValueError, 'repeated identity'):
            review(*self.prepare())
        self.lab.blocks[2]['transactions'].pop()
        self.lab.blocks[1]['hash'] = self.lab.blocks[2]['parentHash'] = word(910)
        with self.assertRaisesRegex(ValueError, 'repeated identity'):
            review(*self.prepare())

    def test_capture_changes_after_independent_pin(self):
        args = self.prepare()
        self.lab.history.write_bytes(self.lab.history.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError, 'capture pin'):
            review(*args)

    def test_log_count_cannot_be_less_than_observed_authority_events(self):
        tx = self.lab.tx
        receipt = self.lab.receipt
        tx.update(input='0x1a', to=addr(3), hash=word(315), blockNumber='0xf', blockHash=word(915))
        receipt.update(to=addr(3), transactionHash=word(315), blockNumber='0xf', blockHash=word(915))
        with self.assertRaisesRegex(ValueError, 'inconsistent receipt count'):
            review(*self.prepare())
        receipt['log_count'] = 1
        self.assertIn('check_previous_operation', review(*self.prepare())['attention'])

    def test_isolated_cli_retains_private_files_and_refuses_malformed_input(self):
        target = self.lab.history.parent/'result.json'

        def command(expected, pin=None):
            old, left, new, right, history, digest = self.prepare()
            cli = [sys.executable, '-I', '-B', str(SCRIPT), '--before', str(old), '--before-sha256', left,
                   '--after', str(new), '--after-sha256', right, '--capture', str(history),
                   '--capture-sha256', pin or digest, '--output', str(target)]
            result = subprocess.run(cli, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, expected)
            self.assertNotIn(str(target.parent).encode(), result.stdout+result.stderr)

        command(1, '1'*64)
        self.assertFalse(target.exists())
        command(0)
        first = target.read_bytes()
        command(1)
        self.assertEqual(target.read_bytes(), first)
        target = target.with_name('attention.json')
        self.grant_again()
        command(2)
        report = docs.decode(target.read_bytes())
        self.assertEqual(report['kind'], 'authority_continuity')
        self.assertIn('retiring_wallet_reappeared', report['attention'])
        for key in ('signer_control_verified', 'completeness_verified', 'finality_verified',
                    'ready_for_submission', 'production_approved'):
            self.assertIs(report[key], False)


if __name__ == '__main__':
    unittest.main()
