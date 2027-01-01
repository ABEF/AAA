"""RC1 continuing rewards while two deferred principal pairs take different paths."""
import argparse
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rc_afterexit import SEED, SUPPORT, TRADE, FEES
from rc_handoff import ROLES, labels, need, read, runner, sha

EXIT = '83175c27f4025a8976e63fbe753dbec35a3c697c8773f929f7dc2d4c5ae8a1e1'
HARNESS = '243f44a5ae5dfcda14934b2f7421657b1f3528dcca006065b6248797e9a6c697'
RUNNER = '4eeb600e3c3537407b423e54ad4eafd9c9f1e522c614f5d4e0fee9058ebc523b'
FORGE = '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101'
SOLC = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'

RIGHTS = r"""
    bool returning;
    uint256 other;
    uint256 unpaidETH;
    uint256 unpaidZZZ;
    uint256 returnedPayment;
    // The test wallet owns two NFTs. It rejects native transfers until one
    // royalty claim deliberately returns a single wei to the royalty inbox.
    receive() external payable {
        require(returning && msg.sender==address(royalty),"wallet closed");
        (bool ok,)=address(royalty).call{value:1}("");
        require(ok,"refund");
    }
    function checkUnpaid() private view {
        require(unpaidETH==exit.remainingETH() && unpaidZZZ==exit.remainingZZZ() &&
            address(migration).balance==unpaidETH && zzz.balanceOf(address(migration))==unpaidZZZ,"principal backing");
    }
    function page(uint256 start,uint256 n,bool blocked) external {
        require(msg.sender==address(this),"helper");
        uint256[] memory ids=new uint256[](n);
        for(uint256 j;j<n;++j) {
            uint256 id=nft.tokenAtOrdinal(start+j);
            ids[j]=id;
            cum+=vault.sharesOf(id);
            (uint256 e,uint256 z,bool allocated,bool paid)=exit.principalOf(id);
            require(allocated && !paid && e+sentETH==grossETH*cum/total && z+sentZZZ==raw*cum/total,"entitlement");
            require(id==dormant ? e+z==0 : e>0 && z>0,"active");
            sentETH+=e;sentZZZ+=z;
            if(blocked && j==0) require(nft.ownerOf(id)==address(this),"receiver");
            else {unpaidETH-=e;unpaidZZZ-=z;}
        }
        uint256 beforeETH=address(this).balance;
        uint256 beforeZZZ=zzz.balanceOf(address(this));
        vm.prank(gov);
        uint256 paidNow=exit.distributePrincipal{gas:24000000}(ids);
        require(paidNow==n-(blocked?1:0)-(start+n==1001?1:0),"distribution");
        require(beforeETH==address(this).balance && beforeZZZ==zzz.balanceOf(address(this)),"no partial payment");
        for(uint256 j;j<n;++j) {
            (,,,bool paid)=exit.principalOf(ids[j]);
            require(paid==(ids[j]!=dormant && !(blocked && j==0)),"paid status");
        }
        checkUnpaid();
    }
    function allocate() private {
        for(uint256 i;i<32;++i){
            vm.prank(gov);
            exit.allocatePrincipal{gas:24000000}(32);
        }
        require(exit.exitPhase()==3 && Control(address(access)).paused(),"ready and paused");
        unpaidETH=grossETH;
        unpaidZZZ=raw;
        other=nft.tokenAtOrdinal(33);
        move(nft.ownerOf(item),address(this));
        address seller=nft.ownerOf(other);
        vm.prank(seller);
        Checks(address(nft)).transferFrom(seller,address(this),other);
        this.page(1,32,true);
        this.page(33,32,true);
        require(dueETH[0]>0 && dueZZZ[0]>0 && dueETH[32]>0 && dueZZZ[32]>0,"frozen rewards");
        deny(address(this),address(rewards),abi.encodeCall(Checks.claim,(item,address(0))),"InvalidState()");
        deny(address(this),address(royalty),abi.encodeCall(Checks.claim,(item,address(0))),"NativeTransferFailed()");
        require(owed(item,address(0))==dueETH[0] &&
            roy.claimable(item,address(0))==2*royalty.weightOf(item),"rejected claims preserved");
        pay(item,address(zzz),rewards,dueZZZ[0]);
        pay(item,coin,royalty,2*royalty.weightOf(item));
        checkUnpaid();
    }
    function impaired() private {
        vm.prank(gov);
        Fault(coin).failFor(address(royalty));
        vm.prank(gov);
        Control(coin).mint(address(royalty),1505);
        // ETH remains independently usable. Keep physical receipts distinct
        // from the ledger's deferred units for this token.
        vm.deal(mid,1498);
        vm.prank(mid);
        (bool ok,)=address(royalty).call{value:1498}("");
        require(ok && roy.sync(address(0))==1498 && roy.allocationCursor(address(0))==1498,"native sync");
        uint256 debt=royalty.liabilities(coin);
        uint256 backing=Read(coin).balanceOf(address(royalty));
        require(backing==debt+1505,"token receipt");
        (ok,)=address(royalty).call{gas:12000000}(abi.encodeCall(Checks.claim,(other,coin)));
        require(!ok && royalty.liabilities(coin)==debt && Read(coin).balanceOf(address(royalty))==backing,"fault");
        vm.warp(block.timestamp+7 days);
        move(address(this),mid);
        deny(address(this),address(migration),abi.encodeCall(Control.claimPrincipal,(item,last)),"Unauthorized()");
        deny(address(this),address(rewards),abi.encodeCall(Checks.claim,(item,address(0))),"Unauthorized()");
        pay(item,address(0),rewards,dueETH[0]);
        checkUnpaid();
    }
    function payPrincipal(bool fallbackCall) private {
        uint256 id=fallbackCall?other:item;
        address to=fallbackCall?last:mid;
        (uint256 e,uint256 z,,bool paid)=exit.principalOf(id);
        require(!paid && e>0 && z>0,"pair due");
        uint256 beforeETH=to.balance;
        uint256 beforeZZZ=zzz.balanceOf(to);
        if(fallbackCall)exit.claimPrincipal{gas:24000000}(id,to);
        else {
            uint256[] memory ids=new uint256[](2);
            ids[0]=item;
            ids[1]=other;
            vm.prank(gov);
            require(exit.distributePrincipal{gas:24000000}(ids)==1,"one retry");
        }
        unpaidETH-=e;unpaidZZZ-=z;
        require(to.balance==beforeETH+e && zzz.balanceOf(to)==beforeZZZ+z,"correct pair");
        (,,,paid)=exit.principalOf(id);
        require(paid && nft.ownerOf(other)==address(this),"principal beneficiary is not owner");
        checkUnpaid();
    }
    function giveBackOne() private {
        uint256 observed=roy.claimable(other,address(0));
        uint256 start=roy.ticketStart(other);
        uint256 w=royalty.weightOf(other);
        require(observed==3*w-(start+w==1500?1:0) && observed>1,"expected claim");
        uint256 debt=royalty.liabilities(address(0));
        uint256 beforeETH=address(this).balance;
        returning=true;
        returnedPayment=Checks(address(royalty)).claim{gas:12000000}(other,address(0));
        returning=false;
        require(returnedPayment==observed && address(this).balance==beforeETH+observed-1 &&
            royalty.liabilities(address(0))==debt-observed &&
            address(royalty).balance==debt-observed+1 && Fault(address(royalty)).pending(address(0))==1,
            "refunded wei");
        require(roy.sync(address(0))==1 && roy.sync(address(0))==0 &&
            roy.allocationCursor(address(0))==0,"next ticket only");
        Checks(address(nft)).transferFrom(address(this),mid,other);
        deny(address(this),address(royalty),abi.encodeCall(Checks.claim,(other,coin)),"Unauthorized()");
        deny(mid,address(migration),abi.encodeCall(Control.claimPrincipal,(other,mid)),"InvalidState()");
        vm.prank(gov);
        Fault(coin).failFor(address(0));
        require(roy.sync(coin)==1505 && roy.sync(coin)==0 && roy.allocationCursor(coin)==6,"late token");
        checkUnpaid();
    }
    function due(uint256 id,uint256 prefix) private view returns(uint256 units) {
        uint256 w=royalty.weightOf(id);
        if(w==0)return 0;
        uint256 ticket=roy.ticketStart(id);
        units=(prefix==5?3:4)*w;
        for(uint256 j=0;j<w;++j)if(ticket+j<=prefix)++units;
    }
    function finish() private {
        for(uint256 i=65;i<=1000;i+=32)this.page(i,i<=969?32:1001-i,false);
        require(unpaidETH+unpaidZZZ==0 && cum==total && sentETH==grossETH && sentZZZ==raw,"total");
        vm.prank(gov);
        Checks(address(access)).setPaused(false);
        require(Control(address(access)).lpExitStarted() && exit.exitPhase()==3,"terminal");
        vm.warp(block.timestamp+28 days);
        // Fund without overwriting the test wallet's prior ETH receipt.
        vm.deal(last,last.balance+5);
        vm.prank(last);
        (bool ok,)=address(royalty).call{value:5}("");
        vm.prank(gov);
        Control(coin).mint(address(royalty),1494);
        require(ok && roy.sync(address(0))==5 && roy.sync(coin)==1494 &&
            roy.allocationCursor(address(0))==5 && roy.allocationCursor(coin)==1,"post exit receipts");
        require(nft.ownerOf(other)==mid && nft.ownerOf(item)==mid,"secondary owners");
        pay(item,address(0),royalty,due(item,5));
        pay(item,coin,royalty,due(item,1)-2*royalty.weightOf(item));
        pay(other,address(0),royalty,due(other,5)-returnedPayment);
        pay(other,coin,royalty,due(other,1));
        pay(other,address(0),rewards,dueETH[32]);
        pay(other,address(zzz),rewards,dueZZZ[32]);
        checkUnpaid();
    }
    function checkEveryRight() external view returns(uint256[4] memory sums) {
        require(msg.sender==address(this),"helper");
        require(roy.activationCount()==999 && roy.totalWeight()==1499,"unchanged weights");
        for(uint256 i=0;i<1000;++i){
            uint256 id=nft.tokenAtOrdinal(i+1);
            bool settled=id==item || id==other;
            (,,,bool paid)=exit.principalOf(id);
            require(paid==(id!=dormant) && (royalty.weightOf(id)==0)==(id==dormant),"eligibility");
            require(owed(id,address(0))==(settled?0:dueETH[i]) &&
                owed(id,address(zzz))==(settled?0:dueZZZ[i]),"LP rights");
            require(roy.claimable(id,address(0))==(settled?0:due(id,5)) &&
                roy.claimable(id,coin)==(settled?0:due(id,1)),"royalty rights");
            if(settled)continue;
            sums[0]+=dueETH[i];sums[1]+=dueZZZ[i];
            sums[2]+=due(id,5);sums[3]+=due(id,1);
        }
    }
    function checkTotals() private {
        uint256[4] memory sums=this.checkEveryRight();
        require(sums[0]+dueETH[0]+dueETH[32]==lpETH && sums[1]+dueZZZ[0]+dueZZZ[32]==lpZZZ &&
            sums[0]==balance(address(0)).debt && sums[1]==balance(address(zzz)).debt,"LP debt");
        require(sums[2]+due(item,5)+due(other,5)==4502 && sums[3]+due(item,1)+due(other,1)==5997,"total royalties");
        require(sums[2]==address(royalty).balance && sums[2]==royalty.liabilities(address(0)) &&
            sums[3]==Read(coin).balanceOf(address(royalty)) && sums[3]==royalty.liabilities(coin),"royalty debt");
        emit log_named_uint("original principal wei",grossETH);
        emit log_named_uint("original principal ZZZ",raw);
        emit log_named_uint("original LP wei",lpETH);
        emit log_named_uint("original LP ZZZ",lpZZZ);
        emit log_named_uint("remaining LP wei",sums[0]);
        emit log_named_uint("remaining LP ZZZ",sums[1]);
        emit log_named_uint("remaining royalty wei",sums[2]);
        emit log_named_uint("remaining token units",sums[3]);
        emit log_named_uint("returning claim wei",returnedPayment);
        emit log_named_uint("guard refusals",refusal);
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        gov=access.governance();
        bucket=vault.bucketAt(0);
        item=nft.tokenAtOrdinal(1);
        dormant=nft.tokenAtOrdinal(1000);
        coin=roy.assets(64);
        require(roy.openingPool(address(0))==2996 && roy.openingPool(coin)==2996,"opening");
        receipt(2,2);
        close();
        allocate();
        impaired();
        payPrincipal(false);
        payPrincipal(true);
        giveBackOne();
        finish();
        checkTotals();
    }
}
"""


