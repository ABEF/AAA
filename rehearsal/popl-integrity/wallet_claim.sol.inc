// Synthetic contract owners only. All payments execute through the actual guarded claim router.
struct Item { uint256 id; address token; bool royalty; }
interface Router {
    function claimBatch(Item[] calldata) external returns(uint256[] memory);
}
interface Collection {
    function claimRouter() external view returns(address);
    function transferFrom(address,address,uint256) external;
}
interface Lab {
    function etch(address,bytes calldata) external;
    function mockCallRevert(address,bytes calldata,bytes calldata) external;
    function clearMockedCalls() external;
}
contract Holder {
    uint256 public nonce;
    uint256 public receipts;
    uint256 private mode;
    uint256 private pending;
    Collection private collection;
    modifier onlyOperator() { require(msg.sender==address(0x71a3),"operator"); _; }
    function run(Router router, Item[] calldata rows) external onlyOperator returns(bool,bytes memory) {
        ++nonce;
        return address(router).call(abi.encodeCall(Router.claimBatch,(rows)));
    }
    function configure(uint256 next,Collection nft,uint256 chosen) external onlyOperator {
        mode=next;
        collection=nft;
        pending=chosen;
    }
    function move() external onlyOperator { collection.transferFrom(address(this),address(0x71a2),pending); }
    receive() external payable {
        require(mode!=1,"native refused");
        ++receipts;
        if(mode==2) {
            mode=0;
            collection.transferFrom(address(this),address(0x71a2),pending);
        }
    }
}

