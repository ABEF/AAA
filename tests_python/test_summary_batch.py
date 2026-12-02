"""NEW fixed summary-constructor protocol checks; no old test bodies run."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from frontend_api import canonical_cache as cache
from frontend_api import summary_batch as batch
from frontend_api.service import Projection, ProjectionError, _bool
from zzz_ops.abi import keccak256
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.work_budget import Budget, BudgetedRPC, request_scope

ROOT=Path(__file__).resolve().parents[1]
BLOCK={'blockHash':'0x'+'b2'*32,'requireCanonical':True}
MODULES=tuple('0x'+f'{value:040x}' for value in (10,11,12,13))
OWNER='0x'+f'{99:040x}'
ETH='0x'+'0'*40
word=lambda value:int(value).to_bytes(32,'big')


def rows(modules,ids):
    """Independent expected order/selector/typed values, not parser output."""
    for identifier in ids:
        ordinal=identifier+7
        yield modules[0],'ownerOf(uint256)',(identifier,),1,(int(OWNER,16),0)
        yield modules[0],'mintOrdinalOf(uint256)',(identifier,),1,(ordinal,0)
        yield modules[0],'tokenAtOrdinal(uint256)',(ordinal,),1,(identifier,0)
        yield modules[2],'weightOf(uint256)',(identifier,),1,(identifier%3+1,0)
        yield modules[1],'nftStatus(uint256)',(identifier,),1,(1,0)
        yield modules[1],'nftBucket(uint256)',(identifier,),1,(1,0)
        yield modules[1],'sharesOf(uint256)',(identifier,),1,(identifier*10,0)
        yield modules[0],'currentLPValue(uint256)',(identifier,),2,(1,identifier*1000)
        yield modules[3],'claimable(uint256,address)',(identifier,ETH),1,(identifier*20,0)
        yield modules[2],'claimable(uint256,address)',(identifier,ETH),1,(identifier*31,0)


class FixtureRPC:
    def __init__(self):
        self.calls=[];self.groups=[];self.failed=set();self.malformed=set();self.values={};self.corrupt=None

    def call(self,method,params=None):
        self.calls.append((method,params))
        if method!='eth_call' or set(params[0])!={'from','value','gas','data'}:
            raise AssertionError('Unexpected scalar retry or RPC method')
        tx,block=params
        if tx['from']!=ETH or tx['value']!='0x0' or tx['gas']!=hex(24_000_000) or block!=BLOCK:
            raise AssertionError('Wrong ordinary bounded canonical call envelope')
        artifact=json.loads((ROOT/batch.FILES[1]).read_bytes())
        creation=bytes.fromhex(artifact['creation_bytecode'][2:]);wire=bytes.fromhex(tx['data'][2:])
        if wire[:len(creation)]!=creation:raise AssertionError('Unpinned constructor program')
        arguments=wire[len(creation):]
        words=[int.from_bytes(arguments[i:i+32],'big') for i in range(0,len(arguments),32)]
        if len(arguments)%32 or len(words)<7 or words[4]!=160:
            raise AssertionError('Noncanonical summary constructor ABI')
        modules=tuple('0x'+f'{value:040x}' for value in words[:4]);count=words[5];ids=tuple(words[6:])
        if count!=len(ids) or not 1<=count<=3:raise AssertionError('Wrong fixed constructor group')
        self.groups.append(ids)
        output=keccak256(b'POPL_WALLET_STATIC_SUMMARY_BATCH_V1')+word(31337)+keccak256(arguments)+word(count*10)
        for target,signature,args,width,values in rows(modules,ids):
            key=target,signature,args
            if signature=='tokenAtOrdinal(uint256)' and (modules[0],'mintOrdinalOf(uint256)',(args[0]-7,)) in self.failed:
                output+=word(0)*3;continue
            status=0 if key in self.failed else 2 if key in self.malformed else 1
            values=self.values.get(key,values)
            output+=word(status)+b''.join(word(v if status==1 else 0) for v in values)
        if self.corrupt is not None:output=self.corrupt(output)
        return '0x'+output.hex()


class View:
    _call=Projection._call;_uint=Projection._uint;_addr=Projection._addr

    def __init__(self,rpc):
        self.rpc=BudgetedRPC(rpc);self.chain=31337;self.accounting_version=7
        self.contracts={role:SimpleNamespace(address=target) for role,target in
                        zip(('nft','vault','royalties','rewards'),MODULES)}


@contextmanager
def request(rpc=None,budget=None):
    rpc=rpc or FixtureRPC();p=View(rpc);budget=budget or Budget()
    with request_scope(budget),cache.scope(p):yield p,rpc,budget


class WalletSummaryBatchTests(unittest.TestCase):
    def test_new_artifact_and_all_resource_caps_are_explicit_and_separate(self):
        creation=batch._creation();artifact=json.loads((ROOT/batch.FILES[1]).read_bytes())
        self.assertEqual(hashlib.sha256(creation).hexdigest(),batch.CREATION_SHA256)
        self.assertEqual(hashlib.sha256((ROOT/batch.FILES[1]).read_bytes()).hexdigest(),batch.ARTIFACT_SHA256)
        self.assertEqual([item['type'] for item in artifact['abi']],['constructor'])
        self.assertEqual([item['type'] for item in artifact['abi'][0]['inputs']],['address[4]','uint256[]'])
        self.assertFalse(artifact['normal_F6_graph_changed']);self.assertFalse(artifact['deployment_authorized'])
        self.assertEqual((batch.MAX_IDS,batch.ACCOUNTS_PER_BATCH,batch.CALL_GAS),(15,3,24000000))
        self.assertEqual((batch.PLAIN_GAS,batch.VALUE_GAS,batch.LP_GAS,batch.ROYALTY_GAS),(50000,1000000,500000,1000000))
        self.assertEqual(3*(7*batch.PLAIN_GAS+batch.VALUE_GAS+batch.LP_GAS+batch.ROYALTY_GAS),8550000)
        self.assertEqual(128+3*10*96,3008);self.assertLess(len(creation),batch.MAX_INITCODE_BYTES)
        self.assertEqual(hashlib.sha256((ROOT/'frontend_api/read_batch/WalletReadBatch.sol').read_bytes()).hexdigest(),
                         '7230cfb3f72c818a0cb8f2289c19b7924d6b05222df4d5cf09ee6946c6b56700')
        self.assertEqual(hashlib.sha256((ROOT/'frontend_api/read_batch/WalletReadBatch.json').read_bytes()).hexdigest(),
                         'e528d6ae3ef71c435ad3a451c0918ce66a0d90ba4fabd7e4a16dcc769814908b')

    def test_new_all_ten_exact_getters_feed_ordinary_projection_decoders(self):
        with request()as(p,rpc,budget):
            self.assertEqual(batch.prefetch_accounts(p,BLOCK,(11,22)),1)
            for identifier in (11,22):
                for target,signature,args,width,values in rows(MODULES,(identifier,)):
                    actual=p._call(target,signature,*args,block=BLOCK,words=width)
                    self.assertEqual(tuple(int(v,16) for v in actual),values[:width])
                self.assertEqual(p._addr('nft','ownerOf(uint256)',identifier,block=BLOCK),OWNER)
            self.assertEqual(len(rpc.calls),1);self.assertEqual(budget.calls,1023)

    def test_new_fifteen_accounts_and_last_tail_split_without_extra_prefetch(self):
        with request()as(p,rpc,budget):
            self.assertEqual(batch.prefetch_accounts(p,BLOCK,tuple(range(1,16))),5)
            self.assertEqual(batch.prefetch_accounts(p,BLOCK,tuple(range(1,16))),0)
            self.assertEqual(rpc.groups,[(1,2,3),(4,5,6),(7,8,9),(10,11,12),(13,14,15)])
            self.assertEqual(p._uint('vault','sharesOf(uint256)',15,block=BLOCK),150)
            self.assertEqual(batch.prefetch_accounts(p,BLOCK,(999,1000)),1)
            self.assertEqual(p._uint('nft','tokenAtOrdinal(uint256)',1007,block=BLOCK),1000)
            self.assertEqual(budget.calls,1018)

    def test_new_every_failed_getter_is_remembered_without_retry_or_cross_metric_zero(self):
        for target,signature,args,width,_ in rows(MODULES,(11,)):
            rpc=FixtureRPC();rpc.failed.add((target,signature,args))
            with request(rpc)as(p,_,budget):
                batch.prefetch_accounts(p,BLOCK,(11,))
                for _ in range(2):
                    with self.assertRaisesRegex(RpcError,'batch getter failed'):
                        p._call(target,signature,*args,block=BLOCK,words=width)
                self.assertEqual(batch.prefetch_accounts(p,BLOCK,(11,)),0)
                self.assertEqual(len(rpc.calls),1);self.assertEqual(budget.calls,1023)
                if signature!='sharesOf(uint256)':
                    self.assertEqual(p._uint('vault','sharesOf(uint256)',11,block=BLOCK),110)
                if signature=='mintOrdinalOf(uint256)':
                    self.assertEqual(cache.cached(p,BLOCK,MODULES[0],batch._data('tokenAtOrdinal(uint256)',18)),(False,None))

    def test_new_malformed_envelopes_statuses_or_last_getter_commit_no_partial_answers(self):
        mutations=[lambda r:b'\0'*32+r[32:],lambda r:r[:32]+word(1)+r[64:],
                   lambda r:r[:64]+b'\0'*32+r[96:],lambda r:r[:96]+word(99)+r[128:],
                   lambda r:r[:-1],lambda r:r+b'\0',
                   lambda r:r[:128]+word(3)+r[160:],
                   lambda r:r[:128]+word(0)+word(1)+r[192:],
                   lambda r:r[:192]+word(1)+r[224:]]
        for mutation in mutations:
            rpc=FixtureRPC();rpc.corrupt=mutation
            with request(rpc)as(p,_,budget):
                with self.assertRaises(ProjectionError):batch.prefetch_accounts(p,BLOCK,(11,))
                self.assertEqual(cache.cached(p,BLOCK,MODULES[1],batch._data('sharesOf(uint256)',11)),(False,None))
                self.assertEqual(budget.calls,1023)
        rpc=FixtureRPC();rpc.malformed.add((MODULES[2],'claimable(uint256,address)',(11,ETH)))
        with request(rpc)as(p,_,_):
            with self.assertRaisesRegex(ProjectionError,'ABI'):batch.prefetch_accounts(p,BLOCK,(11,))
            self.assertEqual(cache.cached(p,BLOCK,MODULES[0],batch._data('ownerOf(uint256)',11)),(False,None))

    def test_new_failed_ordinal_forbids_fabricated_dependent_row(self):
        rpc=FixtureRPC();rpc.failed.add((MODULES[0],'mintOrdinalOf(uint256)',(11,)))
        rpc.corrupt=lambda r:r[:320]+word(1)+r[352:]
        with request(rpc)as(p,_,_):
            with self.assertRaisesRegex(ProjectionError,'dependent'):batch.prefetch_accounts(p,BLOCK,(11,))
            self.assertEqual(cache.cached(p,BLOCK,MODULES[0],batch._data('ownerOf(uint256)',11)),(False,None))

    def test_new_inconsistent_or_noncanonical_ordinary_values_still_refuse(self):
        rpc=FixtureRPC();rpc.values[MODULES[0],'ownerOf(uint256)',(11,)]=(1<<200,0)
        with request(rpc)as(p,_,_):
            batch.prefetch_accounts(p,BLOCK,(11,))
            with self.assertRaisesRegex(ProjectionError,'address'):p._addr('nft','ownerOf(uint256)',11,block=BLOCK)
        rpc=FixtureRPC();rpc.values[MODULES[0],'currentLPValue(uint256)',(11,)]=(2,11000)
        with request(rpc)as(p,_,_):
            batch.prefetch_accounts(p,BLOCK,(11,))
            with self.assertRaisesRegex(ProjectionError,'boolean'):_bool(p._call(MODULES[0],'currentLPValue(uint256)',11,block=BLOCK,words=2)[0])
        with request()as(p,_,_):
            cache.prefetch(p,BLOCK,[(MODULES[0],batch._data('ownerOf(uint256)',11),'0x'+f'{42:064x}')])
            with self.assertRaisesRegex(ProjectionError,'Conflicting'):batch.prefetch_accounts(p,BLOCK,(11,))

    def test_new_inputs_fail_before_rpc_and_scope_or_total_budget_is_never_replaced(self):
        with request()as(p,rpc,budget):
            for ids in ((),(0,),(True,),(2,1),(1,1),(1<<256,),tuple(range(1,17))):
                with self.assertRaises(ValueError):batch.prefetch_accounts(p,BLOCK,ids)
            for block in ({'blockHash':BLOCK['blockHash'],'requireCanonical':False},{'blockHash':'latest','requireCanonical':True}):
                with self.assertRaises(ValueError):batch.prefetch_accounts(p,block,(1,))
            self.assertEqual(rpc.calls,[]);self.assertEqual(budget.calls,1024)
        p=View(FixtureRPC())
        with self.assertRaises(RuntimeError):batch.prefetch_accounts(p,BLOCK,(1,))
        with request(budget=Budget(calls=1))as(p,rpc,budget):
            with self.assertRaisesRegex(WorkLimit,'rpc_budget'):batch.prefetch_accounts(p,BLOCK,(1,2,3,4))
            self.assertEqual(len(rpc.calls),1)

    def test_new_account_groups_release_success_and_failure_entries_under_one_budget(self):
        rpc=FixtureRPC();rpc.failed.add((MODULES[3],'claimable(uint256,address)',(16,ETH)))
        with request(rpc)as(p,_,budget):
            baseline=cache._current.get().retained_bytes
            for ids in (tuple(range(1,16)),(16,17)):
                with cache.completed_account_group(p):
                    batch.prefetch_accounts(p,BLOCK,ids)
                    self.assertGreater(cache._current.get().retained_bytes,baseline)
                    for identifier in ids:
                        self.assertEqual(p._uint('vault','sharesOf(uint256)',identifier,block=BLOCK),identifier*10)
                self.assertEqual(cache._current.get().retained_bytes,baseline)
            self.assertEqual(len(rpc.calls),6);self.assertEqual(budget.calls,1018)


if __name__=='__main__':unittest.main()
