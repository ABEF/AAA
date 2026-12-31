"""Focused refusal and boundary checks for the offline restore join."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from zzz_ops import history_restore_review as audit


class RestoreJoin(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.target = '0x'+'ab'*20
        self.runtime = '0x'+'cd'*32

    def test_require_restore_receipt_even_for_an_archive(self):
        with self.assertRaisesRegex(audit.Refused,'restore receipt'):
            audit.review(self.root,'f'*64,'e'*64,self.root/'unused',self.target,self.runtime)
        (self.root/'restore.json').write_bytes(b'{}')
        with self.assertRaisesRegex(audit.Refused,'restore receipt'):
            audit.review(self.root,'f'*64,'e'*64,self.root/'unused',self.target,self.runtime)

    def test_complete_window_uses_latest_epoch_and_exact_chain_seconds(self):
        cp = dict(schema=3,anchor=dict(number=72,timestamp=700),earliest_served_timestamp=87100)
        tip = dict(number=700,timestamp=87100)
        data = dict(checkpoint=cp,databases=[dict(snapshot=dict(tip=cp['anchor'])),dict(snapshot=dict(tip=tip))])
        self.assertEqual(audit._window(data),(cp,tip))
        tip['timestamp'] -= 1
        with self.assertRaises(audit.Refused):
            audit._window(data)
        cp['earliest_served_timestamp'] -= 1
        with self.assertRaises(audit.Refused):
            audit._window(data)
        data['checkpoint'] = None
        with self.assertRaises(audit.Refused):
            audit._window(data)

    def test_vault_change_at_same_address(self):
        cfg = dict(accounting_version=7,canonical_schema=12,mint_integration_version=3,
                   protocol_policy_version=2,mint_artwork_profile=3,wallet_read_batch=1,
                   contracts=dict(vault=dict(address=self.target,code_hash=self.runtime)))
        audit._identity(cfg,self.target,self.runtime)
        with self.assertRaises(audit.Refused):
            audit._identity(cfg,self.target,'0x'+'cd'*31+'00')
        with self.assertRaises(audit.Refused):
            audit._identity(cfg,'0x'+'bc'*20,self.runtime)
        cfg['wallet_read_batch'] = True
        with self.assertRaises(audit.Refused):
            audit._identity(cfg,self.target,self.runtime)

    def test_body_directory_has_exact_membership_and_content(self):
        raw = bytes.fromhex('6001600055')
        h = hashlib.sha256(raw).hexdigest()
        body = self.root/(h+'.bin')
        with self.assertRaisesRegex(audit.Refused,'missing'):
            audit._check_bodies(self.root,{h})
        body.write_bytes(raw)
        audit._check_bodies(self.root,{h})
        body.write_bytes(raw[::-1])
        with self.assertRaisesRegex(audit.Refused,'digest'):
            audit._check_bodies(self.root,{h})
        body.write_bytes(raw)
        (self.root/'other.bin').write_bytes(raw)
        with self.assertRaisesRegex(audit.Refused,'unexpected'):
            audit._check_bodies(self.root,{h})

    def test_verified_profile_cannot_change_between_checks(self):
        value = dict(rpc_urls=['https://offline.invalid'],history=dict(database='databases/000.sqlite'))
        raw = json.dumps(value).encode()
        profile = self.root/'profile.json'
        profile.write_bytes(raw)
        manifest = dict(files=[dict(path='profile.json',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())])
        cfg = audit._restored_profile(self.root,manifest)
        self.assertEqual(cfg['history']['database'],str(self.root/'databases/000.sqlite'))
        profile.write_bytes(raw.replace(b'000',b'001'))
        with self.assertRaisesRegex(audit.Refused,'profile changed'):
            audit._restored_profile(self.root,manifest)

    def test_final_pass_rejects_receipt_drift_and_new_wal(self):
        def new_file(name,raw):
            (self.root/name).write_bytes(raw)
            return hashlib.sha256(raw).hexdigest()
        manifest = new_file('manifest.json',b'm')
        receipt = new_file('restore.json',b'r')
        data = dict(files=[dict(path='profile.json',bytes=1,sha256=new_file('profile.json',b'p'))])
        audit._check_restore(self.root,data,manifest,receipt)
        new_file('restore.json',b's')
        with self.assertRaises(audit.Refused):
            audit._check_restore(self.root,data,manifest,receipt)
        new_file('restore.json',b'r')
        new_file('old.sqlite-wal',b'private')
        with self.assertRaisesRegex(Exception,'missing or unexpected'):
            audit._check_restore(self.root,data,manifest,receipt)

    def test_command_does_not_log_untrusted_paths(self):
        path = Path(__file__).resolve().parents[1]/'scripts/review-history-restore.py'
        spec = importlib.util.spec_from_file_location('offline_review',path)
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(cli.main(['--restored',str(self.root),'--catalogue','private_sentinel',
                                       '--manifest-sha256','f'*64,'--receipt-sha256','e'*64,
                                       '--vault',self.target,'--vault-code-hash',self.runtime]),1)
            self.assertIn('restore receipt',err.getvalue())
            self.assertNotIn('private_sentinel',err.getvalue())
            self.assertNotIn(str(self.root),err.getvalue())
