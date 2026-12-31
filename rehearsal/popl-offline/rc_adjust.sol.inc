// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
INTERFACES
interface Policy {
    function setMode(bytes32,bool,bytes32) external;
    function enabled(bytes32) external view returns(bool);
    function geometryRevision(bytes32) external view returns(uint64);
    function appliedRevision(uint256) external view returns(uint64);
    function configurationPending(uint256) external view returns(bool);
    function rebalanceReady(uint256) external view returns(bool);
    function activeSecondaryCount() external view returns(uint256);
    function setKeeper(address,bool) external;
    function keeperAuthorized(address) external view returns(bool);
    function rebalance(uint256,uint128,uint256) external;
    function set(int256,uint256,uint256) external;
}
contract AdjustmentReview {
    Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_uint(string name,uint256 value);
    ADDRESS_CONSTANTS
    Checks constant cash=Checks(address(rewards));
    Policy constant control=Policy(address(policy));
    Policy constant roles=Policy(address(access));
    Policy constant strategyView=Policy(address(strategy));
    address constant worker=address(0xa67215);
    uint256 bucket;
    bytes32 pool;
    uint256 refused;
    HELPERS

    function mark() private view returns(bytes32){
        Position memory p=vault.group(bucket);
        uint256 other=liquidity.secondaryId(p.main);
        (uint160 price,int24 tick,,)=stateView.getSlot0(pool);
        return keccak256(abi.encode(p,lp(p.main),other,other==0?0:lp(other),price,tick,
            balance(address(0)),balance(address(zzz)),control.appliedRevision(p.main),control.geometryRevision(pool)));
    }
    function mode(bool on) private {
        Position memory p=vault.group(bucket);
        uint64 before_=control.geometryRevision(pool);
        require(control.enabled(pool)!=on && !control.configurationPending(bucket),"prior policy");
        uint256 main=p.main;
        uint256 other=liquidity.secondaryId(main);
        vm.prank(access.governance());
        control.setMode(pool,on,keccak256(abi.encode(pool,on,before_)));
        require(control.enabled(pool)==on && control.geometryRevision(pool)==before_+1 &&
            control.configurationPending(bucket) && control.appliedRevision(main)==before_,"pending");
        require(keccak256(abi.encode(p))==keccak256(abi.encode(vault.group(bucket))) &&
            liquidity.secondaryId(main)==other,"setter moved LP");
    }
    function refresh() private {
        (uint160 price,,,)=stateView.getSlot0(pool);
        int256 z=int256(uint256(2000 ether)*(1<<96)/price*(1<<96)/price);
        set(ethA,2000 ether);set(ethB,2000 ether);set(zzzA,z);set(zzzB,z);
    }
    function set(Read f,int256 price) private {
        vm.prank(access.governance());
        Policy(address(f)).set(price,block.timestamp,block.timestamp);
    }
    function send(address caller,uint128 floor,string memory expected) private {
        bytes32 before_=mark();
        bytes memory data=abi.encodeCall(Policy.rebalance,(bucket,floor,block.timestamp+150));
        vm.prank(caller);
        (bool ok,bytes memory reply)=address(vault).call{gas:24000000}(data);
        if(bytes(expected).length==0){
            if(!ok)assembly("memory-safe"){revert(add(reply,32),mload(reply))}
            require(reply.length==0 && before_!=mark(),"execution");
        }else{
            if(ok || reply.length!=4 || bytes4(reply)!=bytes4(keccak256(bytes(expected)))){
                emit log_named_uint("unexpected",uint32(bytes4(reply)));
                revert(expected);
            }
            require(before_==mark(),"rollback");
            ++refused;
        }
    }
    function removed(uint256 leg) private view {
        (bool ok,)=address(positions).staticcall(abi.encodeCall(Read.ownerOf,(leg)));
        require(!ok,"old leg still owned");
    }
    function applyPolicy(bool on) external {
        require(msg.sender==address(this) && strategyView.rebalanceReady(bucket),"eligible");
        uint256 old=vault.group(bucket).main;
        uint256 oldOther=liquidity.secondaryId(old);
        uint256 id=vm.snapshotState();
        send(worker,1,"");
        uint128 floor=lp(vault.group(bucket).main);
        require(vm.revertToState(id) && vault.group(bucket).main==old,"preview rollback");
        send(worker,floor,"");
        Position memory now_=vault.group(bucket);
        uint256 next=now_.main;
        uint256 other=liquidity.secondaryId(next);
        require(next!=old && lp(next)==floor && floor>0 && now_.updated==block.timestamp,"new main");
        removed(old);
        if(oldOther!=0)removed(oldOther);
        require(liquidity.secondaryId(old)==0 && (on?(other!=0 && lp(other)>0):other==0),"leg count");
        require(Policy(address(liquidity)).activeSecondaryCount()==(on?1:0),"secondary count");
        require(!control.configurationPending(bucket) && control.appliedRevision(next)==control.geometryRevision(pool)
            && !strategyView.rebalanceReady(bucket),"applied");
        emit log_named_uint(on?"new pair main L":"merged main L",floor);
        if(on) emit log_named_uint("residual L",lp(other));
    }
    function verify(bytes32 before_) external view {
        require(msg.sender==address(this) && holderSet(999)==before_,"rights");
        reconcile();
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        bucket=vault.bucketAt(0);
        Position memory p=vault.group(bucket);
        pool=p.pool;
        require(liquidity.secondaryId(p.main)!=0 && !roles.keeperAuthorized(worker),"initial");
        vm.prank(access.governance());
        roles.setKeeper(worker,true);
        bytes32 holders=holderSet(999);
        uint256 interval=pools.accounting(pool).interval;
        emit log_named_uint("interval",interval);
        require(block.timestamp>=p.updated+interval,"initial due");
        mode(false);
        vm.warp(block.timestamp+87);
        refresh();
        send(address(0xa555),1,"Unauthorized()");
        send(worker,0,"InvalidState()");
        this.applyPolicy(false);
        this.verify(holders);
        mode(true);
        uint256 next=vault.group(bucket).updated+interval;
        vm.warp(next-1);
        refresh();
        require(!strategyView.rebalanceReady(bucket),"early pending change");
        send(worker,1,"InvalidState()");
        vm.warp(next);
        require(strategyView.rebalanceReady(bucket),"due pending change");
        // External order flow during the second wait changes both spot and mix.
        (uint160 price,,,)=stateView.getSlot0(pool);
        vm.prank(TRADER);
        require(Checks(address(zzz)).approve(address(actor),10000000 ether),"allowance");
        vm.prank(TRADER);
        actor.moveTo(price*1022/1000,10000000 ether);
        vm.warp(next+173);
        refresh();
        this.applyPolicy(true);
        this.verify(holders);
        send(worker,1,"InvalidState()");
        require(refused==4,"checks");
        emit log_named_uint("refusals",refused);
        emit log_named_uint("geometry",control.geometryRevision(pool));
    }
}
