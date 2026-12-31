interface Control {
    function lpExitStarted() external view returns(bool);
    function paused() external view returns(bool);
    function beginCollectiveExit(bytes32) external;
    function closeBucket(uint256,uint256,uint256,uint256) external;
    function allocatePrincipal(uint256) external;
    function exitPhase() external view returns(uint8);
    function remainingETH() external view returns(uint256);
    function remainingZZZ() external view returns(uint256);
    function distributePrincipal(uint256[] calldata) external returns(uint256);
    function principalOf(uint256) external view returns(uint256,uint256,bool,bool);
    function claimPrincipal(uint256,address) external;
    function activate(uint256,bytes32,uint256,uint256,uint128,uint256) external payable;
    function increase(uint256,uint256,uint256,uint128,uint256) external payable;
    function assets(uint256) external view returns(address);
    function mint(address,uint256) external;
    function sync(address) external returns(uint256);
    function claimable(uint256,address) external view returns(uint256);
    function ticketStart(uint256) external view returns(uint256);
    function activationCount() external view returns(uint256);
    function totalWeight() external view returns(uint256);
    function allocationCursor(address) external view returns(uint256);
    function openingPool(address) external view returns(uint256);
    function activeSecondaryCount() external view returns(uint256);
}
contract AfterExit {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_uint(string name,uint256 value);
    ADDRESS_CONSTANTS
    Control constant exit=Control(address(migration));
    Control constant roy=Control(address(royalty));
    Checks constant cash=Checks(address(rewards));
    address constant mid=address(0xa51099);
    address constant last=address(0xa51098);
    address gov;
    address coin;
    uint256 bucket;
    uint256 item;
    uint256 dormant;
    uint256 refusal;
    uint256 grossETH;
    uint256 raw;
    uint256 total;
    uint256 cum;
    uint256 sentETH;
    uint256 sentZZZ;
    uint256 lpETH;
    uint256 lpZZZ;
    uint256[1000] dueETH;
    uint256[1000] dueZZZ;
    BOOKS
    function deny(address who,address target,bytes memory op,string memory why) private {
        vm.prank(who);
        (bool ok,bytes memory reply)=target.call{gas:24000000}(op);
        require(!ok && keccak256(reply)==keccak256(abi.encodeWithSignature(why)),why);
        ++refusal;
    }
    function receipt(uint256 e,uint256 t) private {
        vm.deal(address(this),e);
        (bool ok,)=address(royalty).call{value:e}("");
        require(ok,"royalty ETH");
        vm.prank(gov);
        Control(coin).mint(address(royalty),t);
        require(roy.sync(address(0))==e && roy.sync(coin)==t,"receiver sync");
    }
    function move(address old,address buyer) private {
        vm.prank(old);
        Checks(address(nft)).transferFrom(old,buyer,item);
        require(nft.ownerOf(item)==buyer,"transfer");
    }
    function close() private {
        // Create unharvested charges on the main and residual in both directions.
        uint256 main=vault.group(bucket).main;
        uint256 residual=liquidity.secondaryId(main);
        require(main!=0 && residual!=0 && positions.ownerOf(main)==address(vault) &&
            positions.ownerOf(residual)==address(vault),"open custody");
        bytes32 pool=vault.group(bucket).pool;
        (uint160 price,,,)=stateView.getSlot0(pool);
        (int24 lower,int24 upper)=Checks(address(liquidity)).ticks(residual);
        vm.prank(TRADER);
        require(Checks(address(zzz)).approve(address(actor),10000000 ether),"lab allowance");
        vm.prank(TRADER);
        actor.moveTo(price*1022/1000,10000000 ether);
        (,int24 tick,,)=stateView.getSlot0(pool);
        require(tick>=lower && tick<upper,"inside residual");
        vm.prank(TRADER);
        actor.moveTo{value:8000 ether}(price,8000 ether);
        (uint160 actual,,,)=stateView.getSlot0(pool);
        require(actual==price,"round trip");
        uint256 oldETH=rewards.liabilities(address(0));
        uint256 oldZZZ=rewards.liabilities(address(zzz));
        total=vault.bucketTotalShares(bucket);
        vm.prank(gov);
        Checks(address(access)).setPaused(true);
        vm.prank(gov);
        exit.beginCollectiveExit(keccak256("RC1 terminal review"));
        require(exit.exitPhase()==1,"closing");
        vm.prank(gov);
        exit.closeBucket{gas:24000000}(bucket,1,1,block.timestamp+150);
        grossETH=exit.remainingETH();
        raw=exit.remainingZZZ();
        require(grossETH>0 && raw>0 && exit.exitPhase()==2 && vault.group(bucket).status==5 &&
            vault.group(bucket).main==0 && Control(address(liquidity)).activeSecondaryCount()==0,"closed");
        lpETH=balance(address(0)).debt;
        lpZZZ=balance(address(zzz)).debt;
        require(lpETH>oldETH && lpZZZ>oldZZZ,"final harvest");
        this.freezeObligations();
    }
    // Keep instrumented accounting loops inside separate helper frames. The
    // paid calls still go through their own real entry points and gas bounds.
    // These are in-memory call scopes, never a transaction gas estimate.
    function freezeObligations() external {
        require(msg.sender==address(this),"helper");
        for(uint256 i=1;i<=1000;++i){
            uint256 id=nft.tokenAtOrdinal(i);
            dueETH[i-1]=owed(id,address(0));
            dueZZZ[i-1]=owed(id,address(zzz));
        }
    }
    function distribute(uint256 start,uint256 n) external returns(uint256 count){
        require(msg.sender==address(this),"helper");
        uint256[] memory ids=new uint256[](n);
        for(uint256 j;j<n;++j){
            uint256 id=nft.tokenAtOrdinal(start+j);
            ids[j]=id;
            uint256 shares=vault.sharesOf(id);
            cum+=shares;
            (uint256 e,uint256 z,bool allocated,bool paid)=exit.principalOf(id);
            require(allocated && !paid && e+sentETH==grossETH*cum/total && z+sentZZZ==raw*cum/total,"entitlement");
            if(id==dormant)require(e+z==0 && shares==0,"dormant principal");
            else {require(e>0 && z>0 && shares>0,"active principal");++count;}
            sentETH+=e;sentZZZ+=z;
        }
        vm.prank(gov);
        require(exit.distributePrincipal{gas:24000000}(ids)==count,"distribution");
        for(uint256 j;j<n;++j){
            (,,,bool paid)=exit.principalOf(ids[j]);
            require(paid==(ids[j]!=dormant),"paid flag");
        }
        require(grossETH==sentETH+exit.remainingETH() && raw==sentZZZ+exit.remainingZZZ() &&
            address(migration).balance==grossETH-sentETH && zzz.balanceOf(address(migration))==raw-sentZZZ,"payout backing");
    }
    function settle() private {
        for(uint256 i;i<32;++i){
            vm.prank(gov);
            exit.allocatePrincipal{gas:24000000}(32);
        }
        require(exit.exitPhase()==3,"ready");
        address prior=nft.ownerOf(item);
        move(prior,mid);
        deny(prior,address(migration),abi.encodeCall(Control.claimPrincipal,(item,prior)),"Unauthorized()");
        uint256 beforeETH=mid.balance;
        uint256 beforeZZZ=zzz.balanceOf(mid);
        (uint256 e,uint256 z,,)=exit.principalOf(item);
        uint256 paid;
        for(uint256 i=1;i<=1000;i+=32)paid+=this.distribute(i,i<=969?32:1001-i);
        require(sentETH==grossETH && sentZZZ==raw && cum==total && paid==999,"principal paid");
        require(mid.balance==beforeETH+e && zzz.balanceOf(mid)==beforeZZZ+z,"seller principal");
        emit log_named_uint("principal receipts",paid);
        emit log_named_uint("principal wei",grossETH);
        emit log_named_uint("principal ZZZ",raw);
        move(mid,last);
        deny(last,address(migration),abi.encodeCall(Control.claimPrincipal,(item,last)),"InvalidState()");
        deny(mid,address(rewards),abi.encodeCall(Checks.claim,(item,address(0))),"Unauthorized()");
        deny(mid,address(rewards),abi.encodeCall(Checks.claim,(item,address(zzz))),"Unauthorized()");
        deny(mid,address(royalty),abi.encodeCall(Checks.claim,(item,address(0))),"Unauthorized()");
        deny(mid,address(royalty),abi.encodeCall(Checks.claim,(item,coin)),"Unauthorized()");
    }
    function noReopening() private {
        vm.prank(gov);
        Checks(address(access)).setPaused(false);
        require(!Control(address(access)).paused() && Control(address(access)).lpExitStarted(),"unpaused");
        bytes32 pool=vault.group(bucket).pool;
        deny(nft.ownerOf(dormant),address(vault),abi.encodeCall(Control.activate,
            (dormant,pool,0.055 ether,0,1,block.timestamp+150)),"LPExitLocked()");
        deny(last,address(vault),abi.encodeCall(Control.increase,
            (item,0.055 ether,0,1,block.timestamp+150)),"LPExitLocked()");
        deny(gov,address(vault),abi.encodeCall(Checks.collectFees,
            (bucket,block.timestamp+150)),"LPExitLocked()");
        require(vault.sharesOf(dormant)==0 && vault.group(bucket).main==0,"reopened");
    }
    function pay(uint256 id,address asset,Read ledger,uint256 due) private {
        address who=nft.ownerOf(id);
        uint256 before_=funds(who,asset);
        uint256 debt=ledger.liabilities(asset);
        vm.prank(who);
        uint256 paid=Checks(address(ledger)).claim{gas:12000000}(id,asset);
        require(paid==due && funds(who,asset)==before_+paid &&
            ledger.liabilities(asset)+paid==debt && funds(address(ledger),asset)==debt-paid,"reward payout");
    }
    function rewardsAfterExit() external {
        require(msg.sender==address(this),"helper");
        require(roy.totalWeight()==1499 && roy.activationCount()==999,"cohort");
        // Correctly carry the opening credit (two complete rotations) through payout.
        require(roy.allocationCursor(address(0))==0 && roy.allocationCursor(coin)==0 &&
            royalty.liabilities(address(0))==2998 && royalty.liabilities(coin)==2998,"original credits");
        vm.warp(block.timestamp+30 days);
        receipt(1506,3009);
        require(roy.allocationCursor(address(0))==7 && roy.allocationCursor(coin)==11,"ticket phase");
        uint256[5] memory paid;
        bool[1499] memory seen;
        for(uint256 i;i<1000;++i){
            uint256 id=nft.tokenAtOrdinal(i+1);
            uint256 weight=royalty.weightOf(id);
            uint256 e=3*weight;
            uint256 z=4*weight;
            if(id!=dormant){
                require(weight>0 && weight<=3 && dueETH[i]>0 && dueZZZ[i]>0,"credited");
                uint256 k=roy.ticketStart(id)-1;
                for(uint256 j=k;j<k+weight;++j){
                    require(!seen[j],"ticket overlap");
                    seen[j]=true;
                    if(j<7)++e;
                    if(j<11)++z;
                    ++paid[4];
                }
            }else require(weight+dueETH[i]+dueZZZ[i]==0,"dormant rewards");
            require(roy.claimable(id,address(0))==e && roy.claimable(id,coin)==z,"ticket credit");
            require(owed(id,address(0))==dueETH[i] && owed(id,address(zzz))==dueZZZ[i],"LP changed");
            if(id==dormant)continue;
            pay(id,address(0),rewards,dueETH[i]);
            pay(id,address(zzz),rewards,dueZZZ[i]);
            pay(id,address(0),royalty,e);
            pay(id,coin,royalty,z);
            paid[0]+=dueETH[i];paid[1]+=dueZZZ[i];paid[2]+=e;paid[3]+=z;
        }
        require(paid[4]==1499 && paid[2]==4504 && paid[3]==6007 &&
            paid[0]==lpETH && paid[1]==lpZZZ,"aggregate payouts");
        require(balance(address(0)).debt+balance(address(zzz)).debt==0 &&
            royalty.accounted(address(0))+royalty.accounted(coin)==0,"outstanding");
        require(roy.claimable(item,address(0))+roy.claimable(item,coin)==0 &&
            owed(item,address(0))+owed(item,address(zzz))==0,"owner balance");
        emit log_named_uint("LP wei",paid[0]);
        emit log_named_uint("LP ZZZ",paid[1]);
        emit log_named_uint("paid ETH royalty",paid[2]);
        emit log_named_uint("paid token royalty",paid[3]);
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
        coin=roy.assets(1);
        require(roy.openingPool(address(0))==2996 && roy.openingPool(coin)==2996,"opening");
        receipt(2,2);
        close();
        settle();
        noReopening();
        this.rewardsAfterExit();
        emit log_named_uint("refusals",refusal);
    }
}
