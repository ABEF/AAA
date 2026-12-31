"""Isolated RC1 royalty deficit, contemporaneous payment refusal and ownership recovery."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from rc_handoff import HARNESS, read, need, labels, runner, sha
from rc_nonce import STATE

# Simulate two external currencies in the synthetic allocation only. A storage
# namespace independent of either historical token carries the observed opening
# backing. No new or changed currency is registered with the royalty ledger.
MODEL = """
struct Entry { uint256 id; address asset; bool royalty; }
interface Router {
    function claimBatch(Entry[] calldata) external returns(uint256[] memory);
}
contract Currency {
    struct Book { mapping(address=>uint256) amount; bool blocked; }
    function state() private pure returns(Book storage b) {
        bytes32 slot = keccak256("isolated.rc1.recovery.balance");
        assembly ("memory-safe") { b.slot:=slot }
    }
    function balanceOf(address who) external view returns(uint256){return state().amount[who];}
    function issue(address to,uint256 amount) external {state().amount[to]+=amount;}
    function shrink(address from,uint256 amount) external {state().amount[from]-=amount;}
    function blockTransfer(bool bad) external {state().blocked=bad;}
    function transfer(address to,uint256 value) external returns(bool) {
        if(!state().blocked) {
            state().amount[msg.sender]-=value;
            state().amount[to]+=value;
        }
        return true;
    }
}
"""

CHECKS="""
    Currency a;
    Currency b;
    address healthy;
    address constant buyer=address(0x743111);
    address constant source=address(0x743222);
    uint256 id;
    uint256[1000] ids;
    uint256[1000] dueA;
    uint256[1000] dueB;
    uint256[1000] weights;
    uint256[1000] starts;
    uint256 constant LIMIT=10000000;
    uint256 constant DEFICIT=11;
    uint256 constant EXTRA_A=1507;
    uint256 constant EXTRA_B=2999;
    function _token(uint256 index) private returns(Currency result){
        address t=s.royalty.assets(index);
        require(t!=address(0) && t!=ZZZ && t.code.length>0,"synthetic currency only");
        s.royalty.sync(t);
        uint256 old=I(t).balanceOf(address(s.royalty));
        require(old>DEFICIT && old==s.royalty.liabilities(t) && s.royalty.accounted(t)==old,"seed reserves");
        vm.etch(t,type(Currency).runtimeCode);
        result=Currency(t);
        require(result.balanceOf(address(s.royalty))==0,"model namespace");
        result.issue(address(s.royalty),old);
        require(result.balanceOf(address(s.royalty))==old && s.royalty.pending(t)==0,"overlay");
        require(s.royalty.eligibleWeight(t)==1500 && s.royalty.eligibleCount(t)==1000,"admission");
    }
    function _snapshot() private {
        uint256 totalA;
        uint256 totalB;
        bool[1500] memory seen;
        uint256 tickets;
        for(uint256 i;i<1000;i++){
            uint256 token=s.nft.tokenAtOrdinal(i+1);
            ids[i]=token;
            weights[i]=s.royalty.weightOf(token);
            starts[i]=s.royalty.ticketStart(token)-1;
            require(weights[i]>=1 && weights[i]<=3,"weight");
            for(uint256 j;j<weights[i];j++){
                uint256 k=starts[i]+j;
                require(!seen[k],"duplicate ticket");
                seen[k]=true;
                tickets++;
            }
            dueA[i]=s.royalty.claimable(token,address(a));
            dueB[i]=s.royalty.claimable(token,address(b));
            totalA+=dueA[i];
            totalB+=dueB[i];
        }
        require(tickets==1500 && totalA==s.royalty.liabilities(address(a))
            && totalB==s.royalty.liabilities(address(b)),"opening totals");
    }
    function _fixed() private view returns(bytes32){
        uint256 bucketId=s.vault.nftBucket(id);
        return keccak256(abi.encode(s.vault.sharesOf(id),bucketId,s.vault.group(bucketId),
            s.vault.bucketTotalShares(bucketId),s.vault.contributionUSD(id),s.royalty.weightOf(id),
            s.royalty.activationOrdinal(id),s.royalty.ticketStart(id),s.rewards.claimable(id,ZZZ),
            s.rewards.claimable(id,address(0))));
    }
    function _reject(address from,address to,bytes memory data,bytes memory reason) private {
        vm.prank(from);
        (bool ok,bytes memory err)=to.call{gas:LIMIT}(data);
        require(!ok && keccak256(reason)==keccak256(err),"refusal reason");
    }
    function _short(address who) private {
        address t=address(a);
        address r=address(s.royalty);
        bytes memory bad=abi.encodeWithSignature("InvalidState()");
        _reject(who,r,abi.encodeCall(I.pending,(t)),bad);
        _reject(who,r,abi.encodeCall(I.claimable,(id,t)),bad);
        _reject(who,r,abi.encodeCall(I.sync,(t)),bad);
        _reject(who,r,abi.encodeCall(I.claim,(id,t)),bad);
        _reject(source,r,abi.encodeWithSignature("fund(address,uint256)",t,DEFICIT),bad);
    }
    function _faults(address who) private {
        address r=address(s.royalty);
        uint256 prior=s.royalty.accounted(address(a));
        uint256 good=s.royalty.claimable(id,healthy);
        uint256 goodDebt=s.royalty.liabilities(healthy);
        uint256 goodWallet=I(healthy).balanceOf(who);
        uint256 oldB=s.royalty.liabilities(address(b));
        a.shrink(r,DEFICIT);
        a.issue(source,DEFICIT+EXTRA_A);
        b.blockTransfer(true);
        b.issue(r,EXTRA_B);
        require(good>0 && s.royalty.pending(address(b))==EXTRA_B,"pending");
        _short(who);
        Entry[] memory e=new Entry[](2);
        e[0]=Entry(id,healthy,true);
        e[1]=Entry(id,address(a),true);
        _reject(who,s.nft.claimRouter(),abi.encodeCall(Router.claimBatch,(e)),abi.encodeWithSignature("InvalidState()"));
        e[1]=Entry(id,address(b),true);
        _reject(who,s.nft.claimRouter(),abi.encodeCall(Router.claimBatch,(e)),
            abi.encodeWithSignature("UnsupportedToken(address)",address(b)));
        require(s.royalty.claimable(id,healthy)==good && s.royalty.liabilities(healthy)==goodDebt
            && I(healthy).balanceOf(who)==goodWallet,"partial mixed payment");
        require(a.balanceOf(r)+DEFICIT==prior && s.royalty.accounted(address(a))==prior
            && s.royalty.pending(address(b))==EXTRA_B && s.royalty.liabilities(address(b))==oldB
            && b.balanceOf(who)==0 && a.balanceOf(who)==0,"fault rollback");
        vm.prank(who);
        require(s.royalty.claim{gas:LIMIT}(id,healthy)==good && I(healthy).balanceOf(who)==goodWallet+good
            && s.royalty.liabilities(healthy)+good==goodDebt,"independent claim");
        emit log_named_uint("healthy raw payment",good);
    }
    function _restore(address former) private {
        address t=address(a);
        address r=address(s.royalty);
        uint256 debt=s.royalty.liabilities(t);
        uint256 cursor=s.royalty.allocationCursor(t);
        vm.prank(former);
        s.nft.transferFrom(former,buyer,id);
        require(s.nft.ownerOf(id)==buyer && s.royalty.claimable(id,healthy)==0,"owner");
        vm.prank(source);
        require(a.transfer(r,DEFICIT-1));
        _short(buyer);
        vm.prank(source);
        require(a.transfer(r,1));
        require(s.royalty.pending(t)==0 && s.royalty.sync(t)==0 && s.royalty.liabilities(t)==debt
            && s.royalty.allocationCursor(t)==cursor && s.royalty.claimable(id,t)==dueA[1],"double counted");
        vm.prank(source);
        require(a.transfer(r,EXTRA_A));
        for(uint256 i;i<2;i++){
            address coin=i==0?t:address(b);
            _reject(former,r,abi.encodeCall(I.claim,(id,coin)),abi.encodeWithSignature("Unauthorized()"));
        }
        _reject(buyer,r,abi.encodeCall(I.claim,(id,address(b))),abi.encodeWithSignature("UnsupportedToken(address)",address(b)));
        require(s.royalty.pending(address(b))==EXTRA_B && b.balanceOf(buyer)==0,"frozen receipt");
    }
    function _verify(Currency coin,uint256 extra,uint256[1000] storage due) private {
        address t=address(coin);
        uint256 cursor=s.royalty.allocationCursor(t);
        uint256 total=s.royalty.liabilities(t)+extra;
        require(s.royalty.pending(t)==extra,"surplus");
        // Enumerate each ticket independently with wrap-around, without
        // using the protocol's coefficient, round or prefix implementation.
        uint256[1500] memory units;
        for(uint256 n;n<extra;n++)units[(cursor+n)%1500]++;
        uint256 computed;
        for(uint256 i;i<1000;i++){
            for(uint256 j;j<weights[i];j++)due[i]+=units[starts[i]+j];
            computed+=due[i];
            require(s.royalty.claimable(ids[i],t)==due[i],"preview share");
        }
        require(total==computed && s.royalty.sync(t)==extra && s.royalty.liabilities(t)==total &&
            coin.balanceOf(address(s.royalty))==total && s.royalty.allocationCursor(t)==(cursor+extra)%1500,
            "synchronized");
        // Independent holder calls, not a single 1,000-entry transaction.
        for(uint256 i;i<1000;i++){
            uint256 token=ids[i];
            address who=s.nft.ownerOf(token);
            uint256 credit=due[i];
            uint256 beforeBalance=coin.balanceOf(who);
            require(credit!=0 && s.royalty.claimable(token,t)==credit,"stored entitlement");
            vm.prank(who);
            uint256 paid=s.royalty.claim{gas:LIMIT}(token,t);
            total-=credit;
            require(paid==credit && coin.balanceOf(who)==beforeBalance+paid && s.royalty.claimable(token,t)==0
                && coin.balanceOf(address(s.royalty))==total && s.royalty.liabilities(t)==total,"payout");
        }
        require(total==0 && s.royalty.pending(t)==0 && s.royalty.accounted(t)==0,"residual");
        vm.prank(buyer);
        require(s.royalty.claim{gas:LIMIT}(id,t)==0 && coin.balanceOf(buyer)==due[1],"repeat");
    }
    function _exercise() private {
        require(address(s.vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        a=_token(1);
        b=_token(64);
        healthy=s.royalty.assets(2);
        s.royalty.sync(healthy);
        _snapshot();
        id=ids[1];
        address former=s.nft.ownerOf(id);
        require(former!=buyer && buyer.code.length==0 && source.code.length==0,"buyer");
        bytes32 stable=_fixed();
        _faults(former);
        _restore(former);
        _verify(a,EXTRA_A,dueA);
        b.blockTransfer(false);
        _verify(b,EXTRA_B,dueB);
        require(s.nft.ownerOf(id)==buyer && stable==_fixed(),"unrelated NFT rights");
        emit log_named_uint("buyer A",dueA[1]);
        emit log_named_uint("buyer B",dueB[1]);
        emit log_named_bytes32("final entitlement fingerprint",keccak256(abi.encode(dueA,dueB)));
    }
}
"""

EXTRA="""
    function pending(address) external view returns(uint256);
    function accounted(address) external view returns(uint256);
    function eligibleCount(address) external view returns(uint256);
    function eligibleWeight(address) external view returns(uint256);
    function claimRouter() external view returns(address);
    function ticketStart(uint256) external view returns(uint256);
"""


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed=read(a.state,STATE)
    template=read(a.fixture/'test/Maximum.t.sol',HARNESS).decode('ascii')
    header=template[:template.index('// Test harness fragment')]
    header=header.replace('interface I {','interface I {'+EXTRA)
    header=header.replace('interface Vm {','interface Vm {\n    function etch(address,bytes calldata) external;')
    header=header.replace('contract MaximumTest {',MODEL+'\ncontract MaximumTest {')
    init=template[template.index('        vm.chainId('):template.index('        _redistribute();')]
    test=header+'    function testMaximum() public {\n'+init+'        _exercise();\n    }\n'+CHECKS
    a.output.mkdir(exist_ok=False)
    obs=labels(runner(a,'recovery',seed,test))
    need(min(int(obs[k]) for k in ('healthy raw payment','buyer A','buyer B'))>0 and
         len(obs['final entitlement fingerprint'])==66,'Expected recovered balances')
    result=dict(state=STATE,template=HARNESS,script=sha(Path(__file__).read_bytes()),observed=obs,
                receipt=sha((a.output/'recovery/private-run.txt').read_bytes()),harness=sha(test.encode('ascii')),
                scope='RC1 in-memory EVM. Two synthetic token models preserve initial royalty backing. One healthy control.',
                coverage='Separate calls under the in-memory harness. No provider, cold transaction or fee estimate.',
                shrink_units=11,partial_restoration=10,restoration_balance=1,excess_receipts=[1507,2999],
                paid_per_recovered_token=1000,remaining_raw=[0,0],repeated_claims_paid_zero=2,
                mixed_batch_refusals=2,transfer_during_outage=True,stale_owner_refusals=2,
                deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x',encoding='ascii') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print('RC1 isolated royalty recovery verified',obs)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('fixture','state','forge','solc','output'):
        cli.add_argument('--'+arg,type=Path,required=True)
    main(cli.parse_args())
