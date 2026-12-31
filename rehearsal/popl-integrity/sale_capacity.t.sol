// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;

// Template for sale_capacity.py. The allocation already contains every contract.
interface Vm {
    function chainId(uint256) external;
    function loadAllocs(string calldata) external;
    function warp(uint256) external;
    function prank(address) external;
    function deal(address, uint256) external;
    function etch(address, bytes calldata) external;
    function readFileBinary(string calldata) external view returns(bytes memory);
    function toString(uint256) external pure returns(string memory);
}
interface Read {
    function governance() external view returns(address);
    function mintEnd() external view returns(uint64);
    function phaseMinted(uint8) external view returns(uint256);
    function totalMinted() external view returns(uint256);
    function lifetimeMinted(address) external view returns(uint256);
    function allowlistMinted(address) external view returns(uint256);
    function originalMintRecipient(uint256) external view returns(address);
    function mintedCount() external view returns(uint256);
    function tokenAtOrdinal(uint256) external view returns(uint256);
    function mintOrdinalOf(uint256) external view returns(uint256);
    function mintStageOf(uint256) external view returns(uint8);
    function traitsReady(uint256) external view returns(bool);
    function rarityOf(uint256) external view returns(uint8);
    function paletteOf(uint256) external view returns(uint8);
    function patternOf(uint256) external view returns(uint8);
    function colorOf(uint256) external view returns(uint8);
    function ownerOf(uint256) external view returns(address);
    function transferFrom(address,address,uint256) external;
    function sharesOf(uint256) external view returns(uint256);
    function weightOf(uint256) external view returns(uint256);
}
contract SaleCapacity {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    Read constant nft = Read(ROLE_NFT_ADDR);
    Read constant book = Read(ROLE_SEADROP_MINT_ADDR);
    Read constant access = Read(ROLE_ACCESS_ADDR);
    Read constant vault = Read(ROLE_VAULT_ADDR);
    Read constant royalties = Read(ROLE_ROYALTIES_ADDR);
    address constant drop = ROLE_SEADROP_ADDR;
    address constant team = address(100001);
    address constant allow = address(100002);
    address constant payer = address(100000);
    address constant fee = address(65261);
    address constant creator = address(41122);
    uint256 constant price = 0.05 ether;
    uint256 constant end = 1796862479;
    uint256 count;
    bytes order;

    function fixture(string memory label, uint256 i) private view returns(bytes memory) {
        return vm.readFileBinary(string.concat("fixture/", label, vm.toString(i)));
    }

    function verifyOrdinal(uint256 ord, uint8 phase, address buyer) private view {
        uint256 id = nft.tokenAtOrdinal(ord);
        require(id != 0 && nft.mintOrdinalOf(id) == ord && nft.ownerOf(id) == buyer &&
            book.originalMintRecipient(ord) == buyer && nft.mintStageOf(id) == phase, "identity");
        uint256 x = (uint256(uint8(order[2*ord-2])) << 8) | uint8(order[2*ord-1]);
        require(nft.traitsReady(id) && nft.rarityOf(id) == (x >> 11)
            && nft.paletteOf(id) == ((x >> 5) & 63) && nft.patternOf(id) == ((x >> 3) & 3)
            && nft.colorOf(id) == (x & 7), "fixed art");
        require(vault.sharesOf(id) == 0 && royalties.weightOf(id) == 0, "Dormant");
    }

    function issue(uint8 phase, address buyer, uint256 qty, bytes memory data, bool expect) private {
        address sender = phase == 2 && buyer == allow ? payer : buyer;
        uint256 gross = phase == 1 ? 0 : price*qty;
        uint256 net = expect ? gross : 0;
        uint256 paidFee = net * 250 / 10000;
        uint256 oldFee = fee.balance;
        uint256 oldCreator = creator.balance;
        uint256 lifetime = book.lifetimeMinted(buyer);
        uint256 inStage = book.phaseMinted(phase);
        uint256 inAllow = book.allowlistMinted(buyer);
        uint256 input = sender.balance;
        uint256 dropBalance = drop.balance;
        require(input >= gross, "funding");
        vm.prank(sender);
        (bool ok, bytes memory ret) = drop.call{gas:12_000_000, value:gross}(data);
        require(ok == expect && (ok ? ret.length == 0 : ret.length >= 4), "checkout result");
        require(fee.balance == oldFee + paidFee && creator.balance == oldCreator + net - paidFee
            && sender.balance == input - net && drop.balance == dropBalance, "settlement");
        uint256 added = expect ? qty : 0;
        require(book.lifetimeMinted(buyer) == lifetime + added && book.phaseMinted(phase) == inStage + added
            && book.allowlistMinted(buyer) == inAllow + (phase == 2 ? added : 0), "stage books");
        uint256 last = count + added;
        for (uint256 i=count+1; i<=last; ++i) verifyOrdinal(i, phase, buyer);
        count = last;
        require(book.totalMinted() == last && nft.mintedCount() == last && nft.tokenAtOrdinal(last+1) == 0,
            "supply and rollback");
    }

    function fcfs(address buyer, uint256 qty, bool ok) private {
        bytes memory data = abi.encodeWithSignature("mintPublic(address,address,address,uint256)",
                                                   address(nft), fee, address(0), qty);
        issue(3, buyer, qty, data, ok);
    }

    function campaign(uint256 free, uint256 paid, uint256 remaining) private {
        vm.chainId(4663);
        vm.warp(1796257689);
        vm.loadAllocs("fixture/genesis.json");
        require(nft.mintedCount() == 0 && royalties.mintEnd() == end && creator.code.length == 0, "seed");
        order = vm.readFileBinary("fixture/art");
        address gov = access.governance();
        for (uint256 i; i<6; ++i) {
            address target = i == 1 ? address(book) : address(nft);
            bytes memory data = fixture("config", i);
            vm.prank(gov);
            (bool ok,) = target.call{gas:12_000_000}(data);
            require(ok, "config");
        }
        uint256 startFee = fee.balance;
        uint256 startCreator = creator.balance;
        uint256 startNFT = address(nft).balance;
        uint256 startVault = address(vault).balance;
        uint256 startRoyalties = address(royalties).balance;
        vm.warp(end-299);
        for (uint256 i; i<free;) {
            uint256 q = free-i >= 4 ? 4 : 1;
            issue(1, team, q, fixture("team", q), true);
            i += q;
        }
        vm.warp(end-199);
        vm.deal(payer, 1 ether);
        vm.deal(allow, 1 ether);
        issue(2, allow, 1, fixture("allow", 0), true);
        uint256 moved = nft.tokenAtOrdinal(free+1);
        vm.prank(allow);
        nft.transferFrom(allow, address(200000), moved);
        issue(2, allow, 1, fixture("allow", 0), false);
        for (uint256 i=1; i<paid; ++i) {
            address wallet = address(uint160(101000+i-1));
            vm.deal(wallet, 1 ether);
            issue(2, wallet, 1, fixture("allow", i), true);
        }
        vm.warp(end-99);
        fcfs(allow, 4, false);
        fcfs(allow, 3, true);
        for (uint256 i; i<(remaining-4)/4; ++i) {
            address wallet = address(uint160(300000+i));
            vm.deal(wallet, 1 ether);
            fcfs(wallet, 4, true);
        }
        vm.warp(end);
        address a = address(400000);
        address b = address(400001);
        vm.deal(a, 1 ether);
        vm.deal(b, 1 ether);
        require(count+1 == 1000-(20-free), "last eligible ordinal");
        fcfs(a, 2, false);
        vm.etch(creator, hex"60006000fd");
        fcfs(a, 1, false);
        vm.etch(creator, "");
        fcfs(b, 1, true);
        fcfs(a, 1, false);
        require(book.lifetimeMinted(a) == 0 && book.lifetimeMinted(b) == 1 &&
            book.lifetimeMinted(allow) == 4 && nft.ownerOf(moved) == address(200000)
            && book.originalMintRecipient(free+1) == allow, "original recipient and competing requests");
        require(book.phaseMinted(1) == free && book.phaseMinted(2) == paid && book.phaseMinted(3) == remaining,
            "final counts");
        uint256 gross = (paid+remaining)*price;
        require(fee.balance == startFee + gross/40 && creator.balance == startCreator + gross - gross/40 &&
            address(nft).balance == startNFT && address(vault).balance == startVault
            && address(royalties).balance == startRoyalties, "sale balances");
    }

    function testFullSale() external { campaign(20, 500, 480); }
    function testPartialSale() external { campaign(13, 400, 580); }
}
