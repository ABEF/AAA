"""Only the offline provider packaging and refusal paths."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import screen_package as tool


class ProviderPackage(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory=Path(folder.name).resolve()/'profile'

    def test_isolated_helpers_and_existing_output(self):
        result=tool.package(self.directory,build=True)
        self.assertEqual(result['files'],27)
        self.assertEqual(result['offline_refusals'],3)
        self.assertFalse(result['provider_qualified'])
        self.assertEqual(tool.package(self.directory),result)
        with self.assertRaises(FileExistsError):
            tool.package(self.directory,build=True)
        self.assertEqual(sum(f.is_file() for f in self.directory.rglob('*')),27)

    def test_no_execution_with_unreviewed_or_missing_inputs(self):
        with patch.object(tool.subprocess,'run') as command:
            command.return_value.returncode=0
            tool.package(self.directory,build=True)
            command.reset_mock()
            extra=self.directory/'rehearsal/v12-provider/unreviewed.py'
            extra.write_text('fixture')
            with self.assertRaises(ValueError):
                tool.package(self.directory)
            extra.unlink()
            helper=self.directory/'frontend_api/read_batch.py'
            original=helper.read_bytes()
            helper.write_bytes(original+b' ')
            with self.assertRaises(ValueError):
                tool.package(self.directory)
            helper.write_bytes(original)
            (self.directory/'frontend_api/service.py').unlink()
            with self.assertRaises(ValueError):
                tool.package(self.directory)
            command.assert_not_called()

    def test_changed_release_refuses_before_writing(self):
        with patch.object(tool,'RELEASE','0'*64),self.assertRaises(ValueError):
            tool.package(self.directory,build=True)
        self.assertFalse(self.directory.exists())


if __name__=='__main__':
    unittest.main()
