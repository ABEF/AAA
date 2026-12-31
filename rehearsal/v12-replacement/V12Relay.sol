// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Optional external helper for a single reviewed pair. No protocol role,
// approvals, assets, operator choices, mutable progress or arbitrary targets.
interface IRelayAccess {
    function canonicalHandoff() external view returns (address);
}

interface IRelayDomain {
    function canonicalExport(uint256 row) external view returns (bytes memory);
}

interface IRelayPeer {
    function SCHEMA() external view returns (bytes32);
    function MAX_ROWS() external view returns (uint256);
    function SLOTS() external view returns (uint256);
    function access() external view returns (IRelayAccess);
    function moduleAt(uint8 slot) external view returns (IRelayDomain);
    function destinationController() external view returns (address);
    function incomingSource() external view returns (address);
    function handoffId() external view returns (bytes32);
    function phase() external view returns (uint8);
    function stateRoot() external view returns (bytes32);
    function importComplete() external view returns (bool);
    function recordCount(uint256 slot) external view returns (uint256);
    function assetCount(uint256 slot) external view returns (uint256);
    function importCursor(uint256 slot) external view returns (uint256);
    function exportCursor(uint256 slot) external view returns (uint256);
    function importRoot(uint256 slot) external view returns (bytes32);
    function exportRoot(uint256 slot) external view returns (bytes32);
    function exportRows(uint8 slot, uint256 count) external;
    function importRows(uint8 slot, bytes[] calldata rows) external;
    function funded(uint8 slot, uint256 index) external view returns (bool);
    function returned(uint8 slot, uint256 index) external view returns (bool);
    function incomingFunded(uint8 slot, uint256 index) external view returns (bool);
    function fund(uint8 slot, uint256 index) external;
    function returnFunds(uint8 slot, uint256 index) external;
}

contract V12Relay {
    error InvalidPair();
    error WrongStage();
    error InvalidGroup();
    error StaleProgress();
    error InvalidBacking();

    bytes32 private constant SCHEMA = keccak256("ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12");
    uint256 private constant PAGE = 8;
    uint256 private constant SLOTS = 6;
    address private immutable self = address(this);
    uint256 private immutable chain = block.chainid;
    IRelayPeer public immutable source;
    IRelayPeer public immutable destination;
    bytes32 private immutable sourceCode;
    bytes32 private immutable destinationCode;

    constructor(IRelayPeer from, IRelayPeer to) {
        if (from == to || address(from.access()) == address(to.access())) revert InvalidPair();
        _checkPeer(from);
        _checkPeer(to);
        source = from;
        destination = to;
        sourceCode = address(from).codehash;
        destinationCode = address(to).codehash;
    }

    function _checkPeer(IRelayPeer peer) private view {
        if (peer.SCHEMA() != SCHEMA || peer.SLOTS() != SLOTS || peer.MAX_ROWS() != PAGE
            || peer.access().canonicalHandoff() != address(peer)) revert InvalidPair();
    }

    function _pair(bytes32 id, uint8 slot, uint8 fromPhase, uint8 toPhase) private view {
        if (address(this) != self || block.chainid != chain || address(source).codehash != sourceCode
            || address(destination).codehash != destinationCode) revert InvalidPair();
        IRelayAccess from = source.access();
        IRelayAccess to = destination.access();
        if (from.canonicalHandoff() != address(source) || to.canonicalHandoff() != address(destination)
            || source.destinationController() != address(to) || destination.incomingSource() != address(from)
            || id == 0 || source.handoffId() != id || destination.handoffId() != id) revert InvalidPair();
        if (slot >= SLOTS) revert InvalidGroup();
        if (source.phase() != fromPhase || destination.phase() != toPhase) revert WrongStage();
    }

    /// @notice Relay [cursor, stop) in one slot. Import reads every row from
    /// the frozen domain. The receiving coordinator independently reads it again.
    function pages(bytes32 id, bool importing, uint8 slot, uint256 cursor, uint256 stop, bytes32 expectedPrefix)
        external
    {
        _pair(id, slot, 1, 4);
        uint256 total = source.recordCount(slot);
        // LP imports write more than the other domains. These are upper
        // bounds only. Estimate the exact group before each submission.
        uint256 cap = !importing || slot == 4 ? 64 : slot == 3 ? 16 : 32;
        if (cursor >= stop || stop > total || stop - cursor > cap
            || total != destination.recordCount(slot)) revert InvalidGroup();
        if ((source.stateRoot() != 0) != importing || destination.importComplete()) revert WrongStage();
        if (importing) {
            for (uint8 i; i < slot; ++i) {
                if (destination.importCursor(i) != source.recordCount(i)
                    || destination.importRoot(i) != source.exportRoot(i)) revert WrongStage();
            }
            if (destination.importCursor(slot) != cursor || destination.importRoot(slot) != expectedPrefix) {
                revert StaleProgress();
            }
        } else if (source.exportCursor(slot) != cursor || source.exportRoot(slot) != expectedPrefix) {
            revert StaleProgress();
        }
        IRelayDomain domain = source.moduleAt(slot);
        while (cursor < stop) {
            uint256 take = stop - cursor < PAGE ? stop - cursor : PAGE;
            if (importing) {
                bytes[] memory rows = new bytes[](take);
                for (uint256 j; j < take; ++j) rows[j] = domain.canonicalExport(cursor + j);
                destination.importRows(slot, rows);
            } else {
                source.exportRows(slot, take);
            }
            cursor += take;
        }
        if (importing) {
            if (destination.importCursor(slot) != stop
                || (stop == total && destination.importRoot(slot) != source.exportRoot(slot))) revert StaleProgress();
        } else if (source.exportCursor(slot) != stop) revert StaleProgress();
    }

    /// @notice Relay exact unfinished legs, including zero-value ones. Only
    /// governance can enter cancellation or authorize either final outcome.
    function backing(bytes32 id, bool returning, uint8 slot, uint256[] calldata indices, bytes32 expectedStateRoot)
        external
    {
        _pair(id, slot, returning ? 6 : 1, returning ? 7 : 2);
        if (!destination.importComplete() || expectedStateRoot == 0 || source.stateRoot() != expectedStateRoot
            || destination.stateRoot() != expectedStateRoot) revert WrongStage();
        uint256 count = source.assetCount(slot);
        if (indices.length == 0 || indices.length > 8 || count != destination.assetCount(slot)) revert InvalidGroup();
        for (uint256 i; i < indices.length; ++i) {
            uint256 index = indices[i];
            if (index >= count || (i != 0 && indices[i - 1] >= index)) revert InvalidGroup();
            if (source.funded(slot, index) != returning || source.returned(slot, index)
                || destination.incomingFunded(slot, index) != returning) revert StaleProgress();
            if (returning) source.returnFunds(slot, index);
            else source.fund(slot, index);
            if (!source.funded(slot, index) || source.returned(slot, index) != returning
                || destination.incomingFunded(slot, index) == returning) revert InvalidBacking();
        }
    }
}
