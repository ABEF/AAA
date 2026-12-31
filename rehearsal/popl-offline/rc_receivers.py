"""Gas-sensitive holder calls on the already allocated RC1 branch. Offline private fixture only."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import read, runner, labels, sha, need, GRAPH, ROLES, ROOT
from rc_nonce import STATE

READY = '2cd17c121ce0730057b202bbb5abc27e2e18233daa41b1071a4ccefae771c8ec'
TEMPLATE = 'a51d0b1f8924b89c8270da7220b38ee35936a92756cc7ce866bdb927236575e9'
VAULT = 'fe3eea8c4aa2245e732498d248d6eee7fa1325a965096a8b89d384cc17157596'
BASE = '684612f7e8102704fd3f55978acd439bc848e8481ffd0db18ca562b7ea97e701'
ROLES_USED = {'access':'access','nft':'nft','policy':'protocol_policy','migration':'migration',
              'vault':'vault','rewards':'rewards','zzz':'zzz','royalties':'royalty_rewards'}


def template(roles, stamp):
    original = read(HERE.parent/'popl-integrity/wrapper_exit.sol.inc',TEMPLATE).decode('ascii')
    header = original[:original.index('    address constant WALLET')]
    header = header.replace('interface Vm {','''interface Vm {
    function snapshotState() external returns(uint256);
    function revertToState(uint256) external returns(bool);''')
    header = header.replace('interface Read {','''interface Read {
    function paused() external view returns(bool);
    function gasPolicy() external view returns(uint32,uint32,uint32,uint64);
    function setGasPolicy(uint32,uint32,uint32,bytes32) external;''')
    constants = [f'Read constant {n}=Read(address(uint160(0x00{roles[k][2:]})));'
                 for n,k in ROLES_USED.items()]
    header = header.replace('ROLES_PLACEHOLDER','\n    '.join(constants))
    helpers = original[original.index('contract ExitWrapperTest'):original.index('    function _records')]
    return header + RECEIVERS + helpers + CASE.replace('TIME_ANCHOR',str(stamp))


RECEIVERS = """
    address constant CONTROLLER=address(0x7003f0);
    address constant RECIPIENT=address(0x7003f1);
    address constant NEW_HOLDER=address(0x7003f2);
}
contract ClaimWallet is Fixture {
    function fallbackClaim(uint256 id) external {
        require(msg.sender==CONTROLLER);
        migration.claimPrincipal(id,RECIPIENT);
    }
    function transfer(uint256 id) external {
        require(msg.sender==CONTROLLER);
        nft.transferFrom(address(this),NEW_HOLDER,id);
    }
}
contract Expensive is ClaimWallet {
    uint256[14] public journal;
    receive() external payable {
        for(uint256 i;i<14;i++)journal[i]=msg.value;
    }
}
contract Refusing is ClaimWallet {
    receive() external payable {revert("recipient refuses");}
}
contract ReceiptWallet is Fixture {
    bool public recorded;
    receive() external payable {
        require(msg.sender==address(migration) && !recorded);
        uint256 id=nft.tokenAtOrdinal(30);
        (uint256 e,uint256 z,,bool paid)=migration.principalOf(id);
        require(paid && e==msg.value && zzz.balanceOf(address(this))==z);
        require(nft.ownerOf(id)==address(this) && vault.sharesOf(id)>0);
        recorded=true;
    }
}
contract Lean {receive() external payable {}}
"""

CASE = """
    function account(uint256 ix) private pure returns(address){
        return address(uint160(0x700100+ix));
    }
    function configure(uint32 gasAmount) private {
        (uint32 p,uint32 source,uint32 royalty,uint64 rev)=policy.gasPolicy();
        require(p==180000 && source==500000 && royalty==1000000,"original policy");
        bytes32 review=keccak256(abi.encode("synthetic stipend only",gasAmount,rev));
        bytes memory data=abi.encodeCall(Read.setGasPolicy,(gasAmount,source,royalty,review));
        (bool ok,)=address(policy).call(data);
        require(!ok,"operator only");
        vm.prank(access.governance());
        policy.setGasPolicy(gasAmount,source,royalty,review);
        (uint32 next,uint32 s,uint32 r,uint64 revision)=policy.gasPolicy();
        require(next==gasAmount && source==s && royalty==r && revision==rev+1,"policy drift");
    }
    function _check(uint256 id,address receiver,bool paid) private view {
        (uint256 e,uint256 z,bool allocated,bool done)=migration.principalOf(id);
        require(allocated && done==paid && e*z>0,"flags");
        (uint256 c,uint256 d)=migration.claimablePrincipal(id);
        require(c==(paid?0:e) && d==(paid?0:z),"rights");
        require(receiver.balance==(paid?e:0) && zzz.balanceOf(receiver)==(paid?z:0),"amounts");
    }
    function _run(uint256[] memory ids,uint256 expected,string memory label) private {
        address gov=access.governance();
        vm.recordLogs();
        vm.prank(gov);
        uint256 start=gasleft();
        uint256 n=migration.distributePrincipal{gas:24000000}(ids);
        uint256 elapsed=start-gasleft();
        require(n==expected && elapsed*125<=24000000*100,"count or budget");
        emit log_named_uint(label,elapsed);
    }
    function _one(uint256 id) private pure returns(uint256[] memory ids){
        ids=new uint256[](1);
        ids[0]=id;
    }
    function _events(uint256[] memory ids,uint256 limit,uint256 from,uint256 to) private {
        Vm.Log[] memory logs=vm.getRecordedLogs();
        uint256 n;
        for(uint256 i;i<logs.length;i++){
            if(logs[i].emitter!=address(migration))continue;
            address owner=nft.ownerOf(ids[n]);
            _payment(ids[n],owner,owner,n<from || n>=to,logs[i]);
            ++n;
        }
        require(n==limit,"event count");
    }
    function _defaults(uint256[] memory ids) private {
        _run(ids,2,"default mixed");
        _events(ids,32,29,31);
        for(uint256 i;i<32;i++){
            _check(ids[i],account(i),i==29 || i==30);
            if(i<29)require(Expensive(payable(account(i))).journal(0)==0,"partial writes");
        }
        require(ReceiptWallet(payable(account(29))).recorded(),"callback");
        uint256[] memory first=_one(ids[0]);
        _run(first,0,"single retry");
        _events(first,1,1,1);
        _check(ids[0],account(0),false);
    }
    function _larger(uint256[] memory ids) private {
        configure(500000);
        uint256[] memory retry=new uint256[](30);
        for(uint256 i;i<29;i++)retry[i]=ids[i];
        retry[29]=ids[31];
        _run(retry,29,"temporary stipend");
        _events(retry,30,0,29);
        for(uint256 i;i<32;i++){
            _check(ids[i],account(i),i!=31);
            if(i<29)require(Expensive(payable(account(i))).journal(13)==account(i).balance,"incomplete callback");
        }
        vm.prank(CONTROLLER);
        ClaimWallet(account(31)).fallbackClaim(ids[31]);
        _check(ids[31],RECIPIENT,true);
        _run(ids,0,"replay");
        _events(ids,0,0,0);
        emit log_named_bytes32("stipend ledger",_ledger());
    }
    function _unchanged(uint256[] memory ids) private {
        vm.prank(CONTROLLER);
        ClaimWallet(account(0)).fallbackClaim(ids[0]);
        _check(ids[0],RECIPIENT,true);
        vm.prank(CONTROLLER);
        ClaimWallet(account(1)).transfer(ids[1]);
        require(nft.ownerOf(ids[1])==NEW_HOLDER,"transfer");
        vm.prank(CONTROLLER);
        (bool ok,)=account(1).call(abi.encodeCall(ClaimWallet.fallbackClaim,(ids[1])));
        require(!ok,"old owner");
        uint256[] memory one=_one(ids[1]);
        _run(one,1,"new holder");
        _events(one,1,0,1);
        _check(ids[1],NEW_HOLDER,true);
        for(uint256 i=2;i<32;i++)_check(ids[i],account(i),i==29 || i==30);
        emit log_named_bytes32("default ledger",_ledger());
    }
    event log_named_bytes32(string key,bytes32 value);
    function testMaximum() public {
        vm.chainId(4663);
        vm.warp(TIME_ANCHOR);
        vm.loadAllocs("private-genesis.json");
        require(access.paused() && migration.exitPhase()==3 && migration.exitMintedCount()==1000,"ready");
        require(policy.payoutGas()==180000 && migration.currentZZZ()==address(zzz) && royalties.assetCount()==65,"profile");
        uint256[] memory ids=new uint256[](32);
        for(uint256 i;i<32;i++){
            ids[i]=nft.tokenAtOrdinal(i+1);
            address a=account(i);
            require(a.code.length==0 && a.balance==0 && zzz.balanceOf(a)==0,"fresh receiver");
            vm.etch(a,i<29 ? type(Expensive).runtimeCode : i==29 ? type(ReceiptWallet).runtimeCode :
                i==30 ? type(Lean).runtimeCode : type(Refusing).runtimeCode);
            address holder=nft.ownerOf(ids[i]);
            vm.prank(holder);
            nft.transferFrom(holder,a,ids[i]);
            require(nft.ownerOf(ids[i])==a,"initial ownership");
        }
        bytes32 rights=_rights(ids);
        emit log_named_bytes32("rights",rights);
        emit log_named_bytes32("before",_ledger());
        _defaults(ids);
        bytes32 deferredLedger=_ledger();
        emit log_named_bytes32("default mixed ledger",deferredLedger);
        uint256 snap=vm.snapshotState();
        _larger(ids);
        require(_rights(ids)==rights && access.paused(),"stipend changed rewards or pause");
        require(vm.revertToState(snap) && _ledger()==deferredLedger && policy.payoutGas()==180000,"isolated policy");
        _unchanged(ids);
        require(_rights(ids)==rights && access.paused() && policy.payoutGas()==180000,"default changed rewards");
    }
}
"""


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    roles=json.loads(read(a.roles,ROLES))[0]
    state=json.loads(read(a.ready,READY))
    reference=json.loads(read(a.peers,STATE))
    all_roles=json.loads(read(ROOT/'release/vault-rc1/graph.json',GRAPH))['instances']
    need(len(all_roles)==39,'role coverage')
    def code(g,k):
        return g['alloc'][roles[k]]['code']
    need([k for k in all_roles if code(state,k)!=code(reference,k)]==['vault'],'binding change')
    test=template(roles,int(state['timestamp'],16))
    a.output.mkdir(exist_ok=False)
    observed={}
    for name,pin in [('reference',BASE),('candidate',VAULT)]:
        if name=='candidate':
            state['alloc'][roles['vault']]['code']=code(reference,'vault')
        need(sha(bytes.fromhex(code(state,'vault')[2:]))==pin,'wrong runtime')
        seed=json.dumps(state,sort_keys=True,separators=(',',':')).encode('ascii')
        log=runner(a,name,seed,test)
        observed[name]=dict(seed=sha(seed),receipt=sha(log.encode('ascii')),values=labels(log))
    left,right=[r['values'] for r in observed.values()]
    amounts=('default mixed','single retry','temporary stipend','replay','new holder')
    digests=('rights','before','default mixed ledger','stipend ledger','default ledger')
    need(left.keys()==right.keys()==set((*amounts,*digests)) and all(left[k]==right[k] for k in digests)
         and all(0<int(x[k])<=19200000 for x in (left,right) for k in amounts),'paired outcome')
    result=dict(harness=sha(test.encode('ascii')),source=sha(Path(__file__).read_bytes()),ready=READY,
                graph=GRAPH,roles=ROLES,rc1_peers=STATE,rc1_bound_vault=VAULT,template=TEMPLATE,
                operating_paused=True,observed=observed,first_batch=dict(selected=32,paid=2,deferred=30,
                costly=29,refusing=1),separate_stipend_branch=dict(payout_gas=500000,paid=29,
                deferred=1,owner_fallback=1),default_branch=dict(payout_gas=180000,owner_fallback=1,
                transferred_owner_paid=1,remaining_selected=28),scope='Offline fixture. Isolated gasleft deltas only.',
                deployment=False,sealing=False,submitted_transactions=0,production_approved=False)
    with (a.output/'result.json').open('x',encoding='ascii') as f:
        json.dump(result,f,indent=2,sort_keys=True)
    print('RC1 gas-sensitive receiver verification complete')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ('fixture','ready','roles','peers','forge','solc','output'):
        parser.add_argument('--'+arg,type=Path,required=True)
    main(parser.parse_args())
