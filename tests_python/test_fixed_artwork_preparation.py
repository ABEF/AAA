"""Focused unsigned mint3 profile checks."""
import runpy
import unittest

from zzz_ops import deployment_plan as deployment
from zzz_ops import deployment_sequence as sequence
from zzz_ops import preseal_plan as preseal


class FixedArtworkPreparationTests(unittest.TestCase):
    profile = deployment.FIXED_ARTWORK_PROFILE

    def fixed_input(self, content_uri="ipfs://reviewed-artwork"):
        value = preseal.example(profile=self.profile)
        value["settings"]["artwork"] = {
            "content_uri": content_uri,
            "order_hash": deployment.FIXED_ARTWORK_ORDER_HASH,
        }
        return value

    def test_explicit_mint3_templates_preserve_v10_shape(self):
        examples = (
            ("deployment", deployment.template(profile=self.profile), deployment.validate),
            ("preseal", preseal.example(profile=self.profile), preseal.validate),
        )
        for prefix, example, validate in examples:
            path = deployment.ROOT / "config" / (
                f"{prefix}-preparation.fixed-artwork.example.json")
            self.assertEqual(deployment.decode(path.read_bytes()), example)
            self.assertEqual(validate(example, profile=self.profile), example)
            with self.assertRaises(deployment.PlanError):
                validate(example)

        old = preseal.example()
        self.assertIn("vrf", old["constructor_input"]["qualification_evidence"])
        self.assertIn("randomness", old["settings"])
        self.assertEqual(preseal.validate(old), old)
        with self.assertRaises(deployment.PlanError):
            preseal.validate(old, profile=self.profile)

    def test_fixed_profile_refuses_inherited_vrf_fields(self):
        value = self.fixed_input()
        value["settings"]["randomness"] = None
        with self.assertRaisesRegex(deployment.PlanError, "input_shape"):
            preseal.validate(value, profile=self.profile)
        value = self.fixed_input()
        value["constructor_input"]["qualification_evidence"]["vrf"] = None
        with self.assertRaisesRegex(deployment.PlanError, "input_shape"):
            preseal.validate(value, profile=self.profile)

    def test_legacy_build_cannot_use_the_fresh_capsule_option(self):
        with self.assertRaisesRegex(deployment.PlanError, "unexpected_source_capsule"):
            deployment.Artifacts(source_capsule=deployment.ROOT)

    def test_fixed_profile_checks_order_and_immutable_uri(self):
        value = self.fixed_input()
        value["settings"]["artwork"]["order_hash"] = "0x" + "12" * 32
        with self.assertRaisesRegex(deployment.PlanError, "preseal_fixed_artwork_order"):
            preseal.validate(value, profile=self.profile)

        value = self.fixed_input("https://example.test/replaceable")
        with self.assertRaisesRegex(deployment.PlanError, "preseal_fixed_artwork_uri"):
            preseal.validate(value, profile=self.profile)

        value = self.fixed_input()
        for constructor_uri in ("", "ipfs://reviewed-artwork"):
            value["constructor_input"]["inputs"]["base_uri"] = constructor_uri
            self.assertEqual(preseal.validate(value, profile=self.profile), value)
        value["constructor_input"]["inputs"]["base_uri"] = "ar://different-content"
        with self.assertRaisesRegex(deployment.PlanError, "preseal_artwork_constructor_uri_mismatch"):
            preseal.validate(value, profile=self.profile)

    def test_new_sequence_only_changes_unprepared_setup(self):
        args = ("0x" + "12" * 20, "7")
        original = sequence.derive(*args)
        planned = sequence.derive(*args, profile=self.profile)
        self.assertEqual(original["transactions"], planned["transactions"])
        self.assertEqual(original["predicted_addresses"], planned["predicted_addresses"])
        self.assertNotEqual(original["construction_order_sha256"], planned["construction_order_sha256"])
        steps = {step["id"]: step for step in planned["unprepared_setup_checklist"]}
        self.assertNotIn("configure:randomness", steps)
        self.assertIn("configure:artwork", steps["configure:seadrop_terms"]["requires"])
        self.assertFalse(planned["ready_for_submission"])

    def test_live_inventory_refuses_fixed_profile_explicitly(self):
        gate = runpy.run_path(str(deployment.ROOT / "scripts" / "validate-production-config.py"))
        for marker in ({"canonical_schema": deployment.FIXED_ARTWORK_CANONICAL_SCHEMA},
                       {"protocol_policy_version": 2}, {"mint_artwork_profile": 3}):
            result = gate["validate"]({"schema_version": 17, **marker})
            self.assertEqual(result["issues"][0]["code"], "fixed_artwork_live_observer_unavailable")
            self.assertFalse(result["production_qualification_supported"])
            self.assertFalse(result["deployment_authorized"])
