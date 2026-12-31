    // Each slot has distinct assets in this fixture. Check exact deltas on
    // the real holders as well as classified amounts on both companions.
    struct Leg {
        address token;
        uint256 amount;
        uint256 old;
        uint256 prior;
    }

    function _fund(bool undo) internal {
        bytes32 h;
        uint256 count;
        uint256 batches;
        uint256 peakLeg;
        uint256 total;
        bytes32 id=s.coordinator.handoffId();
        bytes32 root=s.coordinator.stateRoot();
        for(uint8 slot;slot<6;slot++){
            uint256 length=s.coordinator.assetCount(slot);
            if(length==0) continue;
            address from=_holder(undo?d:s,slot);
            address to=_holder(undo?s:d,slot);
            for(uint256 start;start<length;start+=8) {
                uint256 n=length-start<8?length-start:8;
                uint256[] memory indices=new uint256[](n);
                Leg[] memory check=new Leg[](n);
                for(uint256 k;k<n;k++){
                    uint256 j=start+k;
                    indices[k]=j;
                    (address token,uint256 amount)=s.coordinator.moduleAt(slot).canonicalBacking(j);
                    (address tokenD,uint256 amountD)=d.coordinator.moduleAt(slot).canonicalBacking(j);
                    require(token==tokenD && amount==amountD,"class mismatch");
                    check[k]=Leg(token,amount,_balance(token,from),_balance(token,to));
                    h=keccak256(abi.encode(h,slot,j,token,amount));
                    if(!undo && amount>0)positive++;
                }
                uint256 pre=gasleft();
                relay.backing{gas:BOUND}(id,undo,slot,indices,root);
                uint256 used=pre-gasleft();
                if(used>peakLeg) peakLeg=used;
                total+=used;
                batches++;
                count+=n;
                if(count==36){
                    vm.warp(block.timestamp + 900);
                    (bool ok,bytes memory err)=address(relay).call{gas:BOUND}(
                        abi.encodeCall(relay.backing,(id,undo,slot,indices,root)));
                    require(!ok && bytes4(err)==V12Relay.StaleProgress.selector,"duplicate backing transfer");
                    emit log_named_uint(undo?"return checkpoint":"fund checkpoint",count);
                }
                for(uint256 k;k<n;k++){
                    Leg memory leg=check[k];
                    require(s.coordinator.funded(slot,start+k) && s.coordinator.returned(slot,start+k)==undo
                        && relay.destination().incomingFunded(slot,start+k)!=undo,"flag");
                    require(leg.old==_balance(leg.token,from)+leg.amount &&
                        leg.prior+leg.amount==_balance(leg.token,to),"delta");
                }
            }
        }
        emit log_named_uint(undo?"return groups":"fund groups",batches);
        emit log_named_uint(undo?"return group high":"fund group high",peakLeg);
        emit log_named_uint(undo?"return sum":"fund sum",total);
        require(count==legs && batches==12,"leg count");
        if(undo) require(h==backingHash,"return mismatch");
        else backingHash=h;
    }
