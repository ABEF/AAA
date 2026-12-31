// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Private fixture template. Never deploy these synthetic addresses or runtimes.
interface Vm {
    struct Log {bytes32[] topics; bytes data; address emitter;}
    function chainId(uint256) external;
    function warp(uint256) external;
    function loadAllocs(string calldata) external;
    function etch(address,bytes calldata) external;
    function prank(address) external;
    function recordLogs() external;
    function getRecordedLogs() external returns(Log[] memory);
}
interface Read {
    function exitPhase() external view returns(uint8);
    function exitMintedCount() external view returns(uint256);
    function currentZZZ() external view returns(address);
    function remainingETH() external view returns(uint256);
    function remainingZZZ() external view returns(uint256);
    function balanceOf(address) external view returns(uint256);
    function payoutGas() external view returns(uint256);
    function governance() external view returns(address);
    function proposeGovernance(address) external;
    function acceptGovernance() external;
    function tokenAtOrdinal(uint256) external view returns(uint256);
    function ownerOf(uint256) external view returns(address);
    function transferFrom(address,address,uint256) external;
    function sharesOf(uint256) external view returns(uint256);
    function weightOf(uint256) external view returns(uint256);
    function assetCount() external view returns(uint256);
    function assets(uint256) external view returns(address);
    function claimable(uint256,address) external view returns(uint256);
    function claimableComponents(uint256,address) external view returns(uint256,uint256);
    function principalOf(uint256) external view returns(uint256,uint256,bool,bool);
    function claimablePrincipal(uint256) external view returns(uint256,uint256);
    function distributePrincipal(uint256[] calldata) external returns(uint256);
    function claimPrincipal(uint256,address) external;
}
abstract contract Fixture {
    // All protocol roles resolve to the original imported instances.
    ROLES_PLACEHOLDER
    address constant WALLET = address(0x714001);
    address constant HEAVY = address(0x714002);
    address constant LIGHT = address(0x714003);
    address constant ALTERNATE = address(0x714004);
    address constant NEW_OWNER = address(0x714005);
    address constant PROBE = address(0x714006);
}
contract OperatorWallet is Fixture {
    uint256 public nonce;
    modifier actor() {require(msg.sender == OPERATOR); _;}
    function accept() external actor {access.acceptGovernance();}
    function pay(uint256[] calldata ids, uint256 budget) external actor returns(uint256) {
        ++nonce;
        return migration.distributePrincipal{gas:budget}(ids);
    }
}
contract ExpensiveReceiver is Fixture {
    uint256[14] public journal;
    receive() external payable {
        // Fourteen fresh nonzero slots exceed the actual payout subcall allowance.
        for (uint256 i; i<journal.length; i++) journal[i]=msg.value;
    }
    function recover(uint256 id) external {
        require(msg.sender==OPERATOR);
        migration.claimPrincipal(id,ALTERNATE);
    }
    function move(uint256 id) external {
        require(msg.sender==OPERATOR);
        nft.transferFrom(address(this),NEW_OWNER,id);
    }
}
contract LightReceiver {
    uint256 public records;
    receive() external payable {++records;}
}
contract ExitWrapperTest is Fixture {
    Vm constant vm = Vm(address(uint160(uint256(keccak256('hevm cheat code')))));
    event log_named_uint(string key,uint256 value);
    bytes32 constant PAID=keccak256("PrincipalPaid(uint256,address,address,uint256,uint256)");
    bytes32 constant DEFERRED=keccak256("PrincipalDeferred(uint256)");

    function _ledger() private view returns(bytes32 result) {
        uint256 eth;
        uint256 raw;
        for(uint256 i=1;i<=1000;i++){
            uint256 id=nft.tokenAtOrdinal(i);
            (uint256 e,uint256 z,bool allocated,bool paid)=migration.principalOf(id);
            require(allocated && e>0 && z>0,"positive settlement");
            if(!paid){eth+=e;raw+=z;}
            result=sha256(abi.encode(result,i,id,nft.ownerOf(id),vault.sharesOf(id),e,z,paid));
        }
        _backed(eth,raw);
    }
    function _backed(uint256 eth,uint256 raw) private view {
        require(migration.remainingETH()==eth && address(migration).balance==eth,"ETH backing");
        require(migration.remainingZZZ()==raw && zzz.balanceOf(address(migration))==raw,"ZZZ backing");
    }
    function _rights(uint256[] memory ids) private view returns(bytes32 result) {
        uint256 currencies=royalties.assetCount();
        require(currencies>0 && currencies<=65,"currency count");
        for(uint256 i;i<ids.length;i++){
            uint256 id=ids[i];
            (uint256 a,uint256 b)=rewards.claimableComponents(id,address(0));
            (uint256 c,uint256 d)=rewards.claimableComponents(id,address(zzz));
            uint256 weight=royalties.weightOf(id);
            require(weight>=1 && weight<=3,"weight");
            result=keccak256(abi.encode(result,id,a,b,c,d,weight));
            for(uint256 j;j<currencies;j++){
                address currency=royalties.assets(j);
                result=keccak256(abi.encode(result,currency,royalties.claimable(id,currency)));
            }
        }
    }
    function _payment(uint256 id,address owner,address recipient,bool deferred,Vm.Log memory row) private view {
        (uint256 e,uint256 z,,bool paid)=migration.principalOf(id);
        require(row.emitter==address(migration) && uint256(row.topics[1])==id,"event order");
        require(paid!=deferred,"event status");
        (uint256 ce,uint256 cz)=migration.claimablePrincipal(id);
        if(deferred){
            require(row.topics.length==2 && row.topics[0]==DEFERRED && row.data.length==0,"deferral");
            require(ce==e && cz==z,"lost pair");
        }else{
            require(row.topics.length==4 && row.topics[0]==PAID && uint256(row.topics[2])==uint160(owner)
                && uint256(row.topics[3])==uint160(recipient),"beneficiary");
            require(keccak256(row.data)==keccak256(abi.encode(e,z)) && ce==0 && cz==0,"amount");
        }
    }
    function _records(uint256[] memory ids,uint256 step) private {
        Vm.Log[] memory logs=vm.getRecordedLogs();
        uint256 count;
        for(uint256 i;i<logs.length;i++){
            if(logs[i].emitter!=address(migration))continue;
            if(step==1) {
                uint256 id=ids[count];
                address recipient=nft.ownerOf(id);
                _payment(id,recipient,recipient,recipient==HEAVY,logs[i]);
            } else if(step==2)_payment(ids[0],HEAVY,ALTERNATE,false,logs[i]);
            else if(step==3)_payment(ids[2],NEW_OWNER,NEW_OWNER,false,logs[i]);
            ++count;
        }
        require(count==(step==1?32:step==0?0:1),"event count");
    }
    function _batch(uint256[] memory ids,uint256 step,uint256 budget,uint256 expected) private {
        vm.recordLogs();
        vm.prank(OPERATOR);
        uint256 start=gasleft();
        uint256 count=OperatorWallet(WALLET).pay{gas:24000000}(ids,budget);
        uint256 used=start-gasleft();
        require(count==expected && (used*125+99)/100<=24000000,"result");
        _records(ids,step);
        emit log_named_uint(step==1?"mixed":step==3?"retry":budget<240000?"stop":"repeat",used);
    }
    function _move(uint256 id,address to) private {
        vm.prank(OPERATOR);
        nft.transferFrom(OPERATOR,to,id);
    }
    function _exercise(uint256[] memory ids) private {
        uint256 eth=migration.remainingETH();
        uint256 raw=migration.remainingZZZ();
        uint256 govETH=OPERATOR.balance;
        uint256 govZZZ=zzz.balanceOf(OPERATOR);
        uint256 healthyETH;
        uint256 healthyZZZ;
        for(uint256 i=0;i<32;i++){
            if(i==0 || i==2)continue;
            (uint256 e,uint256 z,,)=migration.principalOf(ids[i]);
            eth-=e;raw-=z;
            if(i==1){healthyETH=e;healthyZZZ=z;}
            else{govETH+=e;govZZZ+=z;}
        }
        _batch(ids,1,19000000,30);
        require(HEAVY.balance==0 && zzz.balanceOf(HEAVY)==0 && ExpensiveReceiver(payable(HEAVY)).journal(0)==0,"partial payment");
        require(LIGHT.balance==healthyETH && zzz.balanceOf(LIGHT)==healthyZZZ && LightReceiver(payable(LIGHT)).records()==1,"light");
        require(OPERATOR.balance==govETH && zzz.balanceOf(OPERATOR)==govZZZ,"operator payee");
        _backed(eth,raw);
        (uint256 firstETH,uint256 firstZZZ,,)=migration.principalOf(ids[0]);
        vm.prank(OPERATOR);
        (bool ok,)=address(migration).call(abi.encodeCall(Read.claimPrincipal,(ids[0],ALTERNATE)));
        require(!ok,"former owner");
        vm.recordLogs();
        vm.prank(OPERATOR);
        ExpensiveReceiver(payable(HEAVY)).recover(ids[0]);
        _records(ids,2);
        require(ALTERNATE.balance==firstETH && zzz.balanceOf(ALTERNATE)==firstZZZ,"owner fallback");
        _backed(eth-firstETH,raw-firstZZZ);
        vm.prank(OPERATOR);
        ExpensiveReceiver(payable(HEAVY)).move(ids[2]);
        vm.prank(OPERATOR);
        (ok,)=HEAVY.call(abi.encodeCall(ExpensiveReceiver.recover,(ids[2])));
        require(!ok,"old receiver retained authority");
        _batch(ids,3,19000000,1);
        (uint256 secondETH,uint256 secondZZZ,,)=migration.principalOf(ids[2]);
        require(NEW_OWNER.balance==secondETH && zzz.balanceOf(NEW_OWNER)==secondZZZ,"new owner");
        _backed(eth-firstETH-secondETH,raw-firstZZZ-secondZZZ);
        _batch(ids,0,19000000,0);
    }
    function testWrappedExit() public {
        vm.chainId(4663);
        vm.warp(STAMP_PLACEHOLDER);
        vm.loadAllocs("private-genesis.json");
        require(access.governance()==OPERATOR && policy.payoutGas()==180000,"authority or gas");
        require(migration.currentZZZ()==address(zzz) && migration.exitPhase()==3 && migration.exitMintedCount()==1000,"ready");
        require(_ledger()==BEFORE_PLACEHOLDER,"initial ledger");
        emit log_named_uint("currencies",royalties.assetCount());
        vm.etch(WALLET,type(OperatorWallet).runtimeCode);
        vm.etch(HEAVY,type(ExpensiveReceiver).runtimeCode);
        vm.etch(LIGHT,type(LightReceiver).runtimeCode);
        // Same receiver, independent empty storage. No policy change. Only
        // this isolated control receives a mock transfer outside Migration.
        vm.etch(PROBE,type(ExpensiveReceiver).runtimeCode);
        vm.prank(OPERATOR);
        (bool probe,)=PROBE.call{gas:180000,value:1}("");
        require(!probe && PROBE.balance==0 && ExpensiveReceiver(payable(PROBE)).journal(0)==0,"low gas control");
        vm.prank(OPERATOR);
        (probe,)=PROBE.call{gas:500000,value:1}("");
        require(probe && PROBE.balance==1 && ExpensiveReceiver(payable(PROBE)).journal(13)==1,"high gas control");
        uint256[] memory ids=new uint256[](32);
        for(uint256 i;i<32;i++)ids[i]=nft.tokenAtOrdinal(385+i);
        bytes32 rights=_rights(ids);
        _move(ids[0],HEAVY);
        _move(ids[1],LIGHT);
        _move(ids[2],HEAVY);
        vm.prank(OPERATOR);
        access.proposeGovernance(WALLET);
        vm.prank(OPERATOR);
        OperatorWallet(WALLET).accept();
        require(access.governance()==WALLET,"accept");
        vm.prank(OPERATOR);
        (bool ok,)=address(migration).call(abi.encodeCall(Read.distributePrincipal,(ids)));
        require(!ok,"old governance");
        (ok,)=WALLET.call(abi.encodeCall(OperatorWallet.pay,(ids,19000000)));
        require(!ok,"wallet caller");
        _batch(ids,0,200000,0);
        _exercise(ids);
        require(OperatorWallet(WALLET).nonce()==4 && WALLET.balance==0 && zzz.balanceOf(WALLET)==0,"wallet receipt");
        require(_ledger()==AFTER_PLACEHOLDER,"final ledger");
        require(rights==_rights(ids),"earnings");
    }
}
