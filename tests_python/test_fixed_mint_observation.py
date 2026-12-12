"""Source-bound V12 sale observations with an injected canonical RPC."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
from pathlib import Path
import runpy
import tempfile
import unittest

from zzz_ops import deployment_plan as D, opensea_drop as drop
from zzz_ops.abi import calldata, keccak256


readback = runpy.run_path(str(D.ROOT / 'scripts/observe-fixed-artwork-mint.py'))


def addr(i):
    return '0x' + f'{i:040x}'


def digest(raw):
    return '0x' + keccak256(raw).hex()


class Snapshot:
    def __init__(self, plan, manifest):
        self.by_role = {k: v['address'] for k, v in plan['contracts'].items()}
        self.by_role['seadrop'] = D.SEADROP
        self.code = {a: '0x' + role.encode().hex() for role, a in self.by_role.items()}
        root = D.ROOT / 'reports/opensea-integration-20261109/official-seadrop/derived'
        self.code[D.SEADROP] = '0x' + (root / 'deployed-runtime.hex').read_text().strip().removeprefix('0x')
        self.rows = {(self.by_role[role], data): result for role, _, data, result
                     in readback['expected'](plan, manifest, self.by_role)}
        self.anchor = dict(blockHash=plan['observed_block']['hash'], requireCanonical=True)
        self.headers = {'0x0': (0, plan['genesis_hash'], 1), '0xa': (10, self.anchor['blockHash'], 50),
                        'latest': (12, '0x' + '66'*32, 60)}
        self.reorg = False
        self.head_reads = 0

    def call(self, method, params):
        if method == 'eth_chainId':
            return hex(4663)
        if method == 'eth_getBlockByNumber':
            tag, full = params
            if full is not False:
                raise AssertionError
            n, block_hash, stamp = self.headers[tag]
            if tag == 'latest':
                self.head_reads += 1
            if tag == '0xa' and self.reorg and self.head_reads > 1:
                block_hash = '0x' + 'aa'*32
            return dict(number=hex(n), hash=block_hash, timestamp=hex(stamp))
        if params[1:] != [self.anchor]:
            raise AssertionError('All state reads must use the same canonical hash')
        if method == 'eth_getCode':
            return self.code[params[0]]
        if method != 'eth_call' or set(params[0]) != {'to', 'data', 'gas'} or int(params[0]['gas'], 16) != 1000000:
            raise AssertionError('Only bounded reads allowed')
        return self.rows[params[0]['to'], params[0]['data']]


class V12Observation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.source = Path(tmp.name) / 'source'
        assemble = runpy.run_path(str(D.ROOT / 'scripts/prepare-fixed-artwork-source.py'))
        with redirect_stdout(io.StringIO()):
            if assemble['main'](['--output', str(cls.source)]):
                raise RuntimeError('Source capsule unavailable')
        cls.plan = p = readback['template']()
        for i, (role, record) in enumerate(p['contracts'].items(), 1):
            record.update(address=addr(i), runtime_keccak256=digest(role.encode()))
        p.update(genesis_hash='0x'+'11'*32, minimum_confirmations=2, bootstrap=addr(100),
                 governance=addr(101), mint_paused=True, protocol_paused=False, content_uri='ar://'+'A'*43+'/test/',
                 observed_block=dict(number=10, hash='0x'+'33'*32, timestamp=50),
                 sale_revision=2, helper_revision=7, mint_end_revision=1)
        cls.manifest = drop.prepare(dict(
            schema=1, chain_id='4663', nft_contract=p['contracts']['nft']['address'],
            seadrop=D.SEADROP, seadrop_runtime_keccak256=D.SEADROP_HASH,
            creator_payout_address=addr(102), fee_bps='250', fee_recipient=addr(103),
            mint_price_wei='50000000000000000', public_wallet_limit='4', max_batch='4',
            allowed_payers=[addr(107), addr(108)], team=[dict(address=addr(105), quantity='20')],
            allowlist=[addr(106)], team_window=dict(start='100', end='199'),
            allowlist_window=dict(start='200', end='299'), public_window=dict(start='300', end='399'),
            release_unused_team_to_public=False, review_notes_sha256='3'*64,
            source_sha256=drop.source_identity(source_capsule=cls.source)), source_capsule=cls.source)
        p['manifest_review_hash'] = cls.manifest['review_hash']

    def run_read(self, rpc, plan=None):
        return readback['observe'](plan or self.plan, self.manifest, self.source, rpc)

    def test_exact_pins_sale_and_royalty_deadline_without_approval(self):
        for revision in (0, 1):
            plan = dict(self.plan, mint_end_revision=revision)
            rpc = Snapshot(plan, self.manifest)
            key = D.SEADROP, calldata('getPayers(address)', rpc.by_role['nft'])
            data = rpc.rows[key]
            rpc.rows[key] = data[:-128] + data[-64:] + data[-128:-64]
            result = self.run_read(rpc, plan)
            self.assertEqual(result['runtime_count'], 9)
            self.assertEqual(result['getter_count'], len(rpc.rows))
            self.assertIs(result['mint_end_set'], bool(revision))
            self.assertIs(result['interim_without_deadline'], not bool(revision))
            self.assertTrue(result['mint_paused'])
            self.assertFalse(result['protocol_paused'])
            self.assertFalse(any(result[k] for k in ('full_inventory_verified','production_approved',
                                                     'sealing_authorized','ready_for_submission','opensea_accepted')))
            for role, sig, val in (('royalty_rewards','royaltiesOpenAt()',3999 if revision else 0),
                                   ('nft','MINT_ARTWORK_PROFILE()',3), ('protocol_policy','PROTOCOL_POLICY_VERSION()',2)):
                self.assertEqual(int(rpc.rows[rpc.by_role[role],calldata(sig)],16), val)

    def test_actual_compiler_abi_contains_all_expected_reads(self):
        build = D.Artifacts(build_profile=D.FIXED_ARTWORK_BUILD_PROFILE, source_capsule=self.source)
        names = {role:name for role,name,_ in D.TOP}
        names['royalty_rewards']='ZZZRoyaltyRewards'
        abis = {role:build.contract(names[role])[1]['abi'] for role in readback['ROLES']}
        abis['seadrop']=build.output['contracts']['src/interfaces/IZZZSeaDrop.sol']['IZZZSeaDrop']['abi']
        rpc = Snapshot(self.plan,self.manifest)
        for role, signature, data, result in readback['expected'](self.plan,self.manifest,rpc.by_role):
            possible = [a for a in abis[role] if a.get('type')=='function' and
                        a['name']+'('+','.join(t['type'] for t in a['inputs'])+')' == signature]
            self.assertEqual(len(possible),1,(role,signature))
            self.assertIn(possible[0]['stateMutability'],('pure','view'))
            outputs=possible[0]['outputs']
            if not any(t['type'] in ('address[]','string') for t in outputs):
                words = sum(len(t['components']) if t['type']=='tuple' else 1 for t in outputs)
                self.assertEqual(len(result), 2+64*words, signature)

    def test_drift_reorg_expiry_and_duplicate_payers_refuse(self):
        for issue in ('runtime','royalty','reorg','start','mixed','payer','sale','manifest','sealed','pending','pause'):
            with self.subTest(issue=issue):
                p=deepcopy(self.plan)
                rpc=Snapshot(p,self.manifest)
                if issue=='runtime': rpc.code[rpc.by_role['canonical']]='0x01'
                if issue=='royalty': p['mint_end_revision']=0
                if issue=='reorg': rpc.reorg=True
                if issue=='start': rpc.headers['latest']=(12,'0x'+'66'*32,100)
                if issue=='mixed': p['build']=D.DEFAULT_BUILD_PROFILE
                if issue=='payer':
                    key=D.SEADROP,calldata('getPayers(address)',rpc.by_role['nft'])
                    rpc.rows[key]=rpc.rows[key][:-64]+f'{107:064x}'
                if issue=='sale': rpc.rows[D.SEADROP,calldata('getPublicDrop(address)',rpc.by_role['nft'])]='0x'+'00'*192
                if issue=='manifest': p['manifest_review_hash']='0x'+'55'*32
                if issue=='sealed': rpc.rows[rpc.by_role['access'],calldata('isSealed()')]='0x'+f'{1:064x}'
                if issue=='pending': rpc.rows[rpc.by_role['access'],calldata('pendingGovernance()')]='0x'+f'{99:064x}'
                if issue=='pause': p['protocol_paused']=True
                with self.assertRaises(ValueError):
                    self.run_read(rpc,p)