contract MaximumTest {
    Lab constant lab = Lab(address(uint160(uint256(keccak256("hevm cheat code")))));
    Holder constant a = Holder(payable(address(0x71a1)));
    Holder constant b = Holder(payable(address(0x71a2)));
    address constant actor = address(0x71a3);
    Router router;
    Collection nft;
    address currency;
    uint256[8] ids;
    uint256[4][8] due;
    uint256[4] outstanding;
    uint256[4] total;
    uint256[4] receivedA;
    uint256[4] receivedB;
    bytes4 constant REJECT = bytes4(keccak256("Restricted()"));
    bytes4 constant AUTH = bytes4(keccak256("Unauthorized()"));
    function _token(uint256 k) internal view returns(address){
        return k==1?ZZZ:k==3?currency:address(0);
    }
    function _book(uint256 k) internal view returns(I){
        return k<2?s.rewards:s.royalty;
    }
    function _cash(address who,address token) internal view returns(uint256){
        return token==address(0)?who.balance:I(token).balanceOf(who);
    }
    function _due(uint256 id,uint256 k) internal view returns(uint256){
        return _book(k).claimable(id,_token(k));
    }
    function _configure(uint256 mode) private {
        vm.prank(actor);
        a.configure(mode,nft,ids[7]);
    }
    function _start() private {
        nft=Collection(address(s.nft));
        router=Router(nft.claimRouter());
        require(address(router).code.length>0,"router");
        currency=s.royalty.assets(64);
        require(currency!=address(0)&&currency!=ZZZ&&s.royalty.assets(0)==address(0),"currency");
        lab.etch(address(a),type(Holder).runtimeCode);
        lab.etch(address(b),type(Holder).runtimeCode);
        for(uint256 k;k<4;k++){
            outstanding[k]=_book(k).liabilities(_token(k));
            require(outstanding[k]>0,"empty liability");
        }
        uint256 count;
        for(uint256 n=2;n<=1000 && count<8;n++){
            uint256 id=s.nft.tokenAtOrdinal(n);
            if(_due(id,0)==0||_due(id,1)==0||_due(id,2)==0||_due(id,3)==0)continue;
            ids[count]=id;
            for(uint256 k;k<4;k++){
                due[count][k]=_due(id,k);
                total[k]+=due[count][k];
            }
            address owner=s.nft.ownerOf(id);
            vm.prank(owner);
            nft.transferFrom(owner,address(a),id);
            ++count;
        }
        require(count==8,"need eight funded balances");
    }
    // Hash only the rights expected to survive. During both scans all actual
    // rights, including the selected amounts, are summed against each ledger.
    mapping(uint256=>bool) selected;
    function chunk(uint256 first,bytes32 state,uint256[67] memory raw)
        external view returns(bytes32,uint256[67] memory)
    {
        address[65] memory assets;
        for(uint256 i;i<65;i++)assets[i]=s.royalty.assets(i);
        for(uint256 n=first;n<first+10;n++) {
            uint256 id=s.nft.tokenAtOrdinal(n);
            bool chosen=selected[id];
            address owner=s.nft.ownerOf(id);
            require(s.members.eligible(id)&&s.vault.nftBucket(id)==bucket&&s.vault.sharesOf(id)>0,"membership");
            state=keccak256(abi.encode(state,id,id==ids[7]?address(b):owner,s.royalty.weightOf(id),
                  s.royalty.activationOrdinal(id),s.vault.sharesOf(id),s.vault.contributionUSD(id)));
            for(uint256 k;k<2;k++){
                (uint256 direct,uint256 collective)=s.rewards.claimableComponents(id,_token(k));
                raw[k]+=direct+collective;
                if(!chosen)state=keccak256(abi.encode(state,direct,collective));
            }
            for(uint256 k;k<65;k++){
                uint256 v=s.royalty.claimable(id,assets[k]);
                raw[k+2]+=v;
                if(!chosen||(k!=0&&k!=64))state=keccak256(abi.encode(state,v));
            }
        }
        return(state,raw);
    }
    function _global() private view returns(bytes32 state) {
        uint256[67] memory raw;
        Group memory g=s.vault.group(bucket);
        state=keccak256(abi.encode(g,s.liquidity.secondaryId(g.main),s.vault.bucketTotalShares(bucket)));
        for(uint256 n=1;n<=1000;n+=10)(state,raw)=this.chunk(n,state,raw);
        for(uint256 k;k<67;k++) {
            I book=_book(k);
            address token=k<2?_token(k):s.royalty.assets(k-2);
            require(raw[k]==book.liabilities(token),"aggregate");
            require(_cash(address(book),token)==raw[k],"backing");
        }
    }
    function _rows(uint256 first,uint256 count) internal view returns(Item[] memory rows) {
        rows=new Item[](count);
        for(uint256 i;i<count;i++){
            uint256 n=(first+i)%8;
            uint256 k=(first+i)/8;
            rows[i]=Item(ids[n],_token(k),k>=2);
        }
    }
    function _verify(bool moved) internal view {
        for(uint256 n;n<8;n++) {
            require(s.nft.ownerOf(ids[n])==address(moved&&n==7?b:a),"owner");
            for(uint256 k;k<4;k++)require(_due(ids[n],k)==due[n][k],"per-id entitlement");
        }
        for(uint256 k;k<4;k++) {
            address token=_token(k);
            I book=_book(k);
            uint256 remaining=outstanding[k]-receivedA[k]-receivedB[k];
            require(book.liabilities(token)==remaining && _cash(address(book),token)==remaining,"ledger");
            require(_cash(address(a),token)==(token==address(0)?receivedA[0]+receivedA[2]:receivedA[k]),"A");
            require(_cash(address(b),token)==(token==address(0)?receivedB[0]+receivedB[2]:receivedB[k]),"B");
        }
    }
    function _call(Holder account,uint256 first,uint256 count,bytes4 errorCode,string memory name) private {
        Item[] memory rows=_rows(first,count);
        uint256 beforeNonce=account.nonce();
        vm.prank(actor);
        uint256 g=gasleft();
        // 10M inner exercise cap. Neither a padded gas estimate nor live-wallet approval.
        (bool ok,bytes memory data)=account.run{gas:10_000_000}(router,rows);
        uint256 cost=g-gasleft();
        require(account.nonce()==beforeNonce+1,"outer wallet receipt");
        if(errorCode!=0) {
            require(!ok && bytes4(data)==errorCode,"wrong refusal");
            return;
        }
        require(ok,"claim refusal");
        uint256[] memory units=abi.decode(data,(uint256[]));
        require(units.length==count,"output length");
        for(uint256 i;i<count;i++) {
            uint256 n=(first+i)%8;
            uint256 k=(first+i)/8;
            require(units[i]==due[n][k],"out of order or wrong amount");
            if(account==a)receivedA[k]+=units[i];else receivedB[k]+=units[i];
            due[n][k]=0;
        }
        emit log_named_uint(name,cost);
    }
    function testMaximum() public {
        _prepare();
        _start();
        for(uint256 i;i<8;i++)selected[ids[i]]=true;
        _verify(false);
        bytes32 original=_global();
        uint256 branch=vm.snapshotState();
        _call(a,0,32,0,"mixed");
        _verify(false);
        require(a.receipts()==16,"ETH delivery");
        _call(a,0,32,0,"repeat");
        _verify(false);
        require(vm.revertToState(branch),"snapshot");

        _configure(1);
        _call(a,0,32,bytes4(keccak256("InvalidState()")),"");
        _verify(false);
        _configure(2);
        _call(a,0,32,AUTH,"");
        _verify(false);
        _configure(0);
        // Only this admitted token's transfer is refused. Its actual balances,
        // claim reads and all other currency code remain available.
        lab.mockCallRevert(currency,abi.encodeWithSignature("transfer(address,uint256)",address(a),due[7][3]),
                           abi.encodeWithSelector(REJECT));
        _call(a,0,32,REJECT,"");
        _verify(false);
        require(a.receipts()==0,"inner rollback");
        _call(a,0,24,0,"healthy");
        _verify(false);
        require(a.receipts()==16,"native receipts");
        vm.prank(actor);
        a.move();
        _call(a,24,8,AUTH,"");
        _verify(true);
        lab.clearMockedCalls();
        _call(a,24,7,0,"remainder");
        _call(b,31,1,0,"new owner");
        _verify(true);
        require(a.nonce()==6 && b.nonce()==1 && _global()==original,"unselected change");
        for(uint256 k;k<4;k++)require(receivedA[k]+receivedB[k]==total[k],"raw unit mismatch");
        emit log_named_uint("LP ETH",total[0]);
        emit log_named_uint("LP ZZZ",total[1]);
        emit log_named_uint("royalty ETH",total[2]);
        emit log_named_uint("royalty token",total[3]);
    }
