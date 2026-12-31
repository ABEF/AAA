"""Gas-sensitive reward recipient on pinned RC1 pre-notice state. Offline Foundry only."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from rc_handoff import HARNESS, read, need, labels, runner, sha
from rc_nonce import STATE

# Test-only runtime placed at an empty address. Only the test harness can forward
# selections to the NFT's immutable router. No live owner code is used.
OWNER = """
struct Entry { uint256 id; address asset; bool royalty; }
interface Router {
    function claimBatch(Entry[] calldata) external returns(uint256[] memory);
}
contract TestOwner {
    I nft;
    I rewards;
    I royalty;
    address driver;
    uint256 id;
    uint8 mode;
    uint256 public callbacks;
    uint256 public minimum;
    function bind(I collection,I fees,I sale,uint256 token) external {
        require(driver==address(0));
        driver=msg.sender; nft=collection; rewards=fees; royalty=sale; id=token;
    }
    function run(uint8 next, Entry[] calldata entries) external returns(uint256[] memory) {
        require(msg.sender==driver);
        mode=next;
        return Router(nft.claimRouter()).claimBatch(entries);
    }
    function move(address dest) external {
        require(msg.sender==driver);
        nft.transferFrom(address(this),dest,id);
    }
    receive() external payable {
        uint256 supplied=gasleft();
        bool lp=msg.sender==address(rewards);
        require((lp || msg.sender==address(royalty)) && msg.value!=0,"unexpected sender");
        if ((mode==1 && lp) || (mode==2 && !lp) || mode==4) {
            require(supplied>=2500000,"recipient gas demand");
        }
        if (mode==3 && lp) nft.transferFrom(address(this),driver,id);
        if (mode==4) {
            Entry[] memory row=new Entry[](1);
            row[0]=Entry(id,address(0),!lp);
            (bool ok,bytes memory err)=nft.claimRouter().call(abi.encodeCall(Router.claimBatch,(row)));
            require(!ok && keccak256(err)==keccak256(abi.encodeWithSignature("ReentrancyGuardReentrantCall()")),
                    "nested claim guard");
        }
        if (callbacks++==0 || supplied<minimum) minimum=supplied;
    }
}
"""

CHECKS = """
    TestOwner constant owner=TestOwner(payable(address(0x751111)));
    uint256 id;
    uint256 other;
    uint256 constant CLAIM_BOUND=10000000;
    function _rights(uint256 token) internal view returns(bytes32) {
        uint256 b=s.vault.nftBucket(token);
        Group memory g=s.vault.group(b);
        return keccak256(abi.encode(b,g,s.vault.sharesOf(token),s.vault.contributionUSD(token),
            s.vault.bucketTotalShares(b),s.liquidity.secondaryId(g.main),s.royalty.weightOf(token),
            s.royalty.activationOrdinal(token),s.nft.originalMintRecipient(token),s.nft.mintOrdinalOf(token)));
    }
    function _balance(address asset,address recipient) internal view returns(uint256) {
        return asset==address(0)?recipient.balance:I(asset).balanceOf(recipient);
    }
    function _entries(uint256 count) internal view returns(Entry[] memory e) {
        e=new Entry[](count);
        e[0]=Entry(id,ZZZ,false);
        e[1]=Entry(id,s.royalty.assets(64),true);
        e[2]=Entry(id,address(0),false);
        e[3]=Entry(id,address(0),true);
        for (uint256 i=4;i<count;++i) e[i]=Entry(id,s.royalty.assets(i-3),true);
    }
    function _cell(Entry memory e) internal view returns(I) {
        return e.royalty?s.royalty:s.rewards;
    }
    function _book(Entry[] memory e) internal view returns(bytes32 h) {
        h=keccak256(abi.encode(_rights(id),_rights(other),s.nft.ownerOf(id),owner.callbacks()));
        for(uint256 i;i<e.length;i++) {
            I x=_cell(e[i]);
            address a=e[i].asset;
            h=keccak256(abi.encode(h,x.claimable(id,a),x.claimable(other,a),x.liabilities(a),
                _balance(a,address(owner)),_balance(a,address(x))));
        }
    }
    function _deny(uint8 mode,uint256 limit,string memory sig) internal {
        Entry[] memory rows=_entries(4);
        bytes32 initial=_book(rows);
        (bool ok,bytes memory err)=address(owner).call{gas:limit}(abi.encodeCall(TestOwner.run,(mode,rows)));
        require(!ok && keccak256(err)==keccak256(abi.encodeWithSignature(sig)),sig);
        require(initial==_book(rows),"failed batch changed state");
    }
    function _collect(Entry[] memory rows,uint8 mode) internal {
        bytes32 stable=_rights(id);
        uint256 n=rows.length;
        uint256[] memory due=new uint256[](n);
        uint256[] memory debt=new uint256[](n);
        uint256[] memory unchanged=new uint256[](n);
        uint256[] memory balances=new uint256[](n);
        uint256 native;
        uint256 count=owner.callbacks();
        for(uint256 i;i<n;i++) {
            I x=_cell(rows[i]);
            address a=rows[i].asset;
            if(rows[i].royalty) s.royalty.sync(a);
            due[i]=x.claimable(id,a);
            unchanged[i]=x.claimable(other,a);
            debt[i]=x.liabilities(a);
            balances[i]=_balance(a,address(owner));
            require(due[i]>0 && _balance(a,address(x))==debt[i],"backing before");
            if(a==address(0)) native+=due[i];
        }
        uint256[] memory received=owner.run{gas:CLAIM_BOUND}(mode,rows);
        require(received.length==n && stable==_rights(id) && s.nft.ownerOf(id)==address(owner),"identity");
        for(uint256 i;i<n;i++) {
            I x=_cell(rows[i]);
            address a=rows[i].asset;
            require(received[i]==due[i] && x.claimable(id,a)==0 && x.claimable(other,a)==unchanged[i]
                && x.liabilities(a)==debt[i]-due[i] && _balance(a,address(x))==debt[i]-due[i],"ledger drift");
            require(_balance(a,address(owner))==balances[i]+(a==address(0)?native:due[i]),"wallet drift");
        }
        require(owner.callbacks()==count+(native==0?0:2),"callback count");
        if(n==32) {
            emit log_named_bytes32("ordered claim amounts",keccak256(abi.encode(received)));
            emit log_named_uint("minimum native callback gas",owner.minimum());
        }
    }
    function _exercise() internal {
        require(address(owner).code.length==0 && address(owner).balance==0,"occupied");
        require(address(s.vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,
                "unexpected Vault");
        vm.etch(address(owner),type(TestOwner).runtimeCode);
        id=s.nft.tokenAtOrdinal(2);
        other=s.nft.tokenAtOrdinal(1);
        owner.bind(s.nft,s.rewards,s.royalty,id);
        address from=s.nft.ownerOf(id);
        bytes32 beforeMove=_rights(id);
        vm.prank(from);
        s.nft.transferFrom(from,address(owner),id);
        require(s.nft.ownerOf(id)==address(owner) && _rights(id)==beforeMove,"move");
        s.royalty.sync(address(0));
        s.royalty.sync(s.royalty.assets(64));
        Entry[] memory rows=_entries(4);
        for (uint256 i;i<4;i++) require(_cell(rows[i]).claimable(id,rows[i].asset)>0,"claim cohort");
        _deny(1,2200000,"InvalidState()");
        _deny(2,2200000,"NativeTransferFailed()");
        _deny(3,CLAIM_BOUND,"Unauthorized()");
        uint256 fresh=vm.snapshotState();
        _collect(_entries(32),4);
        require(owner.minimum()>=2500000,"minimum");
        bytes32 paid=_book(rows);
        uint256[] memory again=owner.run{gas:CLAIM_BOUND}(4,rows);
        require(again.length==4 && paid==_book(rows),"repeat");
        for(uint256 i;i<4;i++) require(again[i]==0,"paid twice");
        require(vm.revertToState(fresh) && owner.callbacks()==0,"checkpoint");
        // Even while native receipts are refused, the selected token entries can settle.
        Entry[] memory tokens=new Entry[](2);
        tokens[0]=rows[0]; tokens[1]=rows[1];
        _collect(tokens,2);
        Entry[] memory eth=new Entry[](2);
        eth[0]=rows[2]; eth[1]=rows[3];
        uint256 x=s.rewards.claimable(id,address(0));
        uint256 y=s.royalty.claimable(id,address(0));
        uint256 a=address(s.rewards).balance;
        uint256 b=address(s.royalty).balance;
        uint256 c=from.balance;
        require(x>0 && y>0,"separation");
        owner.move(from);
        (bool ok,bytes memory err)=address(owner).call{gas:CLAIM_BOUND}(abi.encodeCall(TestOwner.run,(0,eth)));
        require(!ok && keccak256(err)==keccak256(abi.encodeWithSignature("Unauthorized()")),"former owner");
        Router router=Router(s.nft.claimRouter());
        vm.prank(from);
        uint256[] memory settled=router.claimBatch{gas:CLAIM_BOUND}(eth);
        require(settled.length==2 && settled[0]==x && settled[1]==y && from.balance==c+x+y &&
            s.rewards.liabilities(address(0))==a-x && address(s.rewards).balance==a-x &&
            s.royalty.liabilities(address(0))==b-y && address(s.royalty).balance==b-y &&
            s.nft.ownerOf(id)==from && _rights(id)==beforeMove,"new owner balances");
        for(uint256 i;i<4;i++) require(_cell(rows[i]).claimable(id,rows[i].asset)==0,"unsettled");
        emit log_named_uint("native LP units",x);
        emit log_named_uint("native royalty units",y);
    }
}
"""


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.state,STATE)
    template = read(a.fixture/'test/Maximum.t.sol',HARNESS).decode('ascii')
    header = template[:template.index('// Test harness fragment')]
    header = header.replace('interface I {','interface I {\n    function claimRouter() external view returns(address);')
    header = header.replace('interface Vm {','interface Vm {\n    function etch(address,bytes calldata) external;')
    header = header.replace('contract MaximumTest {',OWNER+'\ncontract MaximumTest {')
    init = template[template.index('        vm.chainId('):template.index('        _redistribute();')]
    test = header + '    function testMaximum() public {\n' + init + '        _exercise();\n    }\n'+CHECKS
    a.output.mkdir(exist_ok=False)
    log = runner(a,'owner',seed,test)
    observed = labels(log)
    need(int(observed['minimum native callback gas'])>=2500000 and
         min(int(observed[key]) for key in ('native LP units','native royalty units'))>0,'Missing receipt')
    result = dict(state=STATE, harness=sha(test.encode('ascii')), receipt=sha((a.output/'owner/private-run.txt').read_bytes()),
                  script=sha(Path(__file__).read_bytes()), observed=observed, claim_frame_bound=10_000_000,
                  scope='Synthetic gas-sensitive owner. No provider or wallet fee estimate. No deployment.',
                  refusal_frame=2_200_000, native_threshold=2_500_000, total_entries=32,
                  native_callback_guard_checks=2, atomic_rollback=['LP','royalty','ownership change in LP callback'],
                  separate_token_payouts=2, owner_transfer_native_recovery=2, repeat_paid_zero=True,
                  deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x',encoding='ascii') as f:
        json.dump(result,f,sort_keys=True,indent=2)
    print('RC1 callback checks verified',observed)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('fixture','state','forge','solc','output'):
        cli.add_argument('--'+arg,type=Path,required=True)
    main(cli.parse_args())
