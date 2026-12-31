"""Replay actual RC1 reserve getter bytes after two-sided fees and unrelated donations."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
from rc_handoff import ROLES, need, read, runner, sha
from rc_fees import SEED, SUPPORT, TRADE
from zzz_ops import lp_reserves as review
from zzz_ops.abi import keccak256

FEES = 'c4002420a7ad022a882882a7b5e9ba20cc37b203990d7642ca79b8d5ea866f2f'
GETTERS = {
    'access': 'isSealed canonicalState bootstrap paused preparationActive lpExitStarted',
    'nft': 'MINT_ARTWORK_PROFILE mintedCount', 'membership': 'totalEligible',
    'vault': 'ACCOUNTING_VERSION MAX_BUCKETS bucketCount',
    'migration': 'currentZZZ zzzCodeHash exitPhase remainingETH remainingZZZ',
    'buyback': 'zzz maxTradeUSD operatingTradeUSD', 'fees': 'FEE_INTAKE_VERSION',
    'rewards': 'LP_ALLOCATION_VERSION assetCount'
}

FINAL = """
        collect("second");
        require(principal()==orig,"positions");
        vm.prank(gov);
        Checks(address(access)).setPaused(true);
        // Force in two unrelated surpluses. Neither changes the debt books.
        Donor(address(vm)).deal(address(rewards),address(rewards).balance+23);
        vm.prank(TRADER);
        require(Donor(address(zzz)).transfer(address(fees),17),"donation");
        capture();
    }
    event log_named_bytes(string name,bytes value);
    function save(Read who,bytes memory data) private {
        (bool ok,bytes memory value)=address(who).staticcall{gas:1000000}(data);
        require(ok,"getter refused");
        emit log_named_bytes("answer",abi.encodePacked(address(who),uint8(data.length),data,value));
    }
    function capital(Read who) private {
        emit log_named_bytes("native",abi.encodePacked(address(who),address(who).balance));
        save(zzz,abi.encodeWithSignature("balanceOf(address)",address(who)));
    }
    function asset(address token) private {
        save(fees,abi.encodeWithSignature("dust(uint256,address)",bucket,token));
        save(fees,abi.encodeWithSignature("compoundBalance(uint256,address)",bucket,token));
        save(fees,abi.encodeWithSignature("accounted(address)",token));
        save(fees,abi.encodeWithSignature("buybackBalance(address)",token));
        save(vault,abi.encodeWithSignature("totalIdle(address)",token));
        save(rewards,abi.encodeWithSignature("isAsset(address)",token));
        save(rewards,abi.encodeWithSignature("directLiabilities(address)",token));
        save(rewards,abi.encodeWithSignature("liabilities(address)",token));
        save(rewards,abi.encodeWithSignature("orphaned(address)",token));
    }
    function capture() private {
        READS
        save(vault,abi.encodeWithSignature("bucketAt(uint256)",0));
        save(vault,abi.encodeWithSignature("group(uint256)",bucket));
        save(vault,abi.encodeWithSignature("bucketTotalShares(uint256)",bucket));
        save(rewards,abi.encodeWithSignature("assets(uint256)",0));
        save(rewards,abi.encodeWithSignature("assets(uint256)",1));
        save(rewards,abi.encodeWithSignature("allocationTree(uint256)",0));
        save(rewards,abi.encodeWithSignature("allocationTree(uint256)",bucket));
        asset(address(0));
        asset(address(zzz));
    }
}
interface Donor {
    function transfer(address,uint256) external returns(bool);
    function deal(address,uint256) external;
}
"""


def harness(roles, trading):
    trader, = re.findall(r'vm.prank\((address\(uint160\(0x00[0-9a-fA-F]{40}\)\))\);\s+actor.moveTo', trading)
    baseline = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    fees = read(HERE/'rc_fees.sol.inc',FEES).decode('ascii')
    target = fees[:fees.index('        vm.prank(gov);',fees.index('function testMaximum'))]+FINAL
    keys = {k:k for k in review.template()['contracts']}
    keys.update(positions='position_manager',liquidity='liquidity',royalty='royalty_rewards',
                stateView='state_view',actor='external_actor')
    constants = [f'Read constant {k}=Read(address(uint160(0x00{roles[v][2:]})));' for k,v in keys.items()]
    calls = [f'save({k},abi.encodeWithSignature("{fn}()"));' for k,v in GETTERS.items() for fn in v.split()]
    for key,name in review.MODULES.items():
        calls += [f'save(access,abi.encodeWithSignature("module(bytes32)",keccak256("{name}")));',
                  f'save({key},abi.encodeWithSignature("access()"));']
    calls.extend(f'capital({k});' for k in review.BOOKS)
    target = target.replace('ADDRESS_CONSTANTS','\n    '.join(constants)).replace('TRADER',trader)
    target = target.replace('READS','\n        '.join(calls))
    target = target.replace('INTERFACES',baseline[baseline.index('struct Key'):baseline.index('contract WalletCutover')])
    return target.replace('    BOOKS',baseline[baseline.index('    function funds'):baseline.index('    function ledger')])


def word(i):
    return '0x'+format(i,'064x')


class Replay:
    def __init__(self, state, log):
        self.values = {}
        self.state = state
        self.used = set()
        for kind, body in re.findall(r'^  (native|answer): 0x([a-f0-9]+)$',log,re.M):
            addr = '0x'+body[:40]
            if kind=='native':
                need(len(body)==104,'quantity')
                k,v = (addr,None),hex(int(body[40:],16))
            else:
                end = 42+2*int(body[40:42],16)
                k,v = (addr,'0x'+body[42:end]),'0x'+body[end:]
            need(k not in self.values,'duplicate')
            self.values[k] = v

    def call(self, method, params):
        if method=='eth_chainId':
            return '0x1237'
        if method=='eth_getBlockByNumber':
            i = 106 if params[0]=='latest' else int(params[0],16)
            return dict(number=hex(i),timestamp=hex(1796866085+i-100),hash=word(i+1))
        tx,sel = params
        need(sel==dict(blockHash=word(101),requireCanonical=True),'anchor')
        if method=='eth_getCode':
            return self.state[tx]['code']
        if method=='eth_getBalance':
            k = tx,None
        else:
            need(method=='eth_call' and int(tx['gas'],16)==1000000,'bounded')
            k = tx['to'],tx['data']
        self.used.add(k)
        return self.values[k]


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    state = json.loads(seed)['alloc']
    source = harness(roles,read(a.fixture/'test/Maximum.t.sol',TRADE).decode('ascii'))
    a.output.mkdir(exist_ok=False)
    log = runner(a,'books',seed,source)
    replay = Replay(state,log)
    cfg = review.template()
    cfg.update(chain_id=4663,genesis_hash=word(1),minimum_confirmations=6,observed_block=dict(number=100,hash=word(101)))
    for k in cfg['contracts']:
        addr = roles[k]
        pin = keccak256(bytes.fromhex(state[addr]['code'][2:])).hex()
        cfg['contracts'][k] = dict(address=addr,runtime_hash='0x'+pin)
    result = review.review(replay,cfg)
    need(replay.used==set(replay.values),'incomplete')
    need(result['status']['paused'] and result['collective']['weight']=='999','population')
    for asset,book,excess in [('ETH','rewards',23),('ZZZ','fees',17)]:
        row = result['currencies'][asset]
        need(row['attention']==[book+'_excess'] and int(row['balances'][book]['delta'])==excess,'surplus')
        need(int(row['holder_liabilities'])>0 and int(row['buyback_reserve'])>0,'unfunded')
    out = dict(script=sha(Path(__file__).read_bytes()), reader=sha(Path(review.__file__).read_bytes()),
               state=SEED,roles=ROLES,support=SUPPORT,fee=FEES,trader_fixture=TRADE,
               receipt=sha((a.output/'books/private-run.txt').read_bytes()),harness=sha(source.encode('ascii')),
               captured_reads=len(replay.used),active=999,positions=2,submitted_transactions=0,deployment=False,
               sealing=False,production_approved=False,scope='RC1 in-memory two-leg trading, harvest and two donations, synthetic headers and transport.',
               observed={k:dict(excess=v['attention'],liabilities=v['holder_liabilities'],burn=v['buyback_reserve'],
                                compound=v['buckets'][0]['compound'],dust=v['buckets'][0]['dust'])
                         for k,v in result['currencies'].items()})
    with (a.output/'result.json').open('x') as out_file:
        json.dump(out,out_file,indent=2,sort_keys=True)
    print('Captured balances verified.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('fixture','roles','forge','solc','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    main(parser.parse_args())
