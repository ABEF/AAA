"""V12 build admission using captured compiler streams only. No compiler, RPC or EVM."""

import gzip
import importlib.util
import json
from pathlib import Path
import re
import runpy
from subprocess import CompletedProcess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("fixed_artwork_build", ROOT / "scripts/build-fixed-artwork.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class FixedArtworkReproductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = builder.trusted_build(builder.PROFILE)
        directory = ROOT / spec["directory"]

        def artifact(name):
            return builder.read_pinned(directory / name, spec["files"][name], builder.MAX_BUILD)

        cls.start = json.loads(artifact("START.json"))
        cls.expected = json.loads(artifact(spec["gates"]))
        cls.compiler_input = gzip.decompress(artifact("compiler-input.json.gz"))
        cls.compiler_output = gzip.decompress(artifact("compiler-output.json.gz"))
        cls.prior = json.loads(builder.read_pinned(builder.BASE / "normal-size-evidence.json",
                                                   builder.REFERENCE_GATES_SHA))

    def test_exact_recorded_streams_reproduce_all_size_rows(self):
        actual = builder.size_evidence(self.start, self.compiler_input, self.compiler_output, self.prior)
        self.assertEqual(self.expected, actual)
        self.assertEqual(len(actual["gates"]), 49)
        self.assertFalse(actual["production_approved"])

    def test_same_length_changed_vault_bytecode_is_refused(self):
        data = self.compiler_output
        contract = data.index(b'"ZZZVault":{"abi"', data.index(b'"src/ZZZVault.sol"'))
        match = re.compile(b'"object":"([0-9a-f])').search(data, contract)
        self.assertIsNotNone(match)
        index = match.start(1)
        altered = data[:index] + (b"1" if data[index] == ord("0") else b"0") + data[index + 1:]
        self.assertEqual(len(altered), len(data))
        with self.assertRaisesRegex(ValueError, "Compiler output differs"):
            builder.size_evidence(self.start, self.compiler_input, altered, self.prior)

    def test_changed_input_or_profile_cannot_borrow_a_good_output(self):
        changed = self.compiler_input.replace(b'"runs":1', b'"runs":2', 1)
        self.assertNotEqual(changed, self.compiler_input)
        with self.assertRaisesRegex(ValueError, "Compiler input differs"):
            builder.size_evidence(self.start, changed, self.compiler_output, self.prior)
        with self.assertRaisesRegex(ValueError, "Build identity differs"):
            builder.size_evidence(dict(self.start, candidate_build_id="different"),
                                  self.compiler_input, self.compiler_output, self.prior)

    def test_dependency_added_during_compilation_prevents_success_publication(self):
        assembly = runpy.run_path(str(ROOT / "scripts/prepare-fixed-artwork-source.py"))
        files, _ = assembly["verified_sources"](assembly["load_manifest"]())
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            capsule, output = root / "capsule", root / "build"
            assembly["write_source_tree"](capsule, files, b"{}")
            executable = root / "dummy-compiler"
            executable.write_bytes(b"fixture")

            def insert_extra_source(*args, **kwargs):
                self.assertEqual(kwargs["input"], self.compiler_input)
                (capsule / "node_modules" / "added.sol").write_text("contract Added {}", encoding="ascii")
                return CompletedProcess(args, 0, stdout=b"{}", stderr=b"")

            with patch.object(builder, "SOLC_WINDOWS_SHA", builder.sha(b"fixture")), \
                    patch.object(builder.subprocess, "run", side_effect=insert_extra_source), \
                    self.assertRaisesRegex(ValueError, "Unexpected compiler source inventory"):
                builder.compile_capsule(capsule, executable, output)
            self.assertTrue((output / "compiler-output.json.gz").is_file())
            self.assertFalse((output / "START.json").exists())
            self.assertFalse((output / "normal-size-evidence.json").exists())
