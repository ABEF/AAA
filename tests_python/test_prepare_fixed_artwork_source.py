"""Focused checks of the offline fixed-artwork source assembler."""

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('prepare_fixed_artwork_source',
                                             ROOT / 'scripts/prepare-fixed-artwork-source.py')
ASSEMBLER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ASSEMBLER)


class FixedArtworkSourceAssemblyTests(unittest.TestCase):
    def test_reads_frozen_blob_bytes(self):
        path = 'src/ZZZRewardsCanonical.sol'
        blob = ASSEMBLER.read_git_blobs([path])[path]
        self.assertEqual(ASSEMBLER.sha256(blob), '58f68ade8b9436b6d3b9fa09fd567dbacb057eaf095d449a9f036d362384b818')

    def test_refuses_existing_destination_and_preserves_its_files(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory).resolve() / 'assembly'
            output.mkdir()
            existing = output / 'existing'
            existing.write_bytes(b'preserved')
            with self.assertRaisesRegex(ASSEMBLER.AssemblyError, 'already exists'):
                ASSEMBLER.write_source_tree(output, {'src/file.sol': b'new'}, b'{}\n')
            self.assertEqual(existing.read_bytes(), b'preserved')
            self.assertEqual(list(output.iterdir()), [existing])

    def test_partial_write_failure_does_not_publish_receipt_or_leave_output(self):
        open_path = Path.open

        def fail_second_file(path, *args, **kwargs):
            if path.name == 'second.sol':
                raise OSError('synthetic source write failure')
            return open_path(path, *args, **kwargs)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory).resolve() / 'assembly'
            with patch.object(Path, 'open', fail_second_file), self.assertRaisesRegex(OSError, 'synthetic'):
                ASSEMBLER.write_source_tree(output, {'src/first.sol': b'A', 'src/lib/second.sol': b'B'}, b'{}\n')
            self.assertFalse(output.exists())
