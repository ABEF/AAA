    NavVm constant probe=NavVm(address(vm));
    Inventory constant physical=Inventory(address(liquidity));
    function emitMark(string memory name) private {
        Position memory p=vault.group(bucket);
        require(p.main==main && liquidity.secondaryId(main)==residual,"portfolio");
        (uint160 spot,,,)=stateView.getSlot0(p.pool);
        emit log_named_uint(string.concat(name," spot"),spot);
        emit log_named_uint(string.concat(name," supply"),vault.bucketTotalShares(bucket));
        emit log_named_uint(string.concat(name," shares"),vault.sharesOf(id));
        emit log_named_uint(string.concat(name," idle0"),p.idleETH);
        emit log_named_uint(string.concat(name," idle1"),p.idleZZZ);
        emit log_named_uint(string.concat(name," reserve0"),fees.compoundBalance(bucket,address(0)));
        emit log_named_uint(string.concat(name," reserve1"),fees.compoundBalance(bucket,address(zzz)));
        (uint256 t0,uint256 t1)=physical.portfolioAmounts(main);
        emit log_named_uint(string.concat(name," amount0"),t0);
        emit log_named_uint(string.concat(name," amount1"),t1);
        for(uint256 j;j<2;++j) {
            uint256 leg=j==0?main:residual;
            (Key memory k,uint256 info)=Inventory(address(positions)).getPoolAndPositionInfo(leg);
            require(k.a==address(0) && k.b==address(zzz) && keccak256(abi.encode(k))==p.pool,"key");
            (int24 a,int24 b)=physical.ticks(leg);
            require(a==int24(uint24(info>>8)) && b==int24(uint24(info>>32)) && a<b,"ticks");
            string memory prefix=string.concat(name,j==0?" main":" residual");
            emit log_named_uint(string.concat(prefix," lower"),uint256(int256(a)+887272));
            emit log_named_uint(string.concat(prefix," upper"),uint256(int256(b)+887272));
            emit log_named_uint(string.concat(prefix," L"),lp(leg));
        }
    }
    function checkReceipts(string memory label) private {
        Recorded[] memory logs=probe.getRecordedLogs();
        uint256 n;
        uint256 seen;
        for(uint256 i;i<logs.length;++i) {
            Recorded memory e=logs[i];
            if(e.topics.length==0)continue;
            bytes32 sig=e.topics[0];
            if(e.emitter==address(vault) && sig==keccak256("FeesCollected(uint256,uint256,uint256)")){
                require(e.topics.length==2 && uint256(e.topics[1])==bucket && n<2,"harvest event");
                (uint256 a,uint256 b)=abi.decode(e.data,(uint256,uint256));
                emit log_named_uint(string.concat(label,n==0?" prior0":" balancing0"),a);
                emit log_named_uint(string.concat(label,n==0?" prior1":" balancing1"),b);
                ++n;
            }else if(e.emitter==address(vault) && sig==keccak256("SharesAdded(uint256,uint256,uint256,uint256)")){
                require(e.topics.length==3 && uint256(e.topics[1])==id && uint256(e.topics[2])==bucket && seen==1,"issue event");
                (uint256 minted,uint256 net)=abi.decode(e.data,(uint256,uint256));
                emit log_named_uint(string.concat(label," minted"),minted);
                emit log_named_uint(string.concat(label," net"),net);
                ++seen;
            }else if(e.emitter==address(pricing) && sig==keccak256("ContributionVerified(uint256,uint256,uint256,uint256,uint256,uint256,uint160,bytes32)")){
                require(e.topics.length==3 && uint256(e.topics[1])==id && uint256(e.topics[2])==bucket && seen==0 && n==2,"pricing event");
                (uint256 paid,uint256 upper,uint256 added,uint256 value,uint160 mark,bytes32 basis)=
                    abi.decode(e.data,(uint256,uint256,uint256,uint256,uint160,bytes32));
                require(basis!=0,"empty basis");
                emit log_named_uint(string.concat(label," gross"),paid);
                emit log_named_uint(string.concat(label," upper"),upper);
                emit log_named_uint(string.concat(label," deployed"),added);
                emit log_named_uint(string.concat(label," verified"),value);
                emit log_named_uint(string.concat(label," mark"),mark);
                ++seen;
            }
        }
        require(n==2 && seen==2,"missing logs");
    }
    function submit(Request memory q) private {
        bytes memory data=abi.encodeCall(Extra.executeReviewed,(q,300,policy.entryFingerprint()));
        vm.prank(owner);
        (bool ok,bytes memory res)=address(entry).call{gas:32000000,value:q.token==address(0)?q.amount:0}(data);
        require(ok && res.length==0,"execute");
    }
    function act(string memory label,bool growth,uint256 excessETH,uint256 excessZZZ) private {
        bytes32 pool=pools.contributionPool();
        Position memory previous=vault.group(bucket);
        uint256 old=vault.contributionUSD(id);
        (uint160 spot,,,)=stateView.getSlot0(pool);
        uint160 next=spot-spot/100000;
        vm.prank(address(uint160(TRADER)));
        actor.moveTo{value:8000 ether}(next,8000 ether);
        (spot,,,)=stateView.getSlot0(pool);
        require(spot==next,"outside fill");
        Request memory q=Request(id,pool,growth?address(zzz):address(0),growth?rawAmount(11 ether):0.055 ether,
                                  1,block.timestamp+240,growth);
        uint256 allowance=coin.allowance(owner,address(entry));
        if(growth){
            vm.prank(owner);
            require(coin.approve(address(entry),q.amount),"allowance");
            require(coin.allowance(owner,address(entry))==q.amount,"chosen approval");
        }else{
            require(allowance!=0,"fixture prior approval");
        }
        uint256 cash=owner.balance;
        uint256 tokens=zzz.balanceOf(owner);
        uint128 initial=lp(main);
        uint256 snap=vm.snapshotState();
        submit(q);
        q.floor=lp(main)-initial;
        require(q.floor>1 && vm.revertToState(snap) && lp(main)==initial,"discard preview");
        emitMark(string.concat(label," before"));
        emit log_named_uint(string.concat(label," input"),q.amount);
        probe.recordLogs();
        submit(q);
        checkReceipts(label);
        emitMark(string.concat(label," after"));
        Position memory p=vault.group(bucket);
        require(p.updated==previous.updated && p.center==previous.center && p.pool==pool &&
                lp(main)==initial+q.floor && royalty.activationOrdinal(id)==1000,"entry shape");
        require(p.deposit>previous.deposit && vault.contributionUSD(id)-old==p.deposit-previous.deposit,"credit");
        emit log_named_uint(string.concat(label," credit"),p.deposit-previous.deposit);
        require(nft.ownerOf(id)==owner && coin.allowance(owner,address(entry))==(growth?0:allowance) &&
                owner.balance+(growth?0:q.amount)==cash && zzz.balanceOf(owner)+(growth?q.amount:0)==tokens,"payment");
        require(address(vault).balance==p.idleETH+excessETH && zzz.balanceOf(address(vault))==p.idleZZZ+excessZZZ,"unallocated");
    }
    function branch(string memory label,uint256 cash,uint256 tokens) private {
        if(cash!=0)probe.deal(address(vault),address(vault).balance+cash);
        if(tokens!=0){
            vm.prank(gov);
            require(coin.transfer(address(vault),tokens),"transfer surplus");
        }
        bytes32 rights=holderSet(999);
        act(string.concat(label," activate"),false,cash,tokens);
        require(holderSet(1000)==rights,"original ownership");
        address next=address(0xd0110);
        vm.prank(owner);
        Inventory(address(nft)).transferFrom(owner,next,id);
        owner=next;
        uint256 growthFunds=rawAmount(15 ether);
        vm.prank(gov);
        require(coin.transfer(owner,growthFunds),"growth funds");
        act(string.concat(label," grow"),true,cash,tokens);
        require(holderSet(1000)==rights,"old shares after growth");
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        vm.warp(1796866085);
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        gov=access.governance();
        bucket=vault.bucketAt(0);
        main=vault.group(bucket).main;
        residual=liquidity.secondaryId(main);
        id=nft.tokenAtOrdinal(1000);
        owner=nft.ownerOf(id);
        require(vault.sharesOf(id)==0 && residual!=0 && owner!=gov,"setup");
        probe.deal(owner,1 ether);
        for(uint256 j;j<2;++j){
            address token=j==0?address(0):address(zzz);
            (uint256 low,uint256 high,)=oracle.priceBounds(token);
            require(low==high && oracle.tokenDecimals(token)==18,"scale");
            emit log_named_uint(j==0?"eth":"zzz",low);
        }
        uint256 snap=vm.snapshotState();
        branch("plain",0,0);
        require(vm.revertToState(snap) && vault.sharesOf(id)==0 && owner==nft.ownerOf(id),"restore");
        branch("extra",1 ether,100 ether);
    }
}
struct Recorded {bytes32[] topics; bytes data; address emitter;}
interface NavVm {
    function deal(address,uint256) external;
    function recordLogs() external;
    function getRecordedLogs() external returns(Recorded[] memory);
}
interface Inventory {
    function ticks(uint256) external view returns(int24,int24);
    function portfolioAmounts(uint256) external view returns(uint256,uint256);
    function getPoolAndPositionInfo(uint256) external view returns(Key memory,uint256);
    function transferFrom(address,address,uint256) external;
}
