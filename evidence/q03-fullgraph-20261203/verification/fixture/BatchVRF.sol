// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// PRIVATE FIXTURE ONLY. Controlled words, no cryptographic VRF/subscription or
// network proof. Real NFT request, callback, ordering and trait code still runs.
interface BatchVRFNFT {
    function mintedCount() external view returns(uint256);
    function nextToFinalize() external view returns(uint256);
    function tokenAtOrdinal(uint256) external view returns(uint256);
    function requestOf(uint256) external view returns(uint256);
    function rarityRemaining(uint256) external view returns(uint16);
    function rarityOf(uint256) external view returns(uint8);
    function traitsReady(uint256) external view returns(bool);
    function rawFulfillRandomWords(uint256,uint256[] calldata) external;
    function finalizeTraits(uint256) external;
}

contract Q03BatchVRF20261203 {
    struct RandomWordsRequest {
        bytes32 keyHash;
        uint256 subId;
        uint16 requestConfirmations;
        uint32 callbackGasLimit;
        uint32 numWords;
        bytes extraArgs;
    }
    address public immutable owner;
    BatchVRFNFT public immutable collection;
    uint256 public sequence;
    mapping(uint256=>address) public consumer;
    mapping(uint256=>uint32) public callbackGas;
    mapping(uint256=>bool) public fulfilled;
    bool private busy;
    error InvalidBatchVRFState();
    event FixtureRequested(uint256 indexed requestId,address indexed consumer,uint32 callbackGas);
    event FixtureFinalized(uint256 indexed ordinal,uint256 indexed nftId,uint8 rarity);

    constructor(address nft) {
        if(nft.code.length==0)revert InvalidBatchVRFState();
        owner=msg.sender;collection=BatchVRFNFT(nft);
        if(collection.mintedCount()!=0 || collection.nextToFinalize()!=1)revert InvalidBatchVRFState();
    }

    function requestRandomWords(RandomWordsRequest calldata request) external returns(uint256 requestId) {
        if(msg.sender!=address(collection) || busy || request.numWords!=2 || request.keyHash==bytes32(0) ||
            request.subId==0 || request.callbackGasLimit<200000 || request.callbackGasLimit>10000000)
            revert InvalidBatchVRFState();
        requestId=++sequence;
        consumer[requestId]=msg.sender;callbackGas[requestId]=request.callbackGasLimit;
        emit FixtureRequested(requestId,msg.sender,request.callbackGasLimit);
    }

    // At most50 real NFT callbacks/finalizations. Operator may choose smaller
    // freshly estimated batches; this cap is not a production gas qualification.
    function finalizeRange(address nft,uint256 first,uint256 last) external {
        if(msg.sender!=owner || busy || nft!=address(collection) || first==0 || first>last ||
            last>1000 || last-first>=50 || last>collection.mintedCount() ||
            collection.nextToFinalize()!=first)revert InvalidBatchVRFState();
        busy=true;
        uint256[] memory words=new uint256[](2);
        for(uint256 ordinal=first;ordinal<=last;++ordinal) {
            uint256 id=collection.tokenAtOrdinal(ordinal);uint256 request=collection.requestOf(id);
            if(request==0 || consumer[request]!=nft || fulfilled[request] || collection.traitsReady(id))
                revert InvalidBatchVRFState();
            uint8 wanted=ordinal<=599?0:ordinal<=899?1:ordinal<=999?2:0;
            if(collection.rarityRemaining(wanted)==0)revert InvalidBatchVRFState();
            uint256 common=collection.rarityRemaining(0);
            words[0]=wanted==0?0:wanted==1?common:common+collection.rarityRemaining(1);
            words[1]=ordinal;
            fulfilled[request]=true;
            collection.rawFulfillRandomWords{gas:callbackGas[request]}(request,words);
            collection.finalizeTraits(id);
            if(!collection.traitsReady(id) || collection.rarityOf(id)!=wanted)revert InvalidBatchVRFState();
            emit FixtureFinalized(ordinal,id,wanted);
        }
        busy=false;
    }
}
