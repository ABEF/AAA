// Synthetic burn faults affect only the burn selector, never the successful path.
interface Lab {
    struct Log { bytes32[] topics; bytes data; address emitter; }
    function etch(address,bytes calldata) external;
    function deal(address,uint256) external;
    function mockCall(address,bytes calldata,bytes calldata) external;
    function mockFunction(address,address,bytes calldata) external;
    function mockCallRevert(address,bytes calldata,bytes calldata) external;
    function clearMockedCalls() external;
    function expectCall(address,bytes calldata) external;
    function recordLogs() external;
    function getRecordedLogs() external returns(Log[] memory);
    function record() external;
    function accesses(address) external returns(bytes32[] memory,bytes32[] memory);
}
interface Read {
    function burn(uint256) external;
    function totalEligible() external view returns(uint256);
    function module(bytes32) external view returns(address);
    function poolManager() external view returns(address);
    function positionManager() external view returns(address);
    function getPositionLiquidity(uint256) external view returns(uint128);
    function spot(bytes32) external view returns(uint160);
    function zzz() external view returns(address);
    function totalSupply() external view returns(uint256);
    function accounted(address) external view returns(uint256);
    function dust(uint256,address) external view returns(uint256);
    function compoundBalance(uint256,address) external view returns(uint256);
    function buybackBalance(address) external view returns(uint256);
    function operatingTradeUSD() external view returns(uint256);
    function setOperatingTradeUSD(uint256) external;
    function execute(address,uint256,bytes32,uint256) external;
}
// Fixture ZZZ balance slot 0, supply slot 2. Verify each fault independently.
contract FaultBurn {
    mapping(address=>uint256) private balance;
    uint256 private reserved;
    uint256 private supply;
    function burn(uint256 n) external {
        uint256 mode = address(0xb171).balance;
        if(mode==3) --n;
        if(mode!=1) balance[msg.sender]-=n;
        if(mode!=2) supply-=n;
    }
}

