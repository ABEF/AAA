"""Exercise the V12 royalty reader with STATICCALL returns from the captured RC1 graph."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(HERE)]
from rc_handoff import ROLES, read, need, runner, sha
from zzz_ops import royalty_backing as book
from zzz_ops.abi import keccak256

SEED = '97b86c679521ca88a28d020366a17902e060ff2c2a2204f3250bac6f5fc0ef03'
TIME = 1796866085
CONFIG = {
    'access': ('isSealed()', 'canonicalState()', 'bootstrap()', 'module(bytes32)',
               'paused()', 'preparationActive()', 'lpExitStarted()'),
    'nft': ('access()', 'royaltyRewards()', 'MINT_ARTWORK_PROFILE()',
            'royaltyInfo(uint256,uint256)', 'mintedCount()'),
    'royalties': ('canonicalController()', 'nft()', 'ROYALTY_SETTLEMENT_VERSION()',
                  'ROYALTY_ALLOCATION_VERSION()', 'ROYALTY_RECOVERY_VERSION()', 'ACTIVATION_WINDOW()',
                  'assetCount()', 'assetCapacity()', 'activationCount()', 'totalWeight()',
                  'mintEnd()', 'mintEndRevision()', 'royaltiesOpenAt()', 'royaltiesOpen()'),
}
CURRENCY = ('isAsset', 'liabilities', 'orphaned', 'openingPool', 'accounted',
            'eligibleCount', 'eligibleWeight', 'effectiveEligibleCount', 'allocationCursor')
SOL = """// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
interface Vm {
    function chainId(uint256) external;
    function loadAllocs(string calldata) external;
    function warp(uint256) external;
    function deal(address,uint256) external;
    function prank(address) external;
}
interface Lab {
    function governance() external view returns(address);
    function mint(address,uint256) external;
    function failFor(address) external;
    function assets(uint256) external view returns(address);
}
contract Captured {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_bytes(string name,bytes value);
    BINDINGS
    function readOne(address target,bytes memory input) private view returns(bytes memory) {
        (bool ok,bytes memory out)=target.staticcall{gas:1000000}(input);
        require(ok,"read refused");
        return out;
    }
    function currency(uint256 index) private {
        bytes memory raw=readOne(royalties,abi.encodeWithSignature("assets(uint256)",index));
        address token=abi.decode(raw,(address));
        ASSET_READS
        if(index==0) raw=bytes.concat(raw,abi.encode(royalties.balance));
        else raw=bytes.concat(raw,readOne(token,abi.encodeWithSignature("balanceOf(address)",royalties)));
        if(index==18) {
            (bool ok,)=royalties.staticcall{gas:1000000}(abi.encodeWithSignature("pending(address)",token));
            require(!ok,"expected one failed ledger read");
        } else {
            raw=bytes.concat(raw,readOne(royalties,abi.encodeWithSignature("pending(address)",token)));
        }
        emit log_named_bytes("row",raw);
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(STAMP);
        require(vault.codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        address who=Lab(access).governance();
        Lab early=Lab(Lab(royalties).assets(1));
        Lab fault=Lab(Lab(royalties).assets(18));
        vm.deal(royalties,royalties.balance+19);
        vm.prank(who);
        early.mint(royalties,37);
        vm.prank(who);
        fault.failFor(royalties);
        bytes memory header;
        HEAD_READS
        emit log_named_bytes("header",header);
        for(uint256 i; i<65; ++i) currency(i);
    }
}
"""


def key(sig, *args):
    return '0x'+keccak256(sig.encode()).hex()[:8]+''.join(format(n,'064x') for n in args)


def calls(roles):
    for k, methods in CONFIG.items():
        for sig in methods:
            args = ()
            if sig == 'module(bytes32)':
                args = (int.from_bytes(keccak256(b'ZZZNFT'),'big'),)
            if sig.startswith('royaltyInfo'):
                args = (0,19999)
            yield k, key(sig,*args), 2 if sig.startswith('royaltyInfo') else 1


def harness(roles):
    binds = [f'address constant {k}=address(uint160(0x00{roles[k][2:]}));' for k in (*CONFIG,'vault')]
    header = [f'header=bytes.concat(header,readOne({k},hex"{data[2:]}"));' for k,data,_ in calls(roles)]
    asset = [f'raw=bytes.concat(raw,readOne(royalties,abi.encodeWithSignature("{field}(address)",token)));'
             for field in CURRENCY]
    return (SOL.replace('BINDINGS','\n    '.join(binds)).replace('STAMP',str(TIME))
            .replace('HEAD_READS','\n        '.join(header)).replace('ASSET_READS','\n        '.join(asset)))


def words(row):
    need(len(row)%64==0,'word alignment')
    return ['0x'+row[i:i+64] for i in range(0,len(row),64)]


class Replay:
    """Only envelopes and headers are synthetic. Exact observed getters are mandatory."""
    def __init__(self, roles, state, log):
        self.target = roles['royalties']
        self.state = state
        self.answers = {}
        self.used = set()
        self.requests = 0
        self.missing = 0
        header, = re.findall(r'^  header: 0x([a-f0-9]+)$',log,re.M)
        raw = words(header)
        for k,data,n in calls(roles):
            self.answers[roles[k],data] = '0x'+''.join(x[2:] for x in raw[:n])
            raw = raw[n:]
        rows = re.findall(r'^  row: 0x([a-f0-9]+)$',log,re.M)
        need(not raw and len(rows)==65,'header and asset coverage')
        self.tokens = []
        for i,row in enumerate(rows):
            fields = words(row)
            need(len(fields)==(11 if i==18 else 12),'asset shape')
            token = '0x'+fields[0][-40:]
            need(token==(roles[f'currency_{i-1}'] if i else book.ZERO),'registry')
            self.tokens.append(token)
            self.answers[self.target,key('assets(uint256)',i)] = fields[0]
            for field,value in zip(CURRENCY,fields[1:10],strict=True):
                self.answers[self.target,key(field+'(address)',int(token,16))] = value
            if i:
                self.answers[token,key('balanceOf(address)',int(self.target,16))] = fields[10]
            else:
                self.balance = hex(int(fields[10],16))
            self.answers[self.target,key('pending(address)',int(token,16))] = None if i==18 else fields[11]

    def call(self, method, params):
        self.requests += 1
        if method=='eth_chainId':
            return 4663
        if method=='eth_getBlockByNumber':
            i = 104 if params[0]=='latest' else int(params[0],16)
            return dict(number=hex(i),timestamp=hex(TIME+i-100),hash='0x'+format(i+1,'064x'))
        tx,sel = params
        need(sel==dict(blockHash='0x'+format(101,'064x'),requireCanonical=True),'pinned')
        if method=='eth_getBalance':
            need(tx==self.target,'balance target')
            return self.balance
        if method=='eth_getCode':
            return self.state[tx]['code']
        need(method=='eth_call' and int(tx['gas'],16)==1000000,'only bounded getters')
        slot = tx['to'],tx['data']
        self.used.add(slot)
        value = self.answers[slot]
        if value is None:
            self.missing += 1
            raise book.RpcError('injected lab currency refusal')
        return value


def main(args):
    read(args.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(args.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(args.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(args.roles,ROLES))[0]
    state = json.loads(seed)['alloc']
    source = harness(roles)
    args.output.mkdir(exist_ok=False)
    log = runner(args,'backing',seed,source)
    replay = Replay(roles,state,log)
    def pin(who):
        return dict(address=who,runtime_hash='0x'+keccak256(bytes.fromhex(state[who]['code'][2:])).hex())
    cfg = dict(schema=1,chain_id=4663,genesis_hash='0x'+format(1,'064x'),minimum_confirmations=4,
               observed_block=dict(number=100,hash='0x'+format(101,'064x')),
               contracts={k:pin(roles[k]) for k in CONFIG},
               admitted_erc20=[pin(t) for t in replay.tokens[1:]],watch_erc20=[])
    pages, sizes = [], []
    for first in range(0,65,book.PAGE):
        before = replay.requests
        pages.append(book.page(replay,cfg,first=first))
        sizes.append(replay.requests-before)
    result = book.summarize(cfg,pages)
    rows = result['rows']
    need(replay.used==set(replay.answers) and replay.missing==1,'all captured reads')
    need(result['snapshot']['active']==999 and result['snapshot']['minted']==1000,'population')
    need(int(rows[0]['pending'])>=19 and int(rows[1]['pending'])>=37,'pending receipts')
    need('pending_unavailable' in rows[18]['attention'] and 'balance' in rows[18] and 'pending' not in rows[18],'fault')
    need(all(row.get('error') is None for i,row in enumerate(rows) if i!=18),'healthy peers')
    report = dict(script=sha(Path(__file__).read_bytes()),roles=ROLES,state=SEED,
                  reader=sha(Path(book.__file__).read_bytes()),harness=sha(source.encode('ascii')),
                  receipt=sha((args.output/'backing/private-run.txt').read_bytes()),
                  distinct_calls=len(replay.used),active=999,minted=1000,assets=len(rows),calls_by_page=sizes,
                  attention=result['attention_indices'],pending_unavailable=18,eth_pending=rows[0]['pending'],
                  first_erc20_pending=rows[1]['pending'],scope='Isolated local STATICCALL results, code and ETH balance from the RC1 fixture. Synthetic headers and transport. No live token or receipt provenance, RPC or service qualification.',
                  submitted_transactions=0,deployment=False,sealing=False,production_approved=False)
    with (args.output/'result.json').open('x') as out:
        json.dump(report,out,sort_keys=True,indent=2)
    print('RC1 isolated royalty getter review passed.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('fixture','roles','forge','solc','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    main(parser.parse_args())
