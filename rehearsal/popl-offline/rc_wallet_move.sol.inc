// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Private synthetic governance wallet, no signing or actual proposal service.
struct Key {address a; address b; uint24 fee; int24 spacing; address hook;}
struct Config {
    Key key; bool deposits; bool operations; uint16 width; uint16 trigger;
    uint16 deviation; uint16 slippage; uint32 interval; uint256 minimum; uint256 maximum;
}
struct Position {
    bytes32 pool; uint256 main; uint256 idleETH; uint256 idleZZZ; uint256 deposit;
    uint160 center; uint64 updated; uint8 status;
}
interface Vm {
    function chainId(uint256) external;
    function warp(uint256) external;
    function loadAllocs(string calldata) external;
    function snapshotState() external returns(uint256);
    function revertToState(uint256) external returns(bool);
    function prank(address) external;
}
interface Read {
    function governance() external view returns(address);
    function proposeGovernance(address) external;
    function acceptGovernance() external;
    function group(uint256) external view returns(Position memory);
    function bucketAt(uint256) external view returns(uint256);
    function secondaryId(uint256) external view returns(uint256);
    function configurationRevision() external view returns(uint64);
    function contributionPool() external view returns(bytes32);
    function configureNative(Config calldata) external returns(bytes32);
    function accounting(bytes32) external view returns(Config memory);
    function disablePool(bytes32,bool,bool) external;
    function getSlot0(bytes32) external view returns(uint160,int24,uint24,uint24);
    function initialize(Key calldata,uint160) external returns(int24);
    function rangeOrientation(bytes32) external view returns(uint8);
    function setRangeOrientation(bytes32,uint8) external;
    function poolBucket(bytes32) external view returns(uint256);
    function aliasBucket(bytes32) external view returns(uint256);
    function moveFunds(uint256,bytes32,uint128,uint256) external;
    function moveTo(uint160,uint256) external payable;
    function balanceOf(address) external view returns(uint256);
    function getPositionLiquidity(uint256) external view returns(uint128);
    function ownerOf(uint256) external view returns(address);
    function bucketTotalShares(uint256) external view returns(uint256);
    function tokenAtOrdinal(uint256) external view returns(uint256);
    function nftBucket(uint256) external view returns(uint256);
    function sharesOf(uint256) external view returns(uint256);
    function contributionUSD(uint256) external view returns(uint256);
    function weightOf(uint256) external view returns(uint256);
    function activationOrdinal(uint256) external view returns(uint256);
    function compoundBalance(uint256,address) external view returns(uint256);
    function dust(uint256,address) external view returns(uint256);
    function buybackBalance(address) external view returns(uint256);
    function liabilities(address) external view returns(uint256);
    function accounted(address) external view returns(uint256);
}

