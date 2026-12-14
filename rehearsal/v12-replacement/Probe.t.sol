// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
import {MaximumTest} from "./Maximum.t.sol";

// Focused differential control on the successful replay's input. Stop at
// the first refused group. No completion, funding, claims or terminal calls.
contract ImportProbe is MaximumTest {
    function testImportBoundary() external {
        _prepare();
        _freeze();
        _pages(false);
        bytes32 id=s.coordinator.handoffId();
        // Stale expectations must be rejected before importing anything.
        try this.pageGroup{gas:BOUND}(true,0,1,9,id){revert("stale accepted");}
        catch(bytes memory err){require(keccak256(err)==keccak256(abi.encodeWithSignature(
            "Error(string)","stale cursor")),"unexpected refusal");}
        require(d.coordinator.importCursor(0)==0,"stale advance");
        for(uint8 slot;slot<6;slot++){
            uint256 end=s.coordinator.recordCount(slot);
            uint256 size=slot==0?32:64;
            for(uint256 start;start<end;start+=size){
                uint256 stop=start+size<end?start+size:end;
                bytes32 prior=d.coordinator.importRoot(slot);
                uint256 pre=gasleft();
                try this.pageGroup{gas:BOUND}(true,slot,start,stop,id){}
                catch(bytes memory why){
                    emit log_named_uint("refused gas delta",pre-gasleft());
                    emit log_named_uint("refused domain",slot);
                    emit log_named_uint("cursor",start);
                    emit log_named_uint("end exclusive",stop);
                    emit log_named_uint("error bytes",why.length);
                    require(prior==d.coordinator.importRoot(slot) && d.coordinator.importCursor(slot)==start,
                        "non-atomic refusal");
                    uint256 total;
                    for(uint256 cursor=start;cursor<stop;cursor+=16){
                        uint256 next=cursor+16<stop?cursor+16:stop;
                        uint256 beforeCall=gasleft();
                        this.pageGroup{gas:BOUND}(true,slot,cursor,next,id);
                        uint256 used=beforeCall-gasleft();
                        total+=used;
                        emit log_named_uint("smaller group",used);
                    }
                    require(d.coordinator.importCursor(slot)==stop && d.coordinator.importRoot(slot)!=prior,
                        "incomplete recovery");
                    emit log_named_uint("split gas delta",total);
                    return;
                }
            }
        }
        revert("expected control did not reproduce");
    }
}
