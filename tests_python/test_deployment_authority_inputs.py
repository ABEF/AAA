"""Fresh planner authority admission: offline only, no compiler/RPC/deployment."""
from __future__ import annotations
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from zzz_ops import deployment_plan as D
from zzz_ops import deployment_sequence as sequence
from zzz_ops import preseal_plan as preseal


def reviewed_input():
    value = D.template()
    value['planned_addresses'] = {
        role: '0x' + f'{0x190000 + i:040x}'
        for i, (role, _name, _args) in enumerate(D.TOP)
    }
    value['inputs']['governance'] = '0x' + 'a1' * 20
    return value


class DeploymentAuthorityInputTests(unittest.TestCase):
    def test_v12_child_and_sequencer_roles_cannot_substitute_for_wallets(self):
        profile = D.FIXED_ARTWORK_PROFILE
        account = '0x' + 'eb' * 20
        for child in preseal.CHILDREN:
            for role in ('keeper', 'guardian', 'sequencer'):
                plan = preseal.example(profile=profile)
                plan['child_addresses'][child] = account
                plan['constructor_input']['inputs'][role] = account
                expected = 'preseal_sequencer_collision' if role == 'sequencer' else 'preseal_authority_child_collision'
                with self.subTest(role=role, child=child), self.assertRaisesRegex(D.PlanError, expected):
                    preseal.validate(plan, profile=profile)
        plan = preseal.example(profile=profile)
        plan['constructor_input']['inputs']['sequencer'] = plan['bootstrap'] = account
        with self.assertRaisesRegex(D.PlanError, 'preseal_sequencer_collision'):
            preseal.validate(plan, profile=profile)
        with self.assertRaisesRegex(D.PlanError, 'deployer_is_sequencer'):
            sequence.prepare(plan['constructor_input'], account, '0', build_profile=D.FIXED_ARTWORK_BUILD_PROFILE)

    def test_v12_wallets_exclude_every_top_level_target_and_known_dependency(self):
        profile = D.FIXED_ARTWORK_PROFILE
        value = D.template(profile=profile)
        planned = value['planned_addresses'] = reviewed_input()['planned_addresses']
        targets = (*planned.values(), *D.NATIVE.values(), D.SEADROP)
        feed = '0x' + 'ed' * 20
        value['inputs']['sequencer'] = feed
        for key in ('keeper', 'guardian', 'mint_recipient', 'governance'):
            for target in (*targets, feed):
                with self.subTest(key=key, target=target):
                    raw = dict(value, inputs=dict(value['inputs'], **{key: '0x' + target[2:].upper()}))
                    with self.assertRaisesRegex(D.PlanError, '^(' + key + '_is_|excluded_mint_recipient)'):
                        D.validate(raw, profile=profile)
        for target in targets:
            with self.assertRaisesRegex(D.PlanError, '^sequencer_is_known_contract_role$'):
                D.validate(dict(value, inputs=dict(value['inputs'], sequencer=target)), profile=profile)

    def test_v12_allows_unresolved_preview_and_real_wallet_reuse(self):
        profile = D.FIXED_ARTWORK_PROFILE
        value = D.template(profile=profile)
        self.assertEqual(value, D.validate(value, profile=profile))
        operator = '0x' + 'ba' * 20
        value['inputs'].update(governance=operator, guardian=operator, mint_recipient=operator,
                               keeper='0x' + 'ea' * 20, sequencer=D.ZERO)
        self.assertEqual(value, D.validate(value, profile=profile))

    def test_v12_derived_collision_stops_before_reading_artifacts(self):
        profile = D.FIXED_ARTWORK_PROFILE
        sender = '0x' + 'ba' * 20
        address = sequence.derive(sender, '73', profile=profile)['predicted_addresses']['seadrop_mint']
        for key in ('keeper', 'guardian', 'mint_recipient', 'sequencer'):
            raw = D.template(profile=profile)
            raw['inputs'][key] = address
            with self.subTest(key=key), patch.object(D, 'prepare', side_effect=AssertionError):
                with self.assertRaisesRegex(D.PlanError, '^' + key + '_is_known_contract_role$'):
                    sequence.prepare(raw, sender, '73', build_profile=D.FIXED_ARTWORK_BUILD_PROFILE)

    def test_every_other_planned_protocol_contract_is_not_governance(self):
        for role, _name, _args in D.TOP:
            if role == 'access':
                continue
            with self.subTest(role=role):
                value = reviewed_input()
                value['inputs']['governance'] = value['planned_addresses'][role]
                with self.assertRaisesRegex(D.PlanError, '^governance_is_protocol_address$'):
                    D.validate(value)

    def test_known_native_dependencies_and_seadrop_are_not_governance(self):
        for target in (*D.NATIVE.values(), D.SEADROP):
            with self.subTest(target=target):
                value = reviewed_input()
                value['inputs']['governance'] = target
                with self.assertRaisesRegex(D.PlanError, '^governance_is_external_dependency$'):
                    D.validate(value)

    def test_controller_collision_keeps_existing_diagnostic(self):
        value = reviewed_input()
        value['inputs']['governance'] = value['planned_addresses']['access']
        with self.assertRaisesRegex(D.PlanError, '^governance_is_controller$'):
            D.validate(value)

    def test_partial_plan_and_case_normalization_do_not_hide_collision(self):
        value = D.template()
        value['planned_addresses']['nft'] = '0x' + 'aB' * 20
        value['inputs']['governance'] = '0x' + 'Ab' * 20
        with self.assertRaisesRegex(D.PlanError, '^governance_is_protocol_address$'):
            D.validate(value)

    def test_shared_human_authority_and_unknown_wallet_remain_admissible(self):
        value = reviewed_input()
        wallet = value['inputs']['governance']
        value['inputs'].update(keeper=wallet, guardian=wallet, mint_recipient=wallet)
        result = D.validate(value)
        self.assertEqual(result['inputs']['governance'], wallet)
        self.assertEqual(result['inputs']['keeper'], wallet)
        self.assertEqual(result['inputs']['guardian'], wallet)
        # Offline input validation cannot prove this address is a usable EOA,
        # Safe or delegated account. Actual wallet qualification stays separate.
        self.assertEqual(D.validate(D.template()), D.template())

    def test_invalid_authority_refuses_before_build_or_output_publication(self):
        with tempfile.TemporaryDirectory(prefix='popl-authority-input-') as folder:
            root = Path(folder)
            source, output = root / 'input.json', root / 'never-created.json'
            value = D.template(profile=D.FIXED_ARTWORK_PROFILE)
            value['planned_addresses'] = reviewed_input()['planned_addresses']
            value['inputs']['governance'] = value['planned_addresses']['nft']
            source.write_text(json.dumps(value), encoding='utf-8')
            captured = io.StringIO()
            with patch.object(D, 'Artifacts', side_effect=AssertionError('Build must not be read')), \
                    contextlib.redirect_stderr(captured):
                code = D.main(['--input', str(source), '--output', str(output), '--source-capsule', str(root)])
            report = json.loads(captured.getvalue())
            self.assertEqual(code, 1)
            self.assertEqual(report['reason'], 'governance_is_protocol_address')
            self.assertEqual(report['stage'], 'offline_preparation')
            self.assertFalse(report['transaction_submitted'])
            self.assertFalse(report['output_may_exist'])
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
