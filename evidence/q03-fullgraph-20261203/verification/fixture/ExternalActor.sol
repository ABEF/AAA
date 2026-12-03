// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// PRIVATE FIXTURE ONLY. Interface-only external liquidity/trading actor. Its
// funds and positions belong to the fixture operator, never PoPL NFT holders.
// This does not qualify public market depth, pricing independence or a provider.
struct ActorPoolKey { address currency0; address currency1; uint24 fee; int24 tickSpacing; address hooks; }
struct ActorLiquidity { int24 tickLower; int24 tickUpper; int256 liquidityDelta; bytes32 salt; }
struct ActorSwap { bool zeroForOne; int256 amountSpecified; uint160 sqrtPriceLimitX96; }

interface ActorCore {
    function unlock(bytes calldata) external returns (bytes memory);
    function modifyLiquidity(ActorPoolKey calldata, ActorLiquidity calldata, bytes calldata)
        external returns (int256 callerDelta, int256 feesAccrued);
    function swap(ActorPoolKey calldata, ActorSwap calldata, bytes calldata) external returns (int256);
    function sync(address) external;
    function settle() external payable returns (uint256);
    function take(address,address,uint256) external;
}
interface ActorState {
    function poolManager() external view returns(address);
    function getSlot0(bytes32) external view returns(uint160,int24,uint24,uint24);
}
interface ActorPositions {
    function poolManager() external view returns(address);
    function permit2() external view returns(address);
}
interface ActorToken {
    function balanceOf(address) external view returns(uint256);
    function transfer(address,uint256) external returns(bool);
    function transferFrom(address,address,uint256) external returns(bool);
}

