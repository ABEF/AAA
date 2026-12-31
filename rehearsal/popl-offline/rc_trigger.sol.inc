// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
INTERFACES
interface Clock {function getBlockTimestamp() external view returns(uint256);}
interface Confirmation {
    function marketSides(uint256) external view returns(uint8,uint8);
    function duration() external view returns(uint32);
    function maxObservationGap() external view returns(uint32);
    function requireReferenceExit() external view returns(bool);
    function observations(uint256) external view returns(bytes32,uint64,uint64,uint8);
    function observe(uint256) external returns(bool);
    function thresholdBps() external view returns(uint16);
    function rangeUpdatePending(uint256) external view returns(bool);
}
contract TriggerReview {
    DECLARATIONS
    Confirmation constant c=Confirmation(address(confirmation));
    uint8 constant side=DIRECTION;
    HELPERS

    // Independent inverse-price arithmetic at the actual rounded ticks of this
    // fixture. Keep one basis point of threshold distance on either side.
    function target(uint256 fraction) private view returns(uint160) {
        Position memory p=vault.group(bucket);
        (int24 low,int24 high)=Checks(address(liquidity)).ticks(p.main);
        require(low>0 && low<high && high<200000,"fixture tick bounds");
        uint256 tick=uint24(side==1?low:high);
        uint256 base=uint256(1e28)*10000/10001;
        uint256 edge=1e28;
        for(;tick!=0;tick>>=1){
            if(tick&1==1)edge=edge*base/1e28;
            base=base*base/1e28;
        }
        uint256 q=1<<96;
        uint256 center=1e28*q/p.center*q/p.center;
        uint256 desired=(fraction*edge+(10000-fraction)*center)/10000;
        uint256 lo=1;
        uint256 hi=1<<128;
        while(hi-lo>1){
            uint256 mid=(hi+lo)/2;
            if(1e28*q/mid*q/mid>=desired)lo=mid;
            else hi=mid;
        }
        return uint160(lo);
    }
    function trade(uint160 dest) private {
        (uint160 initial,,,)=stateView.getSlot0(pool);
        require((side==1 && dest<initial)||(side==2 && dest>initial),"external direction");
        // Separate bounded external fills, without editing market storage.
        uint256 n=4;
        for(uint256 i=1;i<=n;++i){
            uint160 end=uint160((initial*(n-i)+dest*i)/n);
            if(side==1){
                vm.prank(TRADER);
                actor.moveTo{value:8000 ether}(end,8000 ether);
            }else{
                vm.prank(TRADER);
                require(Checks(address(zzz)).approve(address(actor),10000000 ether),"trade allowance");
                vm.prank(TRADER);
                actor.moveTo(end,10000000 ether);
            }
            (uint160 now_,,,)=stateView.getSlot0(pool);
            require(now_==end,"fill");
        }
        (,int24 tick,,)=stateView.getSlot0(pool);
        (int24 a,int24 b)=Checks(address(liquidity)).ticks(vault.group(bucket).main);
        require(a<=tick && tick<b,"main still active");
    }
    function prices(uint160 price) private {
        int256 z=int256(uint256(2000 ether)*(1<<96)/price*(1<<96)/price);
        set(ethA,2000 ether);set(ethB,2000 ether);set(zzzA,z);set(zzzB,z);
    }
    function sample(uint8 spot,uint8 ref,uint256 first,bool ready) private returns(bytes32 id){
        (uint8 a,uint8 b)=c.marketSides(bucket);
        require(a==spot && b==ref,"distance");
        require(!Confirmation(address(strategy)).rangeUpdatePending(bucket),"manual exception");
        vm.prank(worker);
        require(c.observe(bucket)==ready && strategyView.rebalanceReady(bucket)==ready,"readiness");
        (bytes32 key,uint64 start,uint64 last,uint8 s)=c.observations(bucket);
        if(start!=first){
            emit log_named_uint("expected first",first);
            emit log_named_uint("actual first",start);
            emit log_named_uint("actual last",last);
            emit log_named_uint("now",Clock(address(vm)).getBlockTimestamp());
            revert("window start");
        }
        if(first==0)require(key==0 && last==0 && s==0,"reset");
        else require(key!=0 && last==Clock(address(vm)).getBlockTimestamp() && s==side,"evidence");
        return key;
    }
    function testMaximum() public {
        FIXTURE
        require(interval==43200 && c.duration()==600 && c.maxObservationGap()==300 &&
            c.requireReferenceExit() && Confirmation(address(policy)).thresholdBps()==8500,"timing policy");
        require(control.enabled(pool) && strategy.rangeOrientation(pool)==1,"policy");
        uint160 inside=target(8499);
        uint160 outside=target(8501);
        trade(inside);
        prices(outside);
        sample(0,side,0,false);
        trade(outside);
        uint256 origin=Clock(address(vm)).getBlockTimestamp();
        sample(side,side,origin,false);
        vm.warp(origin+240);
        prices(inside);
        sample(side,0,0,false);
        send(worker,1,"InvalidState()");
        vm.warp(origin+480);
        prices(outside);
        uint256 start=origin+480;
        bytes32 id=sample(side,side,start,false);
        vm.warp(start+300);
        prices(outside);
        require(sample(side,side,start,false)==id,"maximum gap");
        vm.warp(start+601);
        prices(outside);
        require(!strategyView.rebalanceReady(bucket),"expired");
        send(worker,1,"InvalidState()");
        start+=601;
        require(sample(side,side,start,false)==id,"gap reset");
        for(uint256 i=1;i<=2;++i){
            vm.warp(start+240*i);
            prices(outside);
            require(sample(side,side,start,false)==id,"renew");
        }
        vm.warp(start+599);
        prices(outside);
        send(worker,1,"InvalidState()");
        vm.warp(start+600);
        require(sample(side,side,start,true)==id,"maturity");
        vm.warp(start+713);
        prices(inside);
        send(worker,1,"InvalidState()");
        sample(side,0,0,false);
        vm.warp(start+720);
        start+=720;
        for(uint256 i=0;i<4;++i){
            vm.warp(start+(i==3?600:240*i));
            prices(outside);
            require(sample(side,side,start,i==3)==id,"recovery");
        }
        vm.warp(start+900);
        prices(outside);
        this.applyPolicy(true);
        this.verify(holders);
        send(worker,1,"InvalidState()");
        require(refused==5,"checks");
        emit log_named_uint("refusals",refused);
        emit log_named_uint("inside",inside);
        emit log_named_uint("outside",outside);
        emit log_named_uint("side",side);
    }
}
