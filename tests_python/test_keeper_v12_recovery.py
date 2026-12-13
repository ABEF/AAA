"""V12 journal and observer recovery. Fixtures only, no signer, service or network."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from keeper import recovery_bundle as recovery, scheduling, sidecar_recovery, v12_profile
from zzz_ops.abi import calldata

NOW = 1_798_000_000


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode()
    path.write_bytes(raw)
    path.chmod(0o600)
    return raw


class KeeperV12RecoveryTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()
        runtime = self.root / 'runtime'
        runtime.mkdir(mode=0o700)
        self.journal = runtime / 'state.json'
        self.path = self.root / 'unsigned.json'
        self.bundle = self.root / 'capture'
        contracts = {name: f'0x{i+40:040x}' for i,name in enumerate(v12_profile.ROLES)}
        hashes = {k:'0x'+digest(k.encode()) for k in (*contracts,'idle_compounding_budget')}
        self.cfg = dict(v12_profile.REQUIRED, chain_id=4663, sender='0x'+'fc'*20,
            reviewed_for_live_use=False, state_path=str(self.journal),
            health_path=str(runtime/'health.json'), lock_path=str(runtime/'lock'),
            contracts=contracts, code_hashes=hashes, idle_compounding_budget='0x'+'ed'*20,
            rpc_urls=['https://offline.invalid/never-bundle'])
        self.raw_cfg = write(self.path, self.cfg)
        self.sources = v12_profile.source_hashes()
        self.marker = v12_profile.keeper_identity(self.cfg, self.sources)
        self.state = dict(chain_id=4663, sender=self.cfg['sender'], contracts=contracts,
            accounting_model='shared-pools-v2', accounting_version=7, fee_intake_version=1,
            execution_price_version=1, v12_identity=self.marker, bucket_cursor=0, next_nonce=8,
            receipt_anchor=dict(number=300, hash='0x'+'34'*32, timestamp=NOW-90, nonce=7),
            last={'compound:7':NOW-90}, spent={'2026-12-01':12345}, retry_after={'harvest:8':NOW+32},
            adjustment_jitter_last_v3={'7':237},
            pending=dict(key='harvest:7',nonce=8,to=contracts['vault'],day='2026-12-01',
                data=calldata('collectFees(uint256,uint256)',7,NOW+180), value=0, hash=None,
                fee_review=dict(schema=2, gas_limit=150000, max_fee_per_gas=100,
                    maximum_cost_wei=15000000, l1_fee_allowance_wei=0,
                    execution_fee_model='eip1559_zero_tip', receipt_fee_policy='included')))
        self.raw = write(self.journal, self.state)

    def capture(self):
        return recovery.backup(self.path,self.bundle,working_directory=self.root,now=NOW)

    def test_hashless_and_hashed_restore_exact_with_original_floors(self):
        for label, tx_hash in [('intent',None), ('hash','0x'+'56'*32)]:
            with self.subTest(label=label):
                self.bundle = self.root / label
                self.state['pending']['hash'] = tx_hash
                original = write(self.journal, self.state)
                manifest, pin = self.capture()
                self.assertEqual(self.marker, manifest['identity']['v12_identity'])
                self.assertEqual(self.sources, manifest['source_files_sha256'])
                self.assertEqual(38,len(self.sources))
                self.assertEqual(13,len(recovery.SOURCE_FILES))
                self.assertEqual(19,len(scheduling.SOURCE_FILES))
                self.assertEqual({'manifest.json','journal.json'},{p.name for p in self.bundle.iterdir()})
                self.assertEqual(original,(self.bundle/'journal.json').read_bytes())
                self.assertNotIn(b'never-bundle',(self.bundle/'manifest.json').read_bytes())
                with self.assertRaises(recovery.RecoveryRefusal):
                    recovery.verify(self.bundle,pin,self.path,max_age_seconds=900,now=NOW+901)
                with self.assertRaises(recovery.RecoveryRefusal):
                    recovery.verify(self.bundle,pin,self.path,max_age_seconds=900,now=NOW+1,minimum_next_nonce=9)
                output = self.root / (label+'-review')
                plan, _ = recovery.restore(self.bundle,pin,self.path,output,max_age_seconds=900,
                    minimum_next_nonce=8,minimum_created_at=NOW,now=NOW+900)
                self.assertFalse(plan['live_ready'] or plan['signer_material_included'])
                self.assertEqual(bool(tx_hash),plan['pending_summary']['hash_present'])
                self.assertEqual(original,(output/'keeper-state.json').read_bytes())
                self.assertEqual(original,self.journal.read_bytes())
                self.assertEqual(self.raw_cfg,self.path.read_bytes())

    def test_journal_requires_coherent_release_checkpoint_and_original_fee_review(self):
        _,_,_,identity = recovery._configuration(self.path,recovery._Budget(60,recovery.DEFAULT_BYTES))
        for field in ('v12_identity','receipt_anchor','next_nonce','pending.fee_review'):
            value = copy.deepcopy(self.state)
            if field.startswith('pending.'):
                del value['pending']['fee_review']
            else:
                del value[field]
            with self.subTest(field=field), self.assertRaises(recovery.RecoveryRefusal):
                recovery._state(recovery._json(value),identity)
        for changed in [dict(next_nonce=None),dict(next_nonce=0),dict(v12_identity='ff'*32),
                        dict(principal_distribution_first=True),dict(royalty_conversion={})]:
            with self.subTest(fields=list(changed)), self.assertRaises(recovery.RecoveryRefusal):
                recovery._state(recovery._json({**self.state,**changed}),identity)
        legacy = {k:v for k,v in identity.items() if k not in ('keeper_release','v12_identity')}
        with self.assertRaises(recovery.RecoveryRefusal):
            recovery._state(self.raw,legacy)
        self.assertEqual(self.raw,self.journal.read_bytes())

    def test_writer_recovery_refuses_diagnostics_configuration_and_source_drift(self):
        diagnostic = dict(self.cfg)
        del diagnostic['keeper_release']
        for changed in [diagnostic,dict(self.cfg,keeper_release=True),dict(self.cfg,reviewed_for_live_use=True),
                        dict(self.cfg,code_hashes=dict(self.cfg['code_hashes'],canonical='0x'+'aa'*32))]:
            write(self.path,changed)
            with self.assertRaises(recovery.RecoveryRefusal):
                self.capture()
            self.assertFalse(self.bundle.exists())
        write(self.path,self.cfg)
        changed = dict(self.sources)
        changed['keeper/sidecar_recovery.py'] = 'ad'*32
        with patch.object(recovery,'source_hashes',return_value=changed), self.assertRaises(recovery.RecoveryRefusal):
            self.capture()
        self.assertFalse(self.bundle.exists())
        manifest, _ = self.capture()
        manifest['producer_files_sha256']['scripts/keeper-recovery.py'] = 'ab'*32
        new_pin = digest(write(self.bundle/'manifest.json',manifest))
        with self.assertRaises(recovery.RecoveryRefusal) as failure:
            recovery.verify(self.bundle,new_pin,self.path,max_age_seconds=900,now=NOW)
        self.assertEqual('release_identity',failure.exception.code)
        self.assertEqual(self.raw,self.journal.read_bytes())

    def test_sidecar_marker_and_schedule_selection_reject_wrong_release(self):
        observer = dict(schema=1,scope_sha256='fa'*32,sequence=1,last_observed_at=NOW,active={},
            pending=dict(intent_sha256='ab'*32,first_seen=NOW-3),outbox=[])
        v12 = recovery._json(dict(observer,v12_identity=self.marker))
        self.assertEqual(observer['pending'],sidecar_recovery._observer(v12,v12_identity=self.marker)['pending'])
        for raw, marker in [(v12,None),(v12,'ab'*32),(recovery._json(observer),self.marker)]:
            with self.assertRaises(sidecar_recovery.SidecarRefusal):
                sidecar_recovery._observer(raw,v12_identity=marker)
        # A file swap can be invisible to the scheduler's final stable read.
        # Its verified capture must independently match the policy before selection.
        manifest, pin = self.capture()
        context = dict(configuration=self.path,working=self.root,identity=manifest['identity'],
            policy=dict(max_backups=2,max_bytes=recovery.DEFAULT_BYTES,max_backup_age_seconds=900,
                configuration_sha256=digest(self.raw_cfg),source_files_sha256=self.sources),
            budget=recovery._Budget(60,recovery.DEFAULT_BYTES),directories={'backup_directory':self.root})
        manifest['configuration_raw_sha256']='af'*32
        with patch.object(scheduling,'_generation_count',return_value=0), \
                patch.object(recovery,'backup',return_value=(manifest,pin)), \
                patch.object(recovery,'verify',return_value=manifest), \
                patch.object(scheduling,'_publish') as publish, self.assertRaises(scheduling.ScheduleRefusal) as failed:
            scheduling._backup(context,NOW)
        self.assertEqual('backup_verification',failed.exception.code)
        publish.assert_not_called()
