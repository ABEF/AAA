// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

import {V12Relay, IRelayPeer} from "./V12Relay.sol";

// Fault injection only. The independent Maximum replay checks real V12
// ownership, economics, balance deltas and both terminal paths.
contract RelayFixture {
    error Interrupted();
    bytes32 public constant SCHEMA = keccak256("ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12");
    uint256 public constant MAX_ROWS = 8;
    uint256 public constant SLOTS = 6;
    bytes32 public constant handoffId = bytes32(uint256(12));
    uint8 public phase;
    bytes32 public stateRoot;
    bool public importComplete;
    address public canonicalHandoff = address(this);
    address public destinationController;
    address public incomingSource;
    uint256 public failAt = type(uint256).max;
    mapping(uint256 => uint256) public exportCursor;
    mapping(uint256 => uint256) public importCursor;
    mapping(uint256 => bytes32) public exportRoot;
    mapping(uint256 => bytes32) public importRoot;
    mapping(uint8 => mapping(uint256 => bool)) public funded;
    mapping(uint8 => mapping(uint256 => bool)) public returned;
    mapping(uint8 => mapping(uint256 => bool)) public incomingFunded;

    function access() external view returns(address) { return address(this); }
    function moduleAt(uint8) external view returns(address) { return address(this); }
    function recordCount(uint256) external pure returns(uint256) { return 65; }
    function assetCount(uint256) external pure returns(uint256) { return 9; }
    function canonicalExport(uint256 row) external pure returns(bytes memory) { return abi.encode(row); }
    function interrupt(uint256 at) external { failAt = at; }
    function stage(uint8 p, address other, bytes32 root) external {
        phase = p;
        stateRoot = root;
        if (p == 1 || p == 6) destinationController = other;
        else incomingSource = other;
        importComplete = p == 2 || p == 7;
    }
    function exportRows(uint8 slot, uint256 count) external {
        require(count > 0 && count <= 8);
        if (exportCursor[slot] == failAt) revert Interrupted();
        exportCursor[slot] += count;
        exportRoot[slot] = bytes32(exportCursor[slot]);
    }
    function importRows(uint8 slot, bytes[] calldata records) external {
        require(records.length > 0 && records.length <= 8);
        for (uint256 i; i < records.length; ++i) {
            uint256 row = importCursor[slot]++;
            require(abi.decode(records[i],(uint256)) == row);
            if (row == failAt) revert Interrupted();
        }
        importRoot[slot] = bytes32(importCursor[slot]);
    }
    function mark(uint8 slot, uint256 index, bool value) external {
        incomingFunded[slot][index] = value;
    }
    function fund(uint8 slot, uint256 index) external {
        if (index == failAt) revert Interrupted();
        funded[slot][index] = true;
        RelayFixture(destinationController).mark(slot,index,true);
    }
    function returnFunds(uint8 slot, uint256 index) external {
        if (index == failAt) revert Interrupted();
        returned[slot][index] = true;
        RelayFixture(destinationController).mark(slot,index,false);
    }
}