def run(a):
    read(a.forge, FORGE)
    read(a.solc, SOLC)
    read(HERE/'rc_handoff.py', RUNNER)
    read(HERE/'rc_afterexit.py', HARNESS)
    seed = read(a.fixture/'private-genesis.json', SEED)
    roles = json.loads(read(a.roles, ROLES))[0]
    base = read(HERE/'rc_wallet_move.sol.inc', SUPPORT).decode('ascii')
    fees = read(HERE/'rc_fees.sol.inc', FEES).decode('ascii')
    prior = read(a.fixture/'test/Maximum.t.sol', TRADE).decode('ascii')
    trader, = re.findall(r'vm.prank\((address\(uint160\(0x00[0-9a-fA-F]{40}\)\))\);\s+actor.moveTo',prior)
    support = read(HERE/'rc_afterexit.sol.inc', EXIT).decode('ascii')
    keys = dict(vault='vault', access='access', nft='nft', positions='position_manager',
                liquidity='liquidity', rewards='rewards', royalty='royalty_rewards', fees='fees', zzz='zzz',
                stateView='state_view', actor='external_actor', migration='migration')
    constants = [f'Read constant {k}=Read(address(uint160(0x00{roles[v][2:]})));' for k,v in keys.items()]
    inputs = base[:base.index('contract WalletCutover')]
    inputs = inputs.replace('interface Vm {','interface Vm {\n    function deal(address,uint256) external;')
    inputs += fees[fees.index('interface Checks'):fees.index('contract FeeReview')]
    inputs += 'interface Fault {function failFor(address) external;function pending(address) external view returns(uint256);}\n'
    books = base[base.index('    function funds'):base.index('    function ledger')]
    books += fees[fees.index('    function balance('):fees.index('    function principal()')]
    books += fees[fees.index('    function owed('):fees.index('    function payout(')]
    # Only use close, record and payment helpers. No earlier scenario is executed.
    fixture = support[:support.index('    function distribute(')]
    fixture += support[support.index('    function pay('):support.index('    function rewardsAfterExit')]
    source = inputs + fixture.replace('ADDRESS_CONSTANTS','\n    '.join(constants)) + RIGHTS
    source = source.replace('    BOOKS', books).replace('TRADER', trader)
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a, 'rights', seed, source))
    need(obs['guard refusals']=='6' and int(obs['returning claim wei'])>1, 'Guard or callback')
    need(0<int(obs['remaining royalty wei'])<4502 and 0<int(obs['remaining token units'])<5997, 'Payments')
    result = dict(script=sha(Path(__file__).read_bytes()),roles=ROLES,state=SEED,runner=RUNNER,
                  support=SUPPORT,fee_support=FEES,trader_fixture=TRADE,exit_support=EXIT,after_exit=HARNESS,
                  forge=FORGE,solc=SOLC,receipt=sha((a.output/'rights/private-run.txt').read_bytes()),
                  harness=sha(source.encode('ascii')),observed=obs,physical_positions=2,royalty_weight=1499,
                  minted=1000,active=999,dormant=1,principal_pages=32,deferred_ids=2,
                  recovered_by_retry=1,recovered_by_owner=1,remaining_principal=[0,0],
                  portfolio_checks=4000,royalty_currency_index=64,days_elapsed=35,
                  native_received_wei_including_refund=4502,refunded_wei=1,token_received=5997,
                  scope='One synthetic RC1 bucket. Two NFTs at one rejecting owner. Full principal '
                        'and four balances per NFT compared, selected actual payouts only. One token '
                        'reader outage. In-memory Forge. No cold gas estimate, live token or provider proof.',
                  deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x',encoding='ascii',newline='\n') as out:
        json.dump(result,out,sort_keys=True,indent=2)
        out.write('\n')
    print('RC1 post-exit rights passed',obs)


if __name__=='__main__':
    cli = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