contract WalletCutover {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_uint(string name,uint256 value);
    event log_named_bytes32(string name,bytes32 value);
    error Failed(uint8 step,bytes4 reason);
    address constant OPERATOR=address(0x700593);
    ADDRESS_CONSTANTS
    bytes32 source;
    bytes32 target;
    uint256 bucket;
    uint256 main;
    uint256 residual;
    uint256 nonce;
    uint160 price;

    // The outer wallet can consume a nonce even if the nested atomic call rolls back.
    function execute(uint256 ticket,bytes calldata proposal) external returns(bool,bytes memory) {
        require(msg.sender==OPERATOR && ticket==nonce,"proposal");
        ++nonce;
        return address(this).call(proposal);
    }
    function atomic(bytes[3] calldata calls) external {
        require(msg.sender==address(this),"wallet only");
        for(uint8 i;i<3;i++){
            address dest=i==1 ? address(migration):address(pools);
            (bool ok,bytes memory reason)=dest.call(calls[i]);
            if(!ok)revert Failed(i+1,bytes4(reason));
        }
    }
    function proposal(uint128 floor,bool badFinal) private view returns(bytes memory) {
        Config memory c=pools.accounting(target);
        c.deposits=true;
        if(badFinal)c.slippage=0;
        bytes[3] memory ops;
        ops[0]=abi.encodeCall(Read.disablePool,(source,true,false));
        ops[1]=abi.encodeCall(Read.moveFunds,(bucket,target,floor,block.timestamp+300));
        ops[2]=abi.encodeCall(Read.configureNative,(c));
        return abi.encodeCall(this.atomic,(ops));
    }
    function send(bytes memory operation,uint8 step,bytes4 why) private returns(uint256 used) {
        uint256 n=nonce;
        vm.prank(OPERATOR);
        uint256 start=gasleft();
        (bool success,bytes memory data)=this.execute{gas:24000000}(n,operation);
        used=start-gasleft();
        require(nonce==n+1,"outer nonce");
        if(step==0)require(success && data.length==0,"execute");
        else require(!success && keccak256(data)==keccak256(abi.encodeWithSelector(Failed.selector,step,why)),"inner reason");
        if(step==3)emit log_named_uint("late rollback frame",used);
    }
    function checkRights() private view returns(bytes32 result) {
        uint256 active;
        uint256 total;
        uint256 contribution;
        for(uint256 i=1;i<=1000;++i){
            uint256 id=nft.tokenAtOrdinal(i);
            uint256 shares=vault.sharesOf(id);
            uint256 amount=vault.contributionUSD(id);
            require(vault.nftBucket(id)==(shares==0 ? 0:bucket),"domain");
            if(shares>0)++active;
            total+=shares;
            contribution+=amount;
            result=keccak256(abi.encode(result,id,nft.ownerOf(id),shares,amount,
                royalty.weightOf(id),royalty.activationOrdinal(id)));
        }
        require(active==999 && total==vault.bucketTotalShares(bucket) && contribution==vault.group(bucket).deposit,"totals");
    }
    function funds(address holder,address token) private view returns(uint256) {
        return token==address(0) ? holder.balance : Read(token).balanceOf(holder);
    }
    function books(address token,uint256 idle) private view returns(bytes32) {
        uint256 compound=fees.compoundBalance(bucket,token);
        uint256 burn=fees.buybackBalance(token);
        uint256 dust=fees.dust(bucket,token);
        uint256 debt=rewards.liabilities(token);
        require(dust<20 && fees.accounted(token)==compound+burn+dust &&
            funds(address(fees),token)==compound+burn+dust && funds(address(rewards),token)==debt &&
            funds(address(vault),token)==idle && funds(address(liquidity),token)==0,"backing");
        return keccak256(abi.encode(compound,burn,dust,debt,idle));
    }
    function ledger() private view returns(bytes32) {
        Position memory p=vault.group(bucket);
        return keccak256(abi.encode(p,pools.contributionPool(),pools.configurationRevision(),
            pools.accounting(source),pools.accounting(target),vault.poolBucket(target),
            canonical.aliasBucket(target),liquidity.secondaryId(main),positions.getPositionLiquidity(main),
            positions.getPositionLiquidity(residual),books(address(0),p.idleETH),books(address(zzz),p.idleZZZ)));
    }

    function setup() private {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        bucket=vault.bucketAt(0);
        Position memory p=vault.group(bucket);
        source=p.pool;
        main=p.main;
        residual=liquidity.secondaryId(main);
        require(source==pools.contributionPool() && p.status==1 && main!=0 && residual!=0,"source");
        (price,,,)=stateView.getSlot0(source);
        Config memory c=pools.accounting(source);
        require(c.key.fee==10020 && c.key.a==address(0) && c.key.b==address(zzz),"pair");
        c.key.fee=3000;
        c.deposits=false;
        target=keccak256(abi.encode(c.key));
        manager.initialize(c.key,price);
        address previous=access.governance();
        vm.prank(previous);
        access.proposeGovernance(address(this));
        access.acceptGovernance();
        require(access.governance()==address(this) && pools.configureNative(c)==target,"admission");
        if(strategy.rangeOrientation(target)!=1)strategy.setRangeOrientation(target,1);
        require(vault.poolBucket(target)==0 && canonical.aliasBucket(target)==0,"free");
    }
    function checkMoved(bytes32 initial) private view returns(uint128) {
        Position memory p=vault.group(bucket);
        require(p.pool==target && p.status==1 && p.main!=main && p.main!=0 &&
            positions.ownerOf(p.main)==address(vault) && liquidity.secondaryId(p.main)==0,"custody");
        require(positions.getPositionLiquidity(main)==0 && positions.getPositionLiquidity(residual)==0 &&
            liquidity.secondaryId(main)==0,"closure");
        require(pools.contributionPool()==target && !pools.accounting(source).deposits &&
            pools.accounting(target).deposits && vault.poolBucket(target)==bucket &&
            canonical.aliasBucket(target)==bucket && vault.poolBucket(source)==bucket,"selection");
        require(checkRights()==initial,"rights");
        ledger();
        return positions.getPositionLiquidity(p.main);
    }
    function testMaximum() public {
        setup();
        bytes32 rights=checkRights();
        emit log_named_bytes32("rights",rights);
        uint256 review=vm.snapshotState();
        // Sizing only in a discarded snapshot, never a floor to send.
        send(proposal(1,false),0,0);
        uint128 quoted=positions.getPositionLiquidity(vault.group(bucket).main);
        require(quoted>10000 && vm.revertToState(review) && nonce==0,"quote");
        emit log_named_uint("reviewed liquidity",quoted);
        uint128 minimum=quoted*99/100;
        bytes memory retained=proposal(minimum,false);
        bytes memory invalid=proposal(minimum,true);
        uint160 changed=price-price/100000;
        vm.prank(TRADER);
        actor.moveTo{value:8000 ether}(changed,8000 ether);
        (uint160 live,,,)=stateView.getSlot0(source);
        require(live==changed && live!=price,"changed market");
        emit log_named_uint("old mark",price);
        emit log_named_uint("new mark",live);
        bytes32 beforeBatch=ledger();
        send(invalid,3,bytes4(keccak256("InvalidConfiguration()")));
        require(ledger()==beforeBatch && rights==checkRights(),"third step rollback");
        vm.prank(OPERATOR);
        (bool stale,)=address(this).call(abi.encodeCall(this.execute,(0,retained)));
        require(!stale && nonce==1 && ledger()==beforeBatch,"spent wallet nonce");
        uint256 old=vm.snapshotState();
        emit log_named_uint("earlier proposal frame",send(retained,0,0));
        uint128 afterL=checkMoved(rights);
        require(afterL>=minimum && afterL!=quoted,"quote change");
        emit log_named_uint("changed liquidity",afterL);
        require(vm.revertToState(old) && ledger()==beforeBatch && nonce==1,"discard stale branch");
        uint64 revision=pools.configurationRevision();
        bytes memory fresh=proposal(afterL,false);
        require(keccak256(fresh)!=keccak256(retained),"refresh");
        emit log_named_uint("recovery frame",send(fresh,0,0));
        require(checkMoved(rights)==afterL && pools.configurationRevision()==revision+2 && nonce==2,"recovered");
        emit log_named_bytes32("reconciled",ledger());
    }
}
