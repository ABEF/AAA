    // Real SaleCapacity helpers, fixed RC1 mint order and new synthetic merkle requests.
    event log_named_uint(string name,uint256 value);
    address constant firstExtra=address(100003);
    address constant secondExtra=address(100004);
    address constant outsider=address(100005);
    uint256 rejected;
    uint256 initialFee;
    uint256 initialCreator;
    uint256 initialDrop;

    function start() private {
        vm.chainId(4663);
        vm.warp(1796257689);
        vm.loadAllocs("private-genesis.json");
        require(address(vault).codehash==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        require(nft.mintedCount()==0 && royalties.mintEnd()==end && royalties.royaltiesOpenAt()==end+3600,"seed");
        initialCreator=creator.balance;
        initialFee=fee.balance;
        initialDrop=drop.balance;
        vm.deal(payer,1 ether);
        vm.deal(team,1 ether);
        vm.deal(allow,1 ether);
        vm.deal(firstExtra,1 ether);
        vm.deal(secondExtra,1 ether);
        vm.deal(outsider,1 ether);
        order=hex"ORDER_BYTES";
    }
    function setup(address target,bytes memory op) private {
        vm.prank(access.governance());
        (bool ok,)=target.call{gas:12000000}(op);
        require(ok,"setup");
    }
    function atTime(uint256 stamp,uint8 phase) private {
        vm.warp(stamp);
        require(book.currentPhase()==phase,"clock");
    }
    function mint(uint8 phase,address buyer,address sender,uint256 qty,uint256 gross,bytes memory op,bool accept) private {
        uint256 sent=sender.balance;
        uint256 beforeStage=book.phaseMinted(phase);
        uint256 beforeLifetime=book.lifetimeMinted(buyer);
        uint256 beforeAL=book.allowlistMinted(buyer);
        uint256 beforeFee=fee.balance;
        uint256 beforeCreator=creator.balance;
        vm.prank(sender);
        (bool ok,bytes memory ret)=drop.call{value:gross,gas:12000000}(op);
        require(ok==accept && (ok ? ret.length==0:ret.length>=4),"call result");
        if(!ok) ++rejected;
        qty=accept ? qty : 0;
        uint256 cost=phase==1 ? 0 : price*qty;
        require(sender.balance+cost==sent && fee.balance==beforeFee+cost/40 &&
            creator.balance==beforeCreator+cost-cost/40 && drop.balance==initialDrop,"payout");
        require(book.phaseMinted(phase)==beforeStage+qty && book.lifetimeMinted(buyer)==beforeLifetime+qty &&
            book.allowlistMinted(buyer)==beforeAL+(phase==2 ? qty:0),"stage");
        for(uint256 i=count+1;i<=count+qty;++i){
            verifyOrdinal(i,phase,buyer);
            require(nft.originalMintRecipient(nft.tokenAtOrdinal(i))==buyer,"original recipient");
        }
        count+=qty;
        require(book.totalMinted()==count && vault.sequence()==count && nft.mintedCount()==count &&
            nft.tokenAtOrdinal(count+1)==0 && book.originalMintRecipient(count+1)==address(0) &&
            !book.minting() && book.activeRecipient()==address(0),"reservation");
    }
    function transfer(uint256 ord,address buyer) private {
        uint256 id=nft.tokenAtOrdinal(ord);
        vm.prank(buyer);
        nft.transferFrom(buyer,outsider,id);
        require(nft.ownerOf(id)==outsider && book.originalMintRecipient(ord)==buyer &&
            nft.originalMintRecipient(id)==buyer && vault.sharesOf(id)==0 && royalties.weightOf(id)==0,"transfer");
    }
    function publicSale(address buyer,uint256 amount,bool accept) private {
        mint(3,buyer,buyer,amount,price*amount,abi.encodeWithSignature("mintPublic(address,address,address,uint256)",
             address(nft),fee,address(0),amount),accept);
    }
    function normal() private {
        DEFAULT_SETUP
        atTime(end-300,0);
        mint(1,team,payer,2,0,hex"FREE_TWO",false);
        atTime(end-299,1);
        mint(1,team,payer,2,1,hex"FREE_TWO",false);
        mint(1,team,outsider,2,0,hex"FREE_TWO",false);
        mint(1,team,payer,2,0,hex"FREE_TWO",true);
        transfer(1,team);
        atTime(end-200,1);
        mint(1,team,payer,2,0,hex"FREE_TWO",false);
        mint(2,allow,payer,1,price,hex"ALLOW_FIRST",false);
        atTime(end-199,2);
        mint(2,allow,payer,1,price-1,hex"ALLOW_FIRST",false);
        mint(2,allow,payer,1,price,hex"ALLOW_FIRST",true);
        transfer(3,allow);
        atTime(end-150,2);
        // Interrupt between the helper update and the NFT-keyed singleton update.
        // Leave the chain unlocked ONLY in this negative control.
        CHANGE_HELPER
        mint(2,firstExtra,payer,1,price,hex"ALLOW_OLD",false);
        CHANGE_SINGLETON
        mint(2,firstExtra,payer,1,price,hex"ALLOW_OLD",false);
        mint(2,allow,payer,1,price,hex"ALLOW_REFRESH",false);
        atTime(end-100,2);
        mint(2,secondExtra,payer,1,price,hex"ALLOW_NEW",true);
        atTime(end-99,3);
        publicSale(allow,4,false);
        publicSale(allow,3,true);
        publicSale(allow,1,false);
        require(book.phaseMinted(1)==2 && book.phaseMinted(2)==2 && book.phaseMinted(3)==3 &&
                book.lifetimeMinted(team)==2 && book.lifetimeMinted(allow)==4 &&
                book.lifetimeMinted(payer)==0 && book.lifetimeMinted(outsider)==0,"caps");
        require(payer.balance==1 ether-2*price && allow.balance==1 ether-3*price &&
            creator.balance==initialCreator+5*(price-price/40) && fee.balance==initialFee+5*(price/40),"payment totals");
        require(nft.ownerOf(nft.tokenAtOrdinal(1))==outsider && nft.ownerOf(nft.tokenAtOrdinal(3))==outsider &&
                count==7 && royalties.royaltiesOpenAt()==end+3600 && rejected==11,"normal");
        emit log_named_uint("actual allocation refusals",rejected);
        emit log_named_uint("actual allocation mints",count);
        emit log_named_uint("creator wei",creator.balance-initialCreator);
        emit log_named_uint("fees wei",fee.balance-initialFee);
    }
    function compressed() private {
        COMPRESSED_SETUP
        atTime(end-200,1);
        mint(1,team,payer,1,0,hex"SMALL_TEAM",true);
        atTime(end-100,2);
        mint(2,allow,payer,1,price,hex"SMALL_ALLOW",true);
        atTime(end-99,3);
        // 996 reserved TEAM seats with one taken, three AL seats with one taken.
        // One PUBLIC base plus two unused AL seats, three in total.
        publicSale(firstExtra,4,false);
        publicSale(firstExtra,3,true);
        publicSale(secondExtra,1,false);
        require(book.phaseMinted(1)==1 && book.phaseMinted(2)==1 && book.phaseMinted(3)==3 &&
                count==5 && rejected==2 && royalties.royaltiesOpenAt()==end+3600,"compressed");
        require(creator.balance==initialCreator+4*(price-price/40) && fee.balance==initialFee+4*(price/40),"totals");
        emit log_named_uint("compressed mints",count);
        emit log_named_uint("compressed refusals",rejected);
        emit log_named_uint("team reserved",1000-count);
    }
    function testMaximum() public {
        start();
        uint256 branch=vm.snapshotState();
        normal();
        require(vm.revertToState(branch),"isolated second branch");
        compressed();
    }
}
