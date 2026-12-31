// Test harness fragment for the frozen guarded graph. No receiver callbacks.
    bool constant MIXED = MIXED_VALUE;
    function _recipient(uint256 ordinal) private pure returns (address) {
        return address(uint160(0x720000 + (MIXED && ordinal<=500 ? (ordinal-1)/5 : ordinal-1)));
    }
    function _redistribute() private {
        for (uint256 i=1;i<=1000;++i) {
            uint256 id = s.nft.tokenAtOrdinal(i);
            address from = s.nft.ownerOf(id);
            address to = _recipient(i);
            require(from!=to && to.code.length==0,"unexpected owner");
            vm.prank(from);
            s.nft.transferFrom(from,to,id);
            require(s.nft.ownerOf(id)==to,"transfer");
        }
        emit log_named_uint("different holders",MIXED ? 600 : 1000);
    }
    function _atFreeze() private {
        uint256 id = s.nft.tokenAtOrdinal(2);
        address from = _recipient(2);
        vm.prank(from);
        _reject(s.nft,abi.encodeCall(I.transferFrom,(from,gov,id)));
        require(s.nft.ownerOf(id)==from,"frozen ownership changed");
    }
    function _interrupt(bool importing,uint8 slot,uint256 cursor,uint256 stop,bytes32 id) private {
        // Resume from the confirmed cursor, after time passes and a duplicate job arrives.
        vm.warp(block.timestamp + 420);
        I c = importing ? d.coordinator : s.coordinator;
        bytes32 h = importing ? c.importRoot(slot) : c.exportRoot(slot);
        (bool success,bytes memory err) = address(this).call{gas:BOUND}(
            abi.encodeCall(this.pageGroup,(importing,slot,cursor,stop,id)));
        require(!success && keccak256(err)==keccak256(abi.encodeWithSignature("Error(string)","stale cursor")),"accepted stale cursor");
        require((importing ? c.importCursor(slot) : c.exportCursor(slot))==stop &&
            h==(importing ? c.importRoot(slot) : c.exportRoot(slot)) && c.handoffId()==id,"checkpoint drift");
        emit log_named_uint(importing?"resume import":"resume export",stop);
    }
    function _interruptFunding(bool undo,uint8 slot,uint256 index) private {
        vm.warp(block.timestamp + 900);
        bytes memory duplicate = undo ? abi.encodeCall(I.returnFunds,(slot,index)) : abi.encodeCall(I.fund,(slot,index));
        _reject(s.coordinator,duplicate);
        require(s.coordinator.funded(slot,index) && s.coordinator.returned(slot,index)==undo,"duplicate backing transfer");
        emit log_named_uint(undo?"return checkpoint":"fund checkpoint",36);
    }
