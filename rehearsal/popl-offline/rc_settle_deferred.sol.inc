// Continue from the exact four-paid branch. Do not retry the alternate gas policy.
    struct Expected {uint256 eth; uint256 zzzAmount; bool known;}
    mapping(address=>Expected) private expected;
    uint256 maxBatch;
    uint256 fallbackCalls;
    uint256 autoCalls;

    function _expect(address to,uint256 id) private {
        (uint256 e,uint256 z,bool allocated,bool paid)=migration.principalOf(id);
        require(allocated && !paid && e>0 && z>0,"not unpaid");
        Expected storage b=expected[to];
        if(!b.known) {
            b.eth=to.balance;
            b.zzzAmount=zzz.balanceOf(to);
            b.known=true;
        }
        b.eth+=e;
        b.zzzAmount+=z;
    }
    function _balance(address to) private view {
        Expected memory b=expected[to];
        require(b.known && to.balance==b.eth && zzz.balanceOf(to)==b.zzzAmount,"recipient delta");
    }
    function _inventory(bool complete) private view returns(bytes32 digest) {
        uint256 totalE;
        uint256 totalZ;
        for(uint256 i=1;i<=1000;i++){
            uint256 id=nft.tokenAtOrdinal(i);
            (uint256 e,uint256 z,bool allocated,bool paid)=migration.principalOf(id);
            require(allocated && e>0 && z>0 && paid==complete,"row");
            (uint256 ce,uint256 cz)=migration.claimablePrincipal(id);
            require(ce==(paid?0:e) && cz==(paid?0:z),"amounts");
            digest=keccak256(abi.encode(digest,i,id,vault.sharesOf(id),royalties.weightOf(id),e,z));
            totalE+=e;
            totalZ+=z;
        }
        if(!complete)_backed(totalE,totalZ);
        else _backed(0,0);
    }
    function _ownerClaim(uint256 id,address wallet) private {
        require(nft.ownerOf(id)==wallet,"claim wallet");
        _expect(RECIPIENT,id);
        uint256 e=migration.remainingETH();
        uint256 z=migration.remainingZZZ();
        vm.recordLogs();
        vm.prank(CONTROLLER);
        ClaimWallet(wallet).fallbackClaim{gas:12000000}(id);
        Vm.Log[] memory logs=vm.getRecordedLogs();
        uint256 count;
        for(uint256 j;j<logs.length;j++)if(logs[j].emitter==address(migration)){
            _payment(id,wallet,RECIPIENT,false,logs[j]);
            ++count;
        }
        require(count==1,"owner event");
        (uint256 de,uint256 dz,,)=migration.principalOf(id);
        _backed(e-de,z-dz);
        _balance(RECIPIENT);
        vm.prank(CONTROLLER);
        (bool ok,)=wallet.call(abi.encodeCall(ClaimWallet.fallbackClaim,(id)));
        require(!ok,"repeat owner payment");
        ++fallbackCalls;
    }
    function _page(uint256[] memory page) private {
        uint256 e=migration.remainingETH();
        uint256 z=migration.remainingZZZ();
        for(uint256 i;i<page.length;++i){
            _expect(nft.ownerOf(page[i]),page[i]);
            (uint256 de,uint256 dz,,)=migration.principalOf(page[i]);
            e-=de;
            z-=dz;
        }
        address gov=access.governance();
        vm.recordLogs();
        vm.prank(gov);
        uint256 start=gasleft();
        uint256 n=migration.distributePrincipal{gas:24000000}(page);
        uint256 used=start-gasleft();
        require(n==page.length && used*125<=24000000*100,"page");
        _events(page,n,0,n);
        _backed(e,z);
        for(uint256 i;i<page.length;i++)_balance(nft.ownerOf(page[i]));
        if(used>maxBatch)maxBatch=used;
        autoCalls+=n;
    }
    function _settle(uint256[] memory ids) private {
        uint256[] memory unpaid=new uint256[](28);
        for(uint256 i;i<27;i++)unpaid[i]=ids[i+2];
        unpaid[27]=ids[31];
        _run(unpaid,0,"still deferred");
        _events(unpaid,28,0,0);
        require(_ledger()==PRIOR_LEDGER,"retry changed backing");

        // Fourteen affected holders elect to move their NFT to the same new owner.
        uint256[] memory transferred=new uint256[](14);
        for(uint256 i=2;i<=15;i++){
            vm.prank(CONTROLLER);
            ClaimWallet(account(i)).transfer(ids[i]);
            require(nft.ownerOf(ids[i])==NEW_HOLDER,"owner change");
            vm.prank(CONTROLLER);
            (bool ok,)=account(i).call(abi.encodeCall(ClaimWallet.fallbackClaim,(ids[i])));
            require(!ok,"old owner after transfer");
            transferred[i-2]=ids[i];
        }
        _page(transferred);
        // The other fourteen, including the permanently rejecting wallet,
        // authorize a compatible shared recipient instead of a sale/transfer.
        for(uint256 i=16;i<29;i++)_ownerClaim(ids[i],account(i));
        _ownerClaim(ids[31],account(31));
        for(uint256 i;i<32;i++){
            address a=account(i);
            address who=(i>=1 && i<=15)?NEW_HOLDER:a;
            require(nft.ownerOf(ids[i])==who,"owner after claim");
            if(i==29 || i==30)_check(ids[i],a,true);
            else require(a.balance==0 && zzz.balanceOf(a)==0,"failed receiver kept payment");
        }
        _run(ids,0,"settled replay");
        _events(ids,0,0,0);
        _balance(RECIPIENT);
        _balance(NEW_HOLDER);
        emit log_named_bytes32("first page settled",_ledger());
    }
    function _finish(uint256[] memory ids,bytes32 rights,bytes32 inventory,bytes32 gasTerms) private {
        for(uint256 i=33;i<=1000;i+=32){
            uint256[] memory page=new uint256[](i+31>1000?1001-i:32);
            for(uint256 j;j<page.length;++j)page[j]=nft.tokenAtOrdinal(i+j);
            _page(page);
        }
        require(autoCalls==982 && fallbackCalls==14,"continuation");
        require(_inventory(true)==inventory && _rights(ids)==rights,"terminal rights");
        require(access.paused() && migration.exitPhase()==3 && _terms()==gasTerms,"change to controls");
        emit log_named_uint("max continuation page",maxBatch);
        emit log_named_uint("continuation distribution",autoCalls);
        emit log_named_uint("continuation fallback",fallbackCalls);
        emit log_named_uint("remaining ETH",migration.remainingETH());
        emit log_named_uint("remaining ZZZ",migration.remainingZZZ());
        emit log_named_bytes32("inventory",inventory);
        emit log_named_bytes32("paid ledger",_ledger());
    }
    function _terms() private view returns(bytes32) {
        (uint32 g,uint32 f,uint32 r,uint64 rev)=policy.gasPolicy();
        return keccak256(abi.encode(g,f,r,rev));
    }
    bytes32 constant PRIOR_LEDGER=PRIOR_PIN;
    function testMaximum() public {
        RECREATE
        bytes32 gasTerms=_terms();
        bytes32 inventory=_inventory(false);
        emit log_named_uint("opening ETH",migration.remainingETH());
        emit log_named_uint("opening ZZZ",migration.remainingZZZ());
        _defaults(ids);
        _unchanged(ids);
        require(_ledger()==PRIOR_LEDGER,"prior outcome");
        _settle(ids);
        _finish(ids,rights,inventory,gasTerms);
    }
}