contract Q03ExternalActor20261203 {
    address public constant CORE=0x8366a39CC670B4001A1121B8F6A443A643e40951;
    address public constant POSM=0x58daec3116aae6D93017bAAea7749052E8a04fA7;
    address public constant STATE=0xF3334192D15450CdD385c8B70e03f9A6bD9E673b;
    address public constant PERMIT2=0x000000000022D473030F116dDEE9F6B43aC78BA3;
    address public constant ZZZ=0x7dbf38976f6D3b9c529e7D9484A71898B409eE6a;
    address public immutable owner;
    ActorPoolKey private key;
    bytes32 public pool;
    bool private busy;
    bytes32 private pending;
    uint256 private budget0;
    uint256 private budget1;
    uint256 private spent0;
    uint256 private spent1;
    error InvalidActorState();
    event FixtureAction(bytes32 indexed pool,uint8 operation,int256 amount0,int256 amount1);

    constructor() { owner=msg.sender; _pins(); }
    receive() external payable { if(msg.sender!=CORE)revert InvalidActorState(); }

    function _pins() private view {
        if(block.chainid!=4663 ||
            CORE.codehash!=0xbd3881180b547f5fe817545743cfb4343e96b1bc6640dcd70c106b0066e95626 ||
            POSM.codehash!=0xc873e135dc9aaec88489cfbad146b4cb49d6a32e0d80326377784b7ba17670b2 ||
            STATE.codehash!=0x7d9c591e0956fd89d98feb4ffcfe8bf1f7a62bd485edd979fa21d104b49878a6 ||
            PERMIT2.codehash!=0x5208783f52488f7d3493e5e38311ab707c1d75457fe472a19b0b4d57d66a7fca ||
            ZZZ.codehash!=0x3d5ba33c3a94f655c16348011ff2c72f6ce8085239454ce4a6c4bf284e84a597 ||
            ActorPositions(POSM).poolManager()!=CORE || ActorPositions(POSM).permit2()!=PERMIT2 ||
            ActorState(STATE).poolManager()!=CORE)revert InvalidActorState();
    }

    function configure(uint24 fee,int24 spacing) external returns(bytes32 id) {
        if(msg.sender!=owner || busy || pool!=bytes32(0) || fee>100000 || spacing<=0 || spacing>32767)
            revert InvalidActorState();
        _pins();
        key=ActorPoolKey(address(0),ZZZ,fee,spacing,address(0));
        id=keccak256(abi.encode(key));
        (uint160 price,,,uint24 actualFee)=ActorState(STATE).getSlot0(id);
        if(price==0 || actualFee!=fee)revert InvalidActorState();
        pool=id;
    }

    // max0 is exactly msg.value. max1 is pulled from the owner under an actual
    // ERC20 allowance; neither operation can spend this actor's old prefunds.
    function provide(uint128 liquidity,int24 lower,int24 upper,uint256 max0,uint256 max1)
        external payable returns(int256 amount0,int256 amount1) {
        if(liquidity==0 || liquidity>uint128(type(int128).max) || lower< -887272 || upper>887272 ||
            lower>=upper || key.tickSpacing<=0 || lower%key.tickSpacing!=0 || upper%key.tickSpacing!=0)
            revert InvalidActorState();
        return _run(abi.encode(uint8(1),lower,upper,liquidity),max0,max1);
    }

    function swapExact(bool nativeIn,uint256 amountIn,uint160 limit,uint256 minimumOut)
        external payable returns(int256 amount0,int256 amount1) {
        if(amountIn==0 || amountIn>uint256(type(int256).max))revert InvalidActorState();
        (amount0,amount1)=_run(abi.encode(uint8(2),nativeIn,amountIn,limit),
            nativeIn?amountIn:0,nativeIn?0:amountIn);
        int256 out=nativeIn?amount1:amount0;
        if(out<0 || uint256(out)<minimumOut)revert InvalidActorState();
    }

    // Exact-input upper bound stops at the requested real pool price. Any
    // failure to reach it reverts; no price slot is ever rewritten by this actor.
    function moveTo(uint160 limit,uint256 maximumIn) external payable returns(int256 amount0,int256 amount1) {
        (uint160 beforePrice,,,)=ActorState(STATE).getSlot0(pool);
        if(limit==beforePrice || maximumIn==0 || maximumIn>uint256(type(int256).max))revert InvalidActorState();
        bool nativeIn=limit<beforePrice;
        (amount0,amount1)=_run(abi.encode(uint8(2),nativeIn,maximumIn,limit),
            nativeIn?maximumIn:0,nativeIn?0:maximumIn);
        (uint160 afterPrice,,,)=ActorState(STATE).getSlot0(pool);
        if(afterPrice!=limit)revert InvalidActorState();
    }

    function _run(bytes memory data,uint256 max0,uint256 max1) private returns(int256 a0,int256 a1) {
        if(msg.sender!=owner || busy || pool==bytes32(0) || msg.value!=max0)revert InvalidActorState();
        _pins(); busy=true;
        uint256 nativeBefore=address(this).balance-msg.value;
        uint256 tokenBefore=ActorToken(ZZZ).balanceOf(address(this));
        if(max1!=0 && (!ActorToken(ZZZ).transferFrom(owner,address(this),max1) ||
            ActorToken(ZZZ).balanceOf(address(this))!=tokenBefore+max1))revert InvalidActorState();
        budget0=max0;budget1=max1;spent0=0;spent1=0;pending=keccak256(data);
        (a0,a1)=abi.decode(ActorCore(CORE).unlock(data),(int256,int256));
        if(pending!=bytes32(0))revert InvalidActorState();
        uint256 after0=address(this).balance;uint256 after1=ActorToken(ZZZ).balanceOf(address(this));
        if(after0<nativeBefore || after1<tokenBefore)revert InvalidActorState();
        uint256 refund0=after0-nativeBefore;uint256 refund1=after1-tokenBefore;
        budget0=0;budget1=0;spent0=0;spent1=0;
        if(refund1!=0 && !ActorToken(ZZZ).transfer(owner,refund1))revert InvalidActorState();
        if(refund0!=0) { (bool ok,)=payable(owner).call{value:refund0}("");if(!ok)revert InvalidActorState(); }
        if(address(this).balance<nativeBefore || ActorToken(ZZZ).balanceOf(address(this))<tokenBefore)
            revert InvalidActorState();
        busy=false;
    }

    function unlockCallback(bytes calldata data) external returns(bytes memory) {
        if(msg.sender!=CORE || !busy || pending==bytes32(0) || pending!=keccak256(data))revert InvalidActorState();
        pending=bytes32(0);
        uint8 op=abi.decode(data,(uint8));int256 delta;
        if(op==1) {
            (,int24 lower,int24 upper,uint128 liquidity)=abi.decode(data,(uint8,int24,int24,uint128));
            (delta,)=ActorCore(CORE).modifyLiquidity(key,ActorLiquidity(lower,upper,int256(uint256(liquidity)),bytes32(0)),"");
        } else if(op==2) {
            (,bool nativeIn,uint256 input,uint160 limit)=abi.decode(data,(uint8,bool,uint256,uint160));
            delta=ActorCore(CORE).swap(key,ActorSwap(nativeIn,-int256(input),limit),"");
        } else revert InvalidActorState();
        int256 a0;int256 a1;
        assembly("memory-safe") { a0:=sar(128,delta) a1:=signextend(15,delta) }
        _settle(address(0),a0);_settle(ZZZ,a1);
        emit FixtureAction(pool,op,a0,a1);
        return abi.encode(a0,a1);
    }

    function _settle(address currency,int256 amount) private {
        if(amount>0)ActorCore(CORE).take(currency,address(this),uint256(amount));
        else if(amount<0) {
            uint256 debt=uint256(-amount);
            if(currency==address(0)) {
                spent0+=debt;if(spent0>budget0)revert InvalidActorState();
                ActorCore(CORE).sync(address(0));
                if(ActorCore(CORE).settle{value:debt}()!=debt)revert InvalidActorState();
            } else {
                spent1+=debt;if(spent1>budget1)revert InvalidActorState();
                ActorCore(CORE).sync(currency);
                if(!ActorToken(currency).transfer(CORE,debt) || ActorCore(CORE).settle()!=debt)
                    revert InvalidActorState();
            }
        }
    }
}
