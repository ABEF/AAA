"""Fresh V12 writer boundaries. All fixtures are local, synthetic and unsigned."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from keeper import monitor, v12_profile
from keeper.operation_review import ReadOnlyKeeper
from zzz_ops.abi import calldata, keccak256
from zzz_ops.rpc import RpcError


def make_release_config(folder):
    contracts = {role: f'0x{i+1:040x}' for i, role in enumerate(v12_profile.ROLES)}
    pins = dict.fromkeys((*contracts, 'idle_compounding_budget'), '0x'+keccak256(b'x').hex())
    return dict(v12_profile.REQUIRED, chain_id=4663, contracts=contracts, sender='0x'+'aa'*20,
        code_hashes=pins, idle_compounding_budget='0x'+'bb'*20, reviewed_for_live_use=False,
        state_path=str(folder/'journal.json'), health_path=str(folder/'health.json'),
        lock_path=str(folder/'keeper.lock'), maintenance={'compound': False},
        receipt_fee_policy='included', confirmations=12, interval_seconds=240,
        max_gas_limit=24000000, max_gas_price_wei=30, max_transaction_cost_wei=720000000,
        max_daily_cost_wei=1440000000)


class Reads:
    def __init__(self):
        now = int(time.time())
        self.base = dict(number='0x13', timestamp=hex(now-15), hash='0x'+'11'*32)
        self.head = dict(number='0x20', timestamp=hex(now), hash='0x'+'22'*32)
        self.counts = {'latest':0,'pending':0}
        self.calls = []
        self.receipt = None

    def call(self, method, params):
        self.calls.append(method)
        if method == 'eth_getBlockByNumber':
            return {'latest':self.head, '0x13':self.base, '0x20':self.head}[params[0]]
        if method == 'eth_getTransactionCount':
            return hex(self.counts[params[1]])
        if method == 'eth_getTransactionByHash':
            return self.transaction
        if method == 'eth_getTransactionReceipt':
            return self.receipt
        if method == 'eth_chainId':
            return 4663
        if method == 'eth_getCode':
            return '0x78'
        raise AssertionError('Unexpected RPC: '+method)


class Writer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.config = make_release_config(Path(tmp.name))
        self.journal = Path(self.config['state_path'])
        self.health = Path(self.config['health_path'])
        self.rpc = Reads()
        silence = patch.object(monitor, 'log')
        silence.start()
        self.addCleanup(silence.stop)

    def keeper(self, **kw):
        return monitor.Keeper(self.config,rpc=self.rpc,**kw)

    def initialize(self):
        k = self.keeper(initialize_v12=True)
        with patch.object(k,'_verify_v12'), patch.object(k,'_validate_accounting_version'), \
                patch.object(k,'_validate_lp_routing'):
            k.initialize_state()
        return k

    def pending(self):
        k = self.initialize()
        p = dict(key='compound:7',nonce=0,value=0,hash='0x'+'bb'*32,day='2026-01-01',
            to=k.contracts['compounder'],data=calldata('compound(uint256,uint128,uint256)',7,1,77),
            fee_review=dict(schema=1,gas_limit=100000,max_fee_per_gas=3,l1_fee_allowance_wei=0,
                            maximum_cost_wei=300000,receipt_fee_policy='included'))
        k.state['pending'] = p
        k.save()
        tx = dict(blockNumber=self.rpc.base['number'], blockHash=self.rpc.base['hash'],
                  transactionIndex='0x0',to=p['to'])
        tx['from'] = k.sender
        self.rpc.transaction = dict(tx,hash=p['hash'],chainId=hex(k.chain),nonce='0x0',input=p['data'],
                                    value='0x0',gas=hex(100000),gasPrice='0x3')
        self.rpc.receipt = dict(tx,transactionHash=p['hash'],status='0x1',effectiveGasPrice='0x3',
                                gasUsed=hex(80000),logs=[])
        self.rpc.calls.clear()

    def test_explicit_unsigned_admission(self):
        with self.assertRaises(ValueError):
            self.keeper(live=True)
        with self.assertRaises(ValueError):
            ReadOnlyKeeper(self.config,rpc=self.rpc)
        with self.assertRaises(ValueError):
            self.keeper()
        for field in v12_profile.REQUIRED:
            with self.subTest(field=field), patch.dict(self.config, {field:float(self.config[field])}), \
                    self.assertRaises(ValueError):
                self.keeper(initialize_v12=True)
        for key in ('keystore','password_file','reviewed_for_live_use'):
            with patch.dict(self.config, {key:True}), self.assertRaises(ValueError):
                self.keeper(initialize_v12=True)
        self.assertFalse(self.journal.exists())
        self.assertEqual(self.rpc.calls, [])

    def test_release_identity_rejects_noncanonical_chain_or_model(self):
        for chain in (False, 0, -1, 4663.0, '4663', 2**256):
            with self.subTest(chain=chain), self.assertRaises(ValueError):
                v12_profile.require_v12(dict(self.config,chain_id=chain))
        with self.assertRaises(ValueError):
            v12_profile.require_v12(dict(self.config,accounting_model='other'))
        v12_profile.require_v12(dict(self.config,accounting_model='shared-pools-v2'))

    def test_used_sender_both_tags_and_missing_binding(self):
        k = self.keeper(initialize_v12=True)
        with self.assertRaisesRegex(AssertionError,'eth_call'):
            k.initialize_state()
        for tag in self.rpc.counts:
            with patch.dict(self.rpc.counts,{tag:1}), self.assertRaisesRegex(ValueError,'Used keeper'):
                self.initialize()
        self.assertFalse(self.journal.exists())
        k = self.initialize()
        self.assertEqual(k.state['next_nonce'],0)
        self.assertEqual(k.state['v12_identity'],v12_profile.keeper_identity(self.config))
        with self.assertRaises(ValueError):
            self.keeper(initialize_v12=True)

    def test_reject_both_journal_directions_and_pin_drift(self):
        self.initialize()
        saved = self.journal.read_bytes()
        historical = dict(self.config,protocol_policy_version=1)
        for key in ('keeper_release','canonical_schema','mint_artwork_profile'):
            historical.pop(key)
        with self.assertRaisesRegex(ValueError,'V12 journal'):
            monitor.Keeper(historical,rpc=self.rpc)
        with patch.dict(self.config['code_hashes'],{'nft':'0x'+'11'*32}), self.assertRaises(ValueError):
            self.keeper()
        new_sources = dict(v12_profile.source_hashes())
        new_sources['keeper/monitor.py'] = hashlib.sha256(b'other').hexdigest()
        with patch.object(v12_profile,'source_hashes',return_value=new_sources), self.assertRaises(ValueError):
            self.keeper()
        self.assertEqual(self.journal.read_bytes(),saved)
        old = json.loads(saved)
        del old['v12_identity']
        self.journal.write_text(json.dumps(old))
        with self.assertRaises(ValueError):
            self.keeper()

    def test_preserve_outside_replacement_and_changed_nonce(self):
        k = self.initialize()
        saved = self.journal.read_bytes()
        self.rpc.counts['pending'] = 1
        with patch.object(k,'_verify_v12'), self.assertRaisesRegex(RpcError,'nonce'):
            k.cycle()
        self.assertEqual(self.journal.read_bytes(),saved)
        replacement = saved + b' '
        self.journal.write_bytes(replacement)
        with self.assertRaisesRegex(ValueError,'changed outside'):
            k.save()
        self.assertEqual(self.journal.read_bytes(),replacement)

    def test_receipt_only_then_nonce_anchor_and_heartbeat(self):
        self.pending()
        k = self.keeper()
        with self.assertRaises(ValueError):
            k.resolve_pending('0x'+'cc'*32)
        self.assertEqual(self.rpc.calls,[])
        with patch.object(k,'_verify_v12',side_effect=AssertionError):
            self.assertFalse(k.run_cycle())
        record = json.loads(self.health.read_bytes())
        self.assertEqual(record['status'],'degraded')
        self.assertEqual(record['source_files_sha256'],v12_profile.source_hashes())
        state = self.keeper().state
        self.assertEqual(state['v12_identity'],record['v12_identity'])
        self.assertIsNone(state['pending'])
        self.assertEqual(state['next_nonce'],1)
        self.assertEqual(state['receipt_anchor']['hash'],self.rpc.base['hash'])
        stamp = int(self.rpc.base['timestamp'],16)
        day = dt.datetime.fromtimestamp(stamp,dt.timezone.utc).date().isoformat()
        self.assertEqual(state['spent'],{day:240000})
        self.assertEqual(state['last'],{'compound:7':stamp})
        self.assertEqual(self.rpc.calls.count('eth_getTransactionReceipt'),1)

    def test_pending_storage_failure_and_reorg_preserve_recovery(self):
        self.pending()
        raw = self.journal.read_bytes()
        k = self.keeper()
        with patch.dict(self.rpc.receipt,{'blockHash':'0x'+'44'*32}):
            k.run_cycle()
        self.assertEqual(self.journal.read_bytes(),raw)
        self.assertEqual(json.loads(self.health.read_bytes())['status'],'awaiting_receipt')
        with patch('zzz_ops.state.atomic_json', side_effect=OSError('injected disk failure')), \
                self.assertRaises(OSError):
            k.cycle()
        self.assertEqual(self.journal.read_bytes(),raw)
        self.assertEqual(k.state, json.loads(raw))
        self.assertNotIn('eth_getCode', self.rpc.calls)
