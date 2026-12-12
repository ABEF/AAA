"""Focused unsigned mint3 profile checks."""
import runpy
import unittest

from zzz_ops import deployment_plan as deployment
from zzz_ops import deployment_sequence as sequence
from zzz_ops import preseal_plan as preseal


class FixedArtworkPreparationTests(unittest.TestCase):
    profile = deployment.FIXED_ARTWORK_PROFILE
    ipfs_root = "ipfs://bafy" + "a" * 55 + "/"
    ar_root = "ar://" + "A" * 43 + "/"

    def fixed_input(self, content_uri=ipfs_root):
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
        for constructor_uri in ("", self.ipfs_root):
            value["constructor_input"]["inputs"]["base_uri"] = constructor_uri
            self.assertEqual(preseal.validate(value, profile=self.profile), value)
        value["constructor_input"]["inputs"]["base_uri"] = self.ar_root
        with self.assertRaisesRegex(deployment.PlanError, "preseal_artwork_constructor_uri_mismatch"):
            preseal.validate(value, profile=self.profile)

    def test_artwork_directories_preserve_exact_renderer_prefix_and_read_bound(self):
        bound = self.ipfs_root + "x" * (4095 - len(self.ipfs_root)) + "/"
        self.assertEqual(len(bound.encode()), 4096)
        for uri in (self.ipfs_root, "ipfs://Qm" + "1" * 44 + "/Images/~Art_v1-2.0/",
                    self.ar_root + "site/assets/", bound):
            with self.subTest(uri=uri[:80]):
                value = self.fixed_input(uri)
                for constructor in ("", uri):
                    value["constructor_input"]["inputs"]["base_uri"] = constructor
                    self.assertEqual(preseal.validate(value, profile=self.profile), value)

    def test_invalid_renderer_directories_refused_before_both_irreversible_writes(self):
        prefix = self.ipfs_root.rstrip("/")
        invalid = (
            prefix, self.ar_root.rstrip("/"), "ipfs://reviewed-artwork/",
            "ipfs://Qm" + "0" * 44 + "/", "ar://" + "b" * 42 + "/",
            "ipfs:///", "ar:///", prefix + ":443/", prefix + "@host/",
            prefix + "?query/", prefix + "#fragment/", self.ipfs_root + "images",
            self.ipfs_root + "x" * (4096 - len(self.ipfs_root)) + "/",
            *(self.ipfs_root + path for path in (
                "a//b/", "a/../b/", "./", "x%2Fy/", "%2e%2e/", "a\\b/", "a b/",
                "a?b/", "a#b/", "a\x00b/", "a\rb/", "a\nb/", "x\u2215y/")),
        )
        for uri in invalid:
            with self.subTest(uri=uri[:80]):
                value = self.fixed_input(uri)
                ctor = value["constructor_input"]
                ctor["inputs"]["base_uri"] = uri
                with self.assertRaises(deployment.PlanError):
                    deployment.validate(ctor, profile=self.profile)
                ctor["inputs"]["base_uri"] = ""
                with self.assertRaises(deployment.PlanError):
                    preseal.validate(value, profile=self.profile)
        with self.assertRaisesRegex(deployment.PlanError, "preseal_fixed_artwork_uri"):
            preseal.validate(self.fixed_input(""), profile=self.profile)

    def test_v12_readback_requires_reciprocal_identities_and_fresh_state(self):
        roles = ("access", "protocol_policy", "canonical", "nft", "seadrop_mint",
                 "metadata_renderer", "royalty_rewards")
        addresses = {role: "0x" + f"{index:040x}" for index, role in enumerate(roles, 1)}
        result = preseal._seal_boundary_review({"instances": []}, addresses,
            royalty_balance_supported=True, artwork={"content_uri": self.ipfs_root})
        checks = {row["id"]: row for row in result["checks"]}
        self.assertNotIn("randomness", checks)
        for key in ("artwork", "fixed_policy", "fixed_canonical", "fixed_mint_helper",
                    "royalty_allocation_profile"):
            row = checks[key]
            self.assertEqual(row["assigned_target"], addresses[row["target_role"]])
            self.assertLessEqual(row["expected_reads"].keys(), set(row["required_reads"]))
            self.assertFalse(row["verified"])
        for key in ("artwork", "fixed_policy", "fixed_canonical", "fixed_mint_helper"):
            self.assertEqual(checks[key]["expected_reads"]["access()"], addresses["access"])
        self.assertEqual(checks["fixed_policy"]["expected_reads"]["PROTOCOL_POLICY_VERSION()"], 2)
        canonical = checks["fixed_canonical"]["expected_reads"]
        self.assertEqual(canonical["SCHEMA()"],
                         "0x61728f911777740a684212aa54db48e62f571653c44f7dd18cdf5b550d780e81")
        self.assertEqual(canonical["phase()"], 0)
        helper = checks["fixed_mint_helper"]["expected_reads"]
        self.assertEqual(helper["MINT_INTEGRATION_VERSION()"], 1)
        self.assertEqual(helper["totalMinted()"], 0)
        self.assertIs(helper["minting()"], False)
        nft = checks["artwork"]["expected_reads"]
        self.assertEqual(nft["MINT_ARTWORK_PROFILE()"], 3)
        self.assertEqual(nft["artworkBaseURI()"], self.ipfs_root)
        self.assertEqual(nft["metadataRenderer()"], addresses["metadata_renderer"])
        self.assertEqual(nft["royaltyRewards()"], addresses["royalty_rewards"])
        royalty = checks["royalty_allocation_profile"]
        self.assertIn("bitmap payload7", royalty["requirement"])
        self.assertEqual(royalty["expected_reads"], {
            "nft()": addresses["nft"], "ACTIVATION_WINDOW()": 3600,
            "ROYALTY_ALLOCATION_VERSION()": 2, "ROYALTY_SETTLEMENT_VERSION()": 4})
        self.assertFalse(result["all_preconditions_verified"])
        self.assertIsNone(result["seal_calldata"])

    def test_missing_v12_readback_targets_remain_unknown_without_affecting_v10(self):
        args = ({"instances": []}, {})
        current = preseal._seal_boundary_review(*args, royalty_balance_supported=True,
                                                 artwork={"content_uri": None})
        for row in current["checks"]:
            self.assertIsNone(row["assigned_target"])
            self.assertFalse(row["verified"])
            for name in ("access()", "nft()", "artworkBaseURI()", "royaltyRewards()",
                         "metadataRenderer()"):
                self.assertIsNone(row.get("expected_reads", {}).get(name))
        old = preseal._seal_boundary_review(*args, royalty_balance_supported=True)
        self.assertIn("randomness", {row["id"] for row in old["checks"]})
        self.assertFalse(any("expected_reads" in row for row in old["checks"]))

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
