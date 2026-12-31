    // All calls to the candidate remain direct top-level external calls.
    // Probe the same predecessor twice in the VM, keeping only the split path.
    function _pageSplit(bool importing,uint8 slot,uint256 cursor,uint256 stop,bytes32 id,bytes32 prefix,
                        uint256 used,uint256 saved) private {
        I c=importing?d.coordinator:s.coordinator;
        bytes32 original=importing?c.importRoot(slot):c.exportRoot(slot);
        require(vm.revertToState(saved),"page snapshot");
        uint256 cap=used*3/4;
        require(cap<BOUND,"page probe above budget");
        (bool ok,bytes memory err)=address(relay).call{gas:cap}(
            abi.encodeCall(relay.pages,(id,importing,slot,cursor,stop,prefix)));
        require(!ok && (importing?c.importCursor(slot):c.exportCursor(slot))==cursor &&
            (importing?c.importRoot(slot):c.exportRoot(slot))==prefix,"page rollback");
        uint256 middle=cursor+(stop-cursor)/2;
        uint256 pre=gasleft();
        relay.pages{gas:cap}(id,importing,slot,cursor,middle,prefix);
        uint256 a=pre-gasleft();
        bytes32 next=importing?c.importRoot(slot):c.exportRoot(slot);
        require((importing?c.importCursor(slot):c.exportCursor(slot))==middle && next!=prefix,"middle");
        pre=gasleft();
        relay.pages{gas:cap}(id,importing,slot,middle,stop,next);
        uint256 b=pre-gasleft();
        require((importing?c.importCursor(slot):c.exportCursor(slot))==stop &&
            (importing?c.importRoot(slot):c.exportRoot(slot))==original,"page split drift");
        _logSplit(importing?"import":"export",used,cap,a,b,err.length);
    }

    function _legSplit(bool undo,uint8 slot,uint256[] memory indices,bytes32 id,bytes32 root,
                       uint256 used,uint256 saved,Leg[] memory check) private {
        require(vm.revertToState(saved) && indices.length==8,"leg snapshot");
        uint256 cap=used*3/4;
        require(cap<BOUND,"leg probe above budget");
        (bool ok,bytes memory err)=address(relay).call{gas:cap}(
            abi.encodeCall(relay.backing,(id,undo,slot,indices,root)));
        require(!ok,"leg cap unexpectedly passed");
        address from=_holder(undo?d:s,slot);
        address to=_holder(undo?s:d,slot);
        uint256[] memory first=new uint256[](4);
        uint256[] memory second=new uint256[](4);
        for(uint256 k;k<8;k++){
            uint256 j=indices[k];
            require(s.coordinator.funded(slot,j)==undo && !s.coordinator.returned(slot,j) &&
                relay.destination().incomingFunded(slot,j)==undo,"flag rollback");
            require(check[k].old==_balance(check[k].token,from) &&
                check[k].prior==_balance(check[k].token,to),"balance rollback");
            if(k<4)first[k]=j;else second[k-4]=j;
        }
        uint256 pre=gasleft();
        relay.backing{gas:cap}(id,undo,slot,first,root);
        uint256 a=pre-gasleft();
        pre=gasleft();
        relay.backing{gas:cap}(id,undo,slot,second,root);
        uint256 b=pre-gasleft();
        _logSplit(undo?"return":"fund",used,cap,a,b,err.length);
        // Caller rechecks every flag and both asset deltas after the split.
    }

    function _logSplit(string memory label,uint256 used,uint256 cap,uint256 a,uint256 b,uint256 reasonSize) private {
        emit log_named_uint(string.concat(label," original"),used);
        emit log_named_uint(string.concat(label," cap"),cap);
        emit log_named_uint(string.concat(label," left"),a);
        emit log_named_uint(string.concat(label," right"),b);
        emit log_named_uint(string.concat(label," refusal bytes"),reasonSize);
    }

    function _slotPeak(string memory label,uint8 slot,uint256 used) private {
        emit log_named_uint(string.concat(label," peak ",string(abi.encodePacked(bytes1(48+slot)))),used);
    }

    function _isolation() private {
        ColdSentinel control=new ColdSentinel();
        (uint256 first,uint256 second)=control.costs(0);
        (uint256 again,uint256 repeated)=control.costs(0);
        require(first==again && second==repeated,"cold accounting");
        emit log_named_uint("first read",first);
        emit log_named_uint("second read",second);
        emit log_named_uint("next call read",again);
    }
