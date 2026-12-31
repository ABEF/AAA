"""Independent four-bucket and counterexample inputs for liquid LP reconciliation."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from zzz_ops import lp_reserves as books
from zzz_ops.abi import keccak256
from zzz_ops.errors import RpcError


def addr(i):
    return '0x'+format(i, '040x')


def word(i):
    return '0x'+format(i, '064x')


def pin(i):
    return '0x'+keccak256(bytes([i])).hex()


def key(sig,*args):
    return '0x'+keccak256(sig.encode()).hex()[:8]+''.join(word(x)[2:] for x in args)


# access, NFT, membership, vault, migration, fees, rewards, buyback and ZZZ
class Snapshot:
    def __init__(self,phase=0):
        self.methods = []
        self.native = {}
        self.changed = False
        self.reads = 0
        self.answers = {}
        self.config = dict(schema=1, chain_id=31337, genesis_hash=word(200), minimum_confirmations=4,
                           observed_block=dict(number=100,hash=word(300)),
                           contracts={k:dict(address=addr(i),runtime_hash=pin(i)) for i,k in enumerate(
                               ('access','nft','membership','vault','migration','fees','rewards','buyback','zzz'),1)})
        for i,k in enumerate(('ZZZNFT','ZZZMembership','ZZZVault','ZZZMigration','ZZZFeeController',
                              'ZZZRewards','ZZZBuyback'),2):
            self.put(1,'module(bytes32)',i,int.from_bytes(keccak256(k.encode()),'big'))
            self.put(i,'access()',1)
        for i,fields in {
            1:dict(isSealed=1,canonicalState=0,bootstrap=0,lpExitStarted=int(bool(phase)),
                   paused=int(phase in (1,2)),preparationActive=0),
            2:dict(MINT_ARTWORK_PROFILE=3,mintedCount=1000),
            3:dict(totalEligible=999),
            4:dict(ACCOUNTING_VERSION=7,MAX_BUCKETS=4,bucketCount=4),
            5:dict(exitPhase=phase,currentZZZ=9,zzzCodeHash=int(pin(9),16),remainingETH=101 if phase else 0,
                   remainingZZZ=202 if phase else 0),
            6:dict(FEE_INTAKE_VERSION=1),
            7:dict(LP_ALLOCATION_VERSION=1,assetCount=2),
            8:dict(zzz=9,maxTradeUSD=2**128-1,operatingTradeUSD=0),
        }.items():
            for field,value in fields.items():
                self.put(i,field+'()',value)
        self.put(7,'assets(uint256)',0,0)
        self.put(7,'assets(uint256)',9,1)
        self.put(7,'allocationTree(uint256)',(999,121,242),0)
        statuses = {0:[1,4,1,0],1:[5,4,1,0],2:[5,5,5,0],3:[5,5,5,0]}[phase]
        for j,state in enumerate(statuses):
            bucket = 2**254+j
            live = state in (1,4)
            self.put(4,'bucketAt(uint256)',bucket,j)
            self.put(4,'group(uint256)',(j+1 if state else 0,19+j if state==1 else 0,
                                       4 if live else 0,8 if live else 0,0,0,0,state),bucket)
            shares = 2**200+j if state else 0
            self.put(4,'bucketTotalShares(uint256)',shares,bucket)
            self.put(7,'allocationTree(uint256)',(shares,3 if state else 0,6 if state else 0),bucket)
            for token in (0,9):
                self.put(6,'dust(uint256,address)',19 if live else 0,bucket,token)
                self.put(6,'compoundBalance(uint256,address)',42 if live else 0,bucket,token)
        # Expected values derived from the explicit states above, independent of the implementation.
        for token,m in ((0,1),(9,2)):
            idle = (12,8,0,0)[phase]*m
            fees = (192,131,9,9)[phase]
            self.put(4,'totalIdle(address)',idle,token)
            self.put(6,'accounted(address)',fees,token)
            self.put(6,'buybackBalance(address)',9,token)
            self.put(7,'isAsset(address)',1,token)
            self.put(7,'liabilities(address)',135*m,token)
            self.put(7,'orphaned(address)',0,token)
            self.put(7,'directLiabilities(address)',5*m,token)
            for i,raw in enumerate((idle,101*m if phase else 0,fees,135*m,0),4):
                if token:
                    self.put(9,'balanceOf(address)',raw,i)
                else:
                    self.native[addr(i)] = raw

    def put(self,who,sig,values,*args):
        words = values if type(values) is tuple else (values,)
        self.answers[addr(who),key(sig,*args)] = '0x'+''.join(word(x)[2:] for x in words)

    def call(self,method,params):
        self.methods.append(method)
        if method=='eth_chainId':
            return '0x7a69'
        if method=='eth_getBlockByNumber':
            i = 104 if params[0]=='latest' else int(params[0],16)
            self.reads += int(i==100)
            h = 301 if self.changed and i==100 and self.reads>1 else i+200
            return dict(number=hex(i),hash=word(h),timestamp=hex(1000+i))
        tx,sel = params
        assert sel==dict(blockHash=word(300),requireCanonical=True)
        if method=='eth_getCode':
            return '0x'+tx[-2:]
        if method=='eth_getBalance':
            return hex(self.native[tx])
        assert method=='eth_call' and int(tx['gas'],16)==1_000_000 and set(tx)=={'to','data','gas'}
        result = self.answers[tx['to'],tx['data']]
        if result is None:
            raise RpcError('private RPC body sentinel')
        return result

    def scan(self):
        return books.review(self,self.config)


class TestLPLedgers(unittest.TestCase):
    def test_four_buckets_including_reserved_parked_and_closed(self):
        for i,phase in enumerate(('operating','closing','allocating','ready')):
            c = Snapshot(i)
            report = c.scan()
            self.assertLessEqual(len(c.methods),192)
            self.assertFalse(report['attention'] or report['release_approved'])
            self.assertEqual(report['status']['phase'],phase)
            self.assertEqual(report['status']['operating_trade_usd18'],'0')
            self.assertEqual(report['collective']['weight'],'999')
            self.assertEqual(report['buckets'][1]['individual']['weight'],str(2**200+1))
            self.assertEqual(report['currencies']['ZZZ']['holder_liabilities'],'270')
            self.assertEqual(report['currencies']['ETH']['remaining_principal'],'101' if i else '0')

    def test_no_netting_between_contracts_or_currencies(self):
        c = Snapshot(3)
        c.native[addr(5)] -= 1
        c.native[addr(6)] += 1
        c.put(9,'balanceOf(address)',269,7)
        c.put(9,'balanceOf(address)',1,8)
        out = c.scan()['currencies']
        self.assertEqual(out['ETH']['attention'],['migration_deficit','fees_excess'])
        self.assertEqual(out['ZZZ']['attention'],['rewards_deficit','buyback_excess'])
        self.assertEqual(out['ZZZ']['balances']['rewards']['delta'],'-1')
        self.assertEqual(out['ETH']['balances']['migration']['required'],'101')

    def test_no_double_counting_converted_credits_or_unallocated_rewards(self):
        c = Snapshot()
        c.put(7,'orphaned(address)',6,0)
        c.native[addr(7)] += 6
        eth = c.scan()['currencies']['ETH']
        self.assertEqual(eth['balances']['rewards']['required'],'141')
        self.assertEqual(eth['attention'],['unallocated_lp_rewards'])
        c.put(7,'directLiabilities(address)',6,0)
        with self.assertRaisesRegex(ValueError,'reward classification'):
            c.scan()

    def test_reject_ledger_mismatch_even_if_balance_covers(self):
        for change in [(4,'bucketAt(uint256)',2**254,3),(4,'totalIdle(address)',11,0),
                       (6,'dust(uint256,address)',20,2**254,9),(6,'accounted(address)',191,9),
                       (7,'liabilities(address)',134,0),(7,'allocationTree(uint256)',(998,121,242),0),
                       (4,'bucketTotalShares(uint256)',2**200+1,2**254),(4,'bucketCount()',5),
                       (1,'lpExitStarted()',1),(5,'remainingETH()',5),(8,'operatingTradeUSD()',2**128)]:
            with self.subTest(change=change):
                c = Snapshot()
                c.put(*change)
                with self.assertRaises(ValueError):
                    c.scan()

    def test_changed_anchor_and_identity(self):
        for who,sig,val in [(1,'canonicalState()',2),(1,'isSealed()',0),(2,'MINT_ARTWORK_PROFILE()',2),
                            (5,'currentZZZ()',10),(8,'zzz()',10),(5,'zzzCodeHash()',1),(4,'access()',2)]:
            c = Snapshot()
            c.put(who,sig,val)
            with self.assertRaises(ValueError):
                c.scan()
        c = Snapshot()
        c.changed = True
        with self.assertRaises(ValueError):
            c.scan()
        c = Snapshot()
        c.config['contracts']['fees']['runtime_hash'] = pin(8)
        with self.assertRaises(ValueError):
            c.scan()

    def test_failure_is_never_zero(self):
        c = Snapshot()
        c.answers[addr(9),key('balanceOf(address)',6)] = None
        with self.assertRaises(RpcError):
            c.scan()
        c = Snapshot()
        c.put(6,'compoundBalance(uint256,address)',(42,0),2**254,9)
        with self.assertRaises(ValueError):
            c.scan()

    def test_cli_preserves_original_and_omits_provider_errors(self):
        spec = importlib.util.spec_from_file_location('cli',Path(__file__).resolve().parents[1]/'scripts/reconcile-lp-reserves.py')
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        c = Snapshot()
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,POPL_READ_RPC_URL='private sentinel'), \
             patch.object(cli,'Rpc',return_value=c),contextlib.redirect_stderr(io.StringIO()) as err, \
             contextlib.redirect_stdout(io.StringIO()) as notices:
            root = Path(tmp)
            cfg = root/'config'
            out = root/'report'
            cfg.write_text(json.dumps(c.config))
            path = str(root/'new')
            self.assertEqual(cli.main(['template','--output',path]),0)
            self.assertEqual(json.loads(Path(path).read_bytes()),books.template())
            cmd = ['scan','--config',str(cfg),'--output',str(out)]
            c.native[addr(7)] -= 1
            self.assertEqual(cli.main(cmd),2)
            prev = out.read_bytes()
            self.assertEqual(cli.main(cmd),1)
            self.assertEqual(out.read_bytes(),prev)
            c.answers[addr(9),key('balanceOf(address)',6)] = None
            self.assertEqual(cli.main(cmd[:-1]+[str(root/'failed')]),1)
            self.assertFalse((root/'failed').exists())
            self.assertNotIn('sentinel',err.getvalue()+notices.getvalue())

    def test_cli_reports_the_local_mismatch_without_private_input(self):
        spec = importlib.util.spec_from_file_location('cli',Path(__file__).resolve().parents[1]/'scripts/reconcile-lp-reserves.py')
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        c = Snapshot()
        c.put(7,'liabilities(address)',269,9)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,POPL_READ_RPC_URL='private sentinel'), \
             patch.object(cli,'Rpc',return_value=c),contextlib.redirect_stderr(io.StringIO()) as err:
            cfg = Path(tmp)/'private-sentinel'
            cfg.write_text(json.dumps(c.config))
            out = Path(tmp)/'stopped'
            self.assertEqual(cli.main(['scan','--config',str(cfg),'--output',str(out)]),1)
            self.assertIn('reward classification',err.getvalue())
            self.assertNotIn('sentinel',err.getvalue())
            self.assertFalse(out.exists())