contract RelayControlsTest {
    RelayFixture a = new RelayFixture();
    RelayFixture b = new RelayFixture();
    V12Relay relay = new V12Relay(IRelayPeer(address(a)), IRelayPeer(address(b)));
    bytes32 constant ID = bytes32(uint256(12));
    bytes32 constant ROOT = bytes32(uint256(33));

    function setUp() external {
        a.stage(1,address(b),0);
        b.stage(4,address(a),0);
    }

    function _refuse(bytes memory callData, bytes4 selector) private {
        (bool ok,bytes memory err) = address(relay).call(callData);
        require(!ok && err.length >= 4 && bytes4(err) == selector, "unexpected response");
    }

    function testPageRollbackAndSmallerRestart() external {
        a.interrupt(8);
        _refuse(abi.encodeCall(relay.pages,(ID,false,0,0,17,0)),RelayFixture.Interrupted.selector);
        require(a.exportCursor(0)==0 && a.exportRoot(0)==0);
        relay.pages(ID,false,0,0,8,0);
        a.interrupt(99);
        _refuse(abi.encodeCall(relay.pages,(ID,false,0,8,24,0)),V12Relay.StaleProgress.selector);
        relay.pages(ID,false,0,8,65,a.exportRoot(0));
        a.stage(1,address(b),ROOT);
        b.interrupt(12);
        _refuse(abi.encodeCall(relay.pages,(ID,true,0,0,32,0)),RelayFixture.Interrupted.selector);
        require(b.importCursor(0)==0 && b.importRoot(0)==0);
        relay.pages(ID,true,0,0,11,0);
        b.interrupt(99);
        relay.pages(ID,true,0,11,43,b.importRoot(0));
        relay.pages(ID,true,0,43,65,b.importRoot(0));
        require(b.importRoot(0)==a.exportRoot(0) && b.importCursor(0)==65);
    }

    function testPairPhaseOrderAndBounds() external {
        _refuse(abi.encodeCall(relay.pages,(ROOT,false,0,0,8,0)),V12Relay.InvalidPair.selector);
        _refuse(abi.encodeCall(relay.pages,(ID,true,0,0,8,0)),V12Relay.WrongStage.selector);
        _refuse(abi.encodeCall(relay.pages,(ID,false,0,0,65,0)),V12Relay.InvalidGroup.selector);
        _refuse(abi.encodeCall(relay.pages,(ID,false,6,0,8,0)),V12Relay.InvalidGroup.selector);
        _refuse(abi.encodeCall(relay.pages,(ID,false,0,8,8,0)),V12Relay.InvalidGroup.selector);
        _refuse(abi.encodeCall(relay.pages,(ID,false,0,63,66,0)),V12Relay.InvalidGroup.selector);
        a.stage(1,address(b),ROOT);
        _refuse(abi.encodeCall(relay.pages,(ID,true,3,0,17,0)),V12Relay.InvalidGroup.selector);
        _refuse(abi.encodeCall(relay.pages,(ID,true,1,0,8,0)),V12Relay.WrongStage.selector);
        b.stage(4,address(b),0);
        _refuse(abi.encodeCall(relay.pages,(ID,true,0,0,8,0)),V12Relay.InvalidPair.selector);
        try new V12Relay(relay.source(),relay.source()) { revert("identical pair"); }
        catch(bytes memory err) { require(bytes4(err) == V12Relay.InvalidPair.selector); }
    }

    function testFundingAndReturnAreAtomicEvenWithHoles() external {
        a.stage(1,address(b),ROOT);
        b.stage(2,address(a),ROOT);
        uint256[] memory ix = new uint256[](3);
        ix[0]=1; ix[1]=4; ix[2]=8;
        _refuse(abi.encodeCall(relay.backing,(ID,true,4,ix,ROOT)),V12Relay.WrongStage.selector);
        _refuse(abi.encodeCall(relay.backing,(ID,false,4,ix,ID)),V12Relay.WrongStage.selector);
        a.interrupt(8);
        _refuse(abi.encodeCall(relay.backing,(ID,false,4,ix,ROOT)),RelayFixture.Interrupted.selector);
        require(!a.funded(4,1) && !b.incomingFunded(4,4));
        a.interrupt(99);
        relay.backing(ID,false,4,ix,ROOT);
        require(!a.funded(4,2) && b.incomingFunded(4,8));
        a.stage(6,address(b),ROOT);
        b.stage(7,address(a),ROOT);
        _refuse(abi.encodeCall(relay.backing,(ID,false,4,ix,ROOT)),V12Relay.WrongStage.selector);
        a.interrupt(4);
        _refuse(abi.encodeCall(relay.backing,(ID,true,4,ix,ROOT)),RelayFixture.Interrupted.selector);
        require(!a.returned(4,1) && b.incomingFunded(4,1));
        a.interrupt(99);
        relay.backing(ID,true,4,ix,ROOT);
        _refuse(abi.encodeCall(relay.backing,(ID,true,4,ix,ROOT)),V12Relay.StaleProgress.selector);
        require(a.returned(4,8) && !b.incomingFunded(4,8));
    }

    function testCompetingLegAndBadListsRollback() external {
        a.stage(1,address(b),ROOT);
        b.stage(2,address(a),ROOT);
        _refuse(abi.encodeCall(relay.backing,(ID,false,4,new uint256[](9),ROOT)),V12Relay.InvalidGroup.selector);
        _refuse(abi.encodeCall(relay.backing,(ID,false,4,new uint256[](0),ROOT)),V12Relay.InvalidGroup.selector);
        uint256[] memory ix = new uint256[](2);
        ix[0]=3; ix[1]=3;
        _refuse(abi.encodeCall(relay.backing,(ID,false,4,ix,ROOT)),V12Relay.InvalidGroup.selector);
        ix[1]=2;
        _refuse(abi.encodeCall(relay.backing,(ID,false,4,ix,ROOT)),V12Relay.InvalidGroup.selector);
        ix[1]=9;
        _refuse(abi.encodeCall(relay.backing,(ID,false,4,ix,ROOT)),V12Relay.InvalidGroup.selector);
        ix[1]=4;
        a.fund(4,4);
        _refuse(abi.encodeCall(relay.backing,(ID,false,4,ix,ROOT)),V12Relay.StaleProgress.selector);
        require(!a.funded(4,3) && !b.incomingFunded(4,3) && a.funded(4,4));
    }
}