contract MaximumTest {
    Lab constant lab = Lab(address(uint160(uint256(keccak256("hevm cheat code")))));
    Read fees;
    Read buy;
    address core;
    bytes32 pool;
    uint256 rollbacks;
    bytes4 constant BURN = bytes4(keccak256("burn(uint256)"));

    function _snapshot() private view returns(bytes32) {
        bytes32 a=keccak256(abi.encode(Read(ZZZ).totalSupply(),Read(address(s.liquidity)).spot(pool),
            s.liquidity.executionPortfolioFingerprint(8)));
        for(uint256 i;i<2;++i){
            address token=i==0?address(0):ZZZ;
            a=keccak256(abi.encode(a,fees.accounted(token),fees.buybackBalance(token),
                _cash(token,address(fees)),_cash(token,address(buy)),_cash(token,core)));
        }
        return a;
    }
    function _cash(address token,address actor) private view returns(uint256) {
        return token==address(0)?actor.balance:I(token).balanceOf(actor);
    }
    function _protected() private view returns(bytes32) {
        bytes32 a=keccak256(abi.encode(s.vault.group(bucket),s.vault.bucketTotalShares(bucket),
            s.liquidity.secondaryId(8),s.migration.custodyEpoch(bucket)));
        address pm=Read(address(s.liquidity)).positionManager();
        for(uint256 id=8;id<=9;++id){
            uint128 depth=Read(pm).getPositionLiquidity(id);
            require(depth!=0 && I(pm).ownerOf(id)==address(s.vault),"portfolio");
            a=keccak256(abi.encode(a,id,depth));
        }
        for(uint256 i;i<2;++i) {
            address t=i==0?address(0):ZZZ;
            uint256 other=fees.dust(bucket,t)+fees.compoundBalance(bucket,t);
            uint256 cash=_cash(t,address(fees));
            require(fees.accounted(t)==other+fees.buybackBalance(t) && cash>=fees.accounted(t),"coverage");
            a=keccak256(abi.encode(a,fees.compoundBalance(bucket,t),other,cash-fees.accounted(t),
                s.rewards.liabilities(t),_cash(t,address(s.rewards)),_cash(t,address(s.vault))));
        }
        for(uint256 i;i<65;++i) {
            address t=s.royalty.assets(i);
            a=keccak256(abi.encode(a,t,s.royalty.liabilities(t),_cash(t,address(s.royalty))));
        }
        return a;
    }
    function _reject(address sender,address t,uint256 n,bytes4 errorCode) private {
        bytes32 h=_snapshot();
        vm.prank(sender);
        (bool ok,bytes memory err)=address(buy).call{gas:BOUND}(abi.encodeCall(Read.execute,(t,n,pool,block.timestamp+100)));
        require(!ok && err.length==4 && bytes4(err)==errorCode,"wrong refusal");
        require(h==_snapshot(),"rollback");
        ++rollbacks;
    }
    function _settle(address t,uint256 n) private returns(uint256 burned) {
        uint256 x=fees.accounted(t);
        uint256 r=fees.buybackBalance(t);
        uint256 cash=_cash(t,address(fees));
        address other=t==ZZZ?address(0):ZZZ;
        uint256 reserve=fees.buybackBalance(other);
        uint256 native=core.balance;
        uint256 tokens=I(ZZZ).balanceOf(core);
        uint256 supply=Read(ZZZ).totalSupply();
        uint256 z=I(ZZZ).balanceOf(address(buy));
        uint256 e=address(buy).balance;
        lab.recordLogs();
        vm.prank(gov);
        buy.execute{gas:BOUND}(t,n,pool,block.timestamp+100);
        Lab.Log[] memory logs=lab.getRecordedLogs();
        burned=supply-Read(ZZZ).totalSupply();
        require(burned>0 && (t==ZZZ?burned==n:tokens-I(ZZZ).balanceOf(core)==burned),"burn size");
        require(core.balance==native+(t==ZZZ?0:n) && (t!=ZZZ||tokens==I(ZZZ).balanceOf(core)),"market delta");
        require(I(ZZZ).balanceOf(address(buy))==z && address(buy).balance==e,"buyback residue");
        require(x-fees.accounted(t)==n && r-fees.buybackBalance(t)==n && cash-_cash(t,address(fees))==n
            && fees.buybackBalance(other)==reserve,"reserve debit");
        uint256 found;
        for(uint256 i;i<logs.length;i++){
            if(logs[i].emitter!=address(buy)) continue;
            require(logs[i].topics.length==2 && logs[i].topics[0]==keccak256("BoughtAndBurned(address,uint256,uint256)")
                && logs[i].topics[1]==bytes32(uint256(uint160(t)))
                && keccak256(logs[i].data)==keccak256(abi.encode(n,burned)),"receipt");
            ++found;
        }
        require(found==1,"one burn event");
    }
    error Probe(uint256 debit,uint256 supply);
    // Observe the injected behavior with a sacrificial call whose frame always reverts.
    function witness(uint256 n) external {
        require(msg.sender==address(this),"self");
        uint256 beforeBalance=I(ZZZ).balanceOf(address(fees));
        uint256 beforeSupply=Read(ZZZ).totalSupply();
        vm.prank(address(fees));
        Read(ZZZ).burn(n);
        revert Probe(beforeBalance-I(ZZZ).balanceOf(address(fees)),beforeSupply-Read(ZZZ).totalSupply());
    }
    function _witness(uint256 n,uint256 debit,uint256 supply) private {
        bytes32 h=_snapshot();
        (bool ok,bytes memory err)=address(this).call(abi.encodeCall(this.witness,(n)));
        require(!ok && keccak256(err)==keccak256(abi.encodeWithSelector(Probe.selector,debit,supply)),"fault control");
        require(h==_snapshot(),"probe rollback");
    }
    function testMaximum() public {
        _prepare();
        fees=Read(address(s.fees));
        buy=Read(Read(address(s.access)).module(keccak256("ZZZBuyback")));
        core=Read(address(s.liquidity)).poolManager();
        pool=s.vault.group(bucket).pool;
        require(buy.zzz()==ZZZ && ZZZ.codehash==0x3d5ba33c3a94f655c16348011ff2c72f6ce8085239454ce4a6c4bf284e84a597,"token");
        require(Read(address(s.members)).totalEligible()==1000,"population");
        uint256 eth=fees.buybackBalance(address(0))/100;
        uint256 z=fees.buybackBalance(ZZZ)/100;
        require(eth>0 && z>1,"reserve");
        uint256 limit=buy.operatingTradeUSD();
        bytes32 guard=_protected();
        lab.record();
        _reject(address(0xb170),ZZZ,z,bytes4(keccak256("Unauthorized()")));
        vm.prank(gov);
        buy.setOperatingTradeUSD(0);
        _reject(gov,ZZZ,z,bytes4(keccak256("InvalidAmount()")));
        _reject(gov,address(0),eth,bytes4(keccak256("InvalidAmount()")));
        vm.prank(gov);
        buy.setOperatingTradeUSD(limit);
        // A stale request for one unit more than the reserve must fail even
        // while dust and compound backing make the transfer affordable.
        for(uint256 i;i<2;++i){
            address t=i==0?address(0):ZZZ;
            uint256 over=fees.buybackBalance(t)+1;
            require(_cash(t,address(fees))>=over,"require other backing");
            lab.expectCall(address(fees),abi.encodeWithSignature("releaseBuyback(address,uint256)",t,over));
            _reject(gov,t,over,bytes4(keccak256("InvalidAmount()")));
        }
        bytes memory swap=abi.encodePacked(bytes4(keccak256("swap(bytes32,bool,uint256,uint256,uint256)")),abi.encode(pool,true,eth));
        lab.expectCall(address(s.liquidity),swap);
        lab.mockCallRevert(address(s.liquidity),swap,hex"aabbccdd");
        _reject(gov,address(0),eth,0xaabbccdd);
        lab.clearMockedCalls();
        lab.mockCall(ZZZ,abi.encodePacked(BURN),bytes(""));
        _witness(z,0,0);
        lab.expectCall(ZZZ,abi.encodePacked(BURN));
        _reject(gov,address(0),eth,bytes4(keccak256("InvalidState()")));
        _reject(gov,ZZZ,z,bytes4(keccak256("InvalidState()")));
        lab.clearMockedCalls();
        lab.mockCallRevert(ZZZ,abi.encodePacked(BURN),hex"ddeeff00");
        _reject(gov,address(0),eth,0xddeeff00);
        _reject(gov,ZZZ,z,0xddeeff00);
        lab.clearMockedCalls();
        emit log_named_uint("ETH input",eth);
        emit log_named_uint("ETH burned ZZZ",_settle(address(0),eth));
        emit log_named_uint("direct burned ZZZ",_settle(ZZZ,z));
        // Forge's mockFunction is persistent in this harness. Only install it
        // after exercising both unmodified success paths.
        lab.etch(address(0xb171),type(FaultBurn).runtimeCode);
        lab.mockFunction(ZZZ,address(0xb171),abi.encodePacked(BURN));
        for(uint256 mode=1;mode<=3;++mode){
            lab.deal(address(0xb171),mode);
            _witness(z,mode==1?0:mode==3?z-1:z,mode==2?0:mode==3?z-1:z);
            _reject(gov,address(0),eth,bytes4(keccak256("InvalidState()")));
            _reject(gov,ZZZ,z,bytes4(keccak256("InvalidState()")));
        }
        require(guard==_protected() && rollbacks==16 && buy.operatingTradeUSD()==limit,"protected ledgers");
        (,bytes32[] memory writes)=lab.accesses(address(fees));
        require(writes.length>0,"record control");
        address[6] memory books=[address(s.members),address(s.vault),address(s.nft),address(s.rewards),address(s.royalty),address(s.migration)];
        for(uint256 i;i<books.length;i++){
            (,writes)=lab.accesses(books[i]);
            require(writes.length==0,"protected write");
        }
        emit log_named_uint("rollbacks",rollbacks);
    }
