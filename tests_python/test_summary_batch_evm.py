"""NEW actual constructor STATICCALL checks on one disposable local node.

Only freshly compiled tiny fixture runtimes are installed there. No frozen F6,
existing Anvil state, signing, public chain or provider acceptance is inferred.
"""
import hashlib
import json
import os
import socket
import subprocess
import time
import unittest

from frontend_api import canonical_cache as cache
from frontend_api import summary_batch as batch
from frontend_api.service import ProjectionError
from tests_python.test_read_batch_evm import ANVIL,SOLC,WireRPC
from tests_python.test_summary_batch import ETH,OWNER,View
from zzz_ops.abi import keccak256
from zzz_ops.errors import RpcError
from zzz_ops.work_budget import request_scope

SOURCE='''// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
contract PlainAndNFT {
 function plain() private view {require(gasleft()>48000 && gasleft()<50000);}
 function ownerOf(uint256) external view returns(address){plain();return address(99);}
 function mintOrdinalOf(uint256 id) external view returns(uint256){plain();return id+7;}
 function tokenAtOrdinal(uint256 ordinal) external view returns(uint256){plain();return ordinal-7;}
 function sharesOf(uint256 id) external view returns(uint256){plain();return id*10;}
 function nftBucket(uint256) external view returns(uint256){plain();return 1;}
 function nftStatus(uint256) external view returns(uint256){plain();return 1;}
 function currentLPValue(uint256 id) external view returns(bool,uint256){require(gasleft()>998000 && gasleft()<1000000);return(true,id*1000);}
}
contract Royalty {
 function weightOf(uint256 id) external view returns(uint256){require(gasleft()>48000 && gasleft()<50000);return id%3+1;}
 function claimable(uint256 id,address asset) external view returns(uint256){require(asset==address(0) && gasleft()>998000 && gasleft()<1000000);return id*31;}
}
contract Rewards {
 function claimable(uint256 id,address asset) external view returns(uint256){require(asset==address(0) && gasleft()>498000 && gasleft()<500000);return id*20;}
}
contract Writing {fallback() external {assembly{sstore(0,1)}}}
contract Oversized {fallback() external {assembly{return(0,65536)}}}
contract ConstructorProbe {
 function creation(bytes calldata code) external payable returns(bool) {
  bytes memory init=code;address target;
  assembly("memory-safe"){target:=create(callvalue(),add(init,32),mload(init))}
  return target!=address(0);
 }
}
'''


class WalletSummaryBatchEVMTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SOLC.is_file()or not ANVIL.is_file():raise unittest.SkipTest('Pinned local compiler/Anvil unavailable')
        assert hashlib.sha256(SOLC.read_bytes()).hexdigest()=='537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
        assert hashlib.sha256(ANVIL.read_bytes()).hexdigest()=='d438383b871c726407ecc5829279bea44ceac63a712be9e010813ca0a15434b6'
        request={'language':'Solidity','sources':{'SummaryFixture.sol':{'content':SOURCE}},
            'settings':{'optimizer':{'enabled':True,'runs':1,'details':{'yul':False}},'viaIR':True,
                'evmVersion':'cancun','outputSelection':{'*':{'*':['evm.deployedBytecode.object']}}}}
        result=subprocess.run([str(SOLC),'--standard-json'],input=json.dumps(request).encode(),
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=30)
        compiled=json.loads(result.stdout);assert not any(e['severity']=='error'for e in compiled.get('errors',[]))
        cls.code={name:'0x'+v['evm']['deployedBytecode']['object']for name,v in compiled['contracts']['SummaryFixture.sol'].items()}
        with socket.socket()as listener:listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
        assert port!=8902
        cls.chain=(1<<48)|int.from_bytes(os.urandom(6),'big')
        cls.process=subprocess.Popen([str(ANVIL),'--host','127.0.0.1','--port',str(port),'--chain-id',str(cls.chain),
            '--gas-limit','30000000','--silent'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        cls.addClassCleanup(cls.stop);cls.wire=WireRPC('http://127.0.0.1:'+str(port),cls.process)
        end=time.monotonic()+10
        while True:
            if cls.process.poll()is not None:raise AssertionError('Owned new summary node stopped')
            try:
                if cls.wire.call('eth_chainId',[])==hex(cls.chain):break
            except(OSError,RpcError):pass
            if time.monotonic()>=end:raise AssertionError('Owned new summary node readiness expired')
            time.sleep(.05)
        cls.genesis=cls.wire.call('eth_getBlockByNumber',['0x0',False])['hash']
        cls.funded=cls.wire.call('eth_accounts',[])[0]
        assert int(cls.wire.call('eth_getBalance',[cls.funded,'latest']),16)>1
        cls.modules=tuple(cls.install(name,i)for i,name in enumerate(('PlainAndNFT','PlainAndNFT','Royalty','Rewards')))
        cls.writing=cls.install('Writing',4);cls.oversized=cls.install('Oversized',5)
        cls.probe=cls.install('ConstructorProbe',6)

    @classmethod
    def stop(cls):
        if cls.process.poll()is None:cls.process.terminate()
        try:cls.process.communicate(timeout=5)
        except subprocess.TimeoutExpired:cls.process.kill();cls.process.communicate(timeout=5)

    @classmethod
    def owned(cls):
        assert cls.process.poll()is None and cls.wire.call('eth_chainId',[])==hex(cls.chain)
        assert cls.wire.call('eth_getBlockByNumber',['0x0',False])['hash']==cls.genesis
        assert cls.wire.call('eth_blockNumber',[])=='0x0'
        assert cls.wire.call('eth_getTransactionCount',[ETH,'latest'])=='0x0'

    @classmethod
    def install(cls,name,index):
        cls.owned();target='0x'+f'{(cls.chain<<16)+index+1:040x}'
        assert cls.wire.call('eth_getCode',[target,'latest'])=='0x'
        cls.wire.call('anvil_setCode',[target,cls.code[name]])
        assert cls.wire.call('eth_getCode',[target,'latest'])==cls.code[name]
        return target

    def view(self,modules=None):
        from types import SimpleNamespace
        self.owned();p=View(self.wire);p.chain=self.chain
        p.contracts={role:SimpleNamespace(address=target)for role,target in
                     zip(('nft','vault','royalties','rewards'),modules or self.modules)}
        return p,{'blockHash':self.genesis,'requireCanonical':True}

    def test_new_actual_all_ten_getters_and_child_gas_caps_are_correct_without_state(self):
        p,block=self.view();created='0x'+keccak256(bytes.fromhex('d694'+'00'*20+'80')).hex()[-40:]
        self.assertEqual(self.wire.call('eth_getCode',[created,'latest']),'0x')
        with request_scope(),cache.scope(p):
            self.assertEqual(batch.prefetch_accounts(p,block,(11,12,13)),1)
            for identifier in (11,12,13):
                self.assertEqual(p._addr('nft','ownerOf(uint256)',identifier,block=block),OWNER)
                for role,sig,arg,expected in (
                    ('nft','mintOrdinalOf(uint256)',identifier,identifier+7),
                    ('nft','tokenAtOrdinal(uint256)',identifier+7,identifier),
                    ('royalties','weightOf(uint256)',identifier,identifier%3+1),
                    ('vault','nftStatus(uint256)',identifier,1),('vault','nftBucket(uint256)',identifier,1),
                    ('vault','sharesOf(uint256)',identifier,identifier*10)):
                    self.assertEqual(p._uint(role,sig,arg,block=block),expected)
                self.assertEqual(tuple(int(v,16)for v in p._call(p.contracts['nft'].address,'currentLPValue(uint256)',identifier,block=block,words=2)),(1,identifier*1000))
                self.assertEqual(p._uint('rewards','claimable(uint256,address)',identifier,ETH,block=block),identifier*20)
                self.assertEqual(p._uint('royalties','claimable(uint256,address)',identifier,ETH,block=block),identifier*31)
            self.assertEqual(batch.prefetch_accounts(p,block,(11,12,13)),0)
        self.owned();self.assertEqual(self.wire.call('eth_getCode',[created,'latest']),'0x')

    def test_new_actual_static_write_and_oversized_return_fail_without_partial_or_mutable_result(self):
        modules=(*self.modules[:2],self.writing,self.modules[3]);p,block=self.view(modules)
        before=self.wire.call('eth_getStorageAt',[self.writing,'0x0','latest'])
        with request_scope(),cache.scope(p):
            batch.prefetch_accounts(p,block,(11,))
            with self.assertRaises(RpcError):p._uint('royalties','weightOf(uint256)',11,block=block)
            self.assertEqual(p._uint('vault','sharesOf(uint256)',11,block=block),110)
        self.assertEqual(self.wire.call('eth_getStorageAt',[self.writing,'0x0','latest']),before)
        p,block=self.view((*self.modules[:2],self.oversized,self.modules[3]))
        with request_scope(),cache.scope(p):
            with self.assertRaisesRegex(ProjectionError,'ABI'):batch.prefetch_accounts(p,block,(11,))
            self.assertEqual(cache.cached(p,block,self.modules[0],batch._data('ownerOf(uint256)',11)),(False,None))
        self.owned()

    def test_new_actual_constructor_refuses_bad_modules_ids_or_nonzero_value(self):
        self.owned();creation=batch._creation()
        before=self.wire.call('eth_getBalance',[self.funded,'latest'])
        def accepted(modules,ids,value):
            init=creation+batch._arguments(modules,ids)
            data=keccak256(b'creation(bytes)')[:4]+(32).to_bytes(32,'big')+len(init).to_bytes(32,'big')+init
            data+=b'\0'*(-len(init)%32)
            # CREATE inside an ordinary eth_call observes constructor refusal
            # as a typed false. Do not rely on provider-specific error handling
            # for a failing top-level contract-creation eth_call.
            return self.wire.call('eth_call',[{'to':self.probe,'from':self.funded,'value':hex(value),
                'gas':hex(batch.CALL_GAS),'data':'0x'+data.hex()},
                {'blockHash':self.genesis,'requireCanonical':True}])
        self.assertEqual(accepted(self.modules,(1,),0),'0x'+f'{1:064x}')
        for modules,ids,value in ((self.modules,(),0),(self.modules,(0,),0),(self.modules,(2,1),0),
            (self.modules,(1,1),0),(self.modules,(1,2,3,4),0),((ETH,*self.modules[1:]),(1,),0),
            ((self.modules[0],self.modules[0],*self.modules[2:]),(1,),0),(self.modules,(1,),1)):
            with self.subTest(ids=ids,value=value):self.assertEqual(accepted(modules,ids,value),'0x'+'0'*64)
        self.assertEqual(self.wire.call('eth_getBalance',[self.funded,'latest']),before)
        self.assertEqual(self.wire.call('eth_getTransactionCount',[self.probe,'latest']),'0x0')
        self.owned()


if __name__=='__main__':unittest.main()
