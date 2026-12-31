"""RC1 synthetic delegated SeaDrop checkout with gas-sensitive receivers. In-memory EVM only."""
import argparse
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from rc_handoff import ROLES, read, need, labels, runner, sha
from rc_nonce import STATE

CALLBACK="""
contract Receiver {
    error GasFloor();
    uint256 public forwarded;
    function observe() private {
        if (gasleft()<3500000) revert GasFloor();
        forwarded=gasleft();
    }
    function onERC721Received(address,address,uint256,bytes calldata) external returns(bytes4) {
        observe();
        return this.onERC721Received.selector;
    }
    receive() external payable { observe(); }
}
"""

TEST="""
    event log_named_uint(string key,uint256 value);
    function attempt(uint256 gasCap,bytes memory proof,bool accept) internal {
        uint256 beforePayer=payer.balance;
        uint256 beforeFee=fee.balance;
        uint256 beforeCreator=creator.balance;
        uint256 balance=drop.balance;
        uint256 creatorPart=price-price/40;
        vm.prank(payer);
        (bool ok,bytes memory why)=drop.call{value:price,gas:gasCap}(proof);
        require(ok==accept && (ok ? why.length==0:why.length>=4),"checkout");
        uint256 amount=accept ? 1:0;
        require(beforePayer==payer.balance+price*amount && fee.balance==beforeFee+price/40*amount &&
            creator.balance==beforeCreator+creatorPart*amount && drop.balance==balance,"payment");
        require(vault.sequence()==amount && book.totalMinted()==amount && book.lifetimeMinted(allow)==amount &&
            book.phaseMinted(2)==amount && book.allowlistMinted(allow)==amount &&
            nft.mintedCount()==amount && nft.tokenAtOrdinal(amount+1)==0,"inventory");
        if(accept) verifyOrdinal(1,2,allow);
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.warp(1796257689);
        vm.loadAllocs("private-genesis.json");
        require(vaultAddressHash()==0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d,"Vault");
        require(nft.mintedCount()==0 && creator.code.length==0 && allow.code.length==0,"seed");
        address gov=access.governance();
        bool configured;
        CONFIGURE_SALE
        vm.warp(end-199);
        vm.deal(payer,1 ether);
        bytes memory proof=hex"ALLOW_PROOF";
        bytes32 policy=vault.mintPolicyFingerprint();
        vm.prank(payer);
        (bool direct,bytes memory why)=address(vault).call{gas:12000000,value:price}(
            abi.encodeWithSignature("mintDormant(bytes32)",policy));
        require(!direct && keccak256(why)==keccak256(abi.encodeWithSignature("Unauthorized()")) &&
            vault.sequence()==0 && payer.balance==1 ether,"direct entry");
        // Preserve the same sale and delegated proof across all three attempts.
        vm.etch(allow,type(Receiver).runtimeCode);
        vm.expectCall(allow,abi.encodePacked(Receiver.onERC721Received.selector));
        attempt(3000000,proof,false);
        vm.etch(allow,"");
        vm.etch(creator,type(Receiver).runtimeCode);
        vm.expectCall(creator,price-price/40,hex"");
        attempt(3000000,proof,false);
        vm.etch(allow,type(Receiver).runtimeCode);
        attempt(12000000,proof,true);
        require(address(vault).balance==0 && address(nft).balance==0,"unsettled payment");
        emit log_named_uint("ERC721 gas",Receiver(payable(allow)).forwarded());
        emit log_named_uint("creator gas",Receiver(payable(creator)).forwarded());
    }
    function vaultAddressHash() private view returns(bytes32){return address(vault).codehash;}
}
"""


def main(a):
    receipt=json.loads(read(ROOT/'evidence/popl-integrity-20261230/SALE_LIMITS.json',
                            'ac2d6cd23d6b2bbdde546947b8e7ce198618bb980336c4ca980e28fec08e195f'))
    read(a.forge,receipt['tools']['forge'])
    read(a.solc,receipt['tools']['solc'])
    cap=a.capsule.resolve(strict=True)
    check=cap/'scripts/check-v12-construction.py'
    read(check,'0dd82ebec0efd6da90ec4edb1fe94cc0a70dd9146d4418da13ea264d30fc021e')
    runpy.run_path(str(check))['load_release'](cap)
    sys.path[1:1]=[str(HERE.parent/'v12-sale-content'),str(ROOT)]
    from zzz_ops import deployment_plan as d, preseal_plan
    import checkout as c
    from rights import _order
    roles=json.loads(read(a.roles,ROLES))[0]
    state=json.loads(read(a.seed,receipt['genesis_sha256']))
    vault=roles['vault']
    original=state['alloc'][vault]
    need(sha(bytes.fromhex(original['code'][2:]))=='684612f7e8102704fd3f55978acd439bc848e8481ffd0db18ca562b7ea97e701','source')
    original['code']=json.loads(read(a.state,STATE))['alloc'][vault]['code']
    need(roles['seadrop']==d.SEADROP and
         '0x'+c.keccak256(bytes.fromhex(state['alloc'][d.SEADROP]['code'][2:])).hex()==d.SEADROP_HASH,'SeaDrop')
    raw=json.dumps(state,sort_keys=True,separators=(',',':')).encode('ascii')
    plan=c.plan(roles,cap,False)
    abi=preseal_plan._ABI(d.Artifacts(build_profile=d.GUARDED_BUILD_PROFILE,source_capsule=cap))
    names={role:name for role,name,_ in d.TOP}
    actions=[
        ('nft','setMintPaused',[True]),
        ('seadrop_mint','configure',[plan['mint_config'],str(c.PRICE),plan['review_hash']]),
        ('nft','updatePublicDrop',[d.SEADROP,plan['public_drop']]),
        ('nft','updateAllowList',[d.SEADROP,dict(merkleRoot=plan['allowlist_root'],
                                  publicKeyURIs=[],allowListURI='ar://'+'A'*43+'/fixture/')]),
        ('nft','updatePayer',[d.SEADROP,c.PAYER,True]),
        ('nft','setMintPaused',[False])]
    steps=[]
    for role,method,values in actions:
        payload=abi.encode(names[role],method,values)[1][2:]
        name='book' if role=='seadrop_mint' else 'nft'
        steps.append(f'vm.prank(gov);(configured,)=address({name}).call{{gas:12000000}}(hex"{payload}");require(configured);')
    steps.append('order=hex"'+_order()[0].to_bytes(2,'big').hex()+'";')
    proof=c.mint(plan,c.ALLOW,c.ALLOW_USER,1,c.PAYER)['data'][2:]
    p='rehearsal/popl-integrity/sale_capacity.t.sol'
    template=read(ROOT/p,receipt['source_sha256'][p]).decode('ascii')
    src=template[:template.index('    function issue(')]
    src=src.replace('contract SaleCapacity {',CALLBACK+'\ncontract SaleCapacity {')
    src=src.replace('interface Read {','''interface Read {
    function sequence() external view returns(uint256);
    function mintPolicyFingerprint() external view returns(bytes32);''')
    src=src.replace('interface Vm {','''interface Vm {
    function expectCall(address,bytes calldata) external;
    function expectCall(address,uint256,bytes calldata) external;''')
    for role in ('nft','seadrop_mint','access','vault','royalties','seadrop'):
        src=src.replace('ROLE_'+role.upper()+'_ADDR','address(uint160(0x00'+roles[role][2:]+'))')
    src+=TEST.replace('CONFIGURE_SALE','\n'.join(steps)).replace('ALLOW_PROOF',proof)
    a.output.mkdir(exist_ok=False)
    obs=labels(runner(a,'sale',raw,src))
    need(min(int(obs[k]) for k in ('ERC721 gas','creator gas'))>=3500000,'Callback bounds')
    result=dict(state=sha(raw),original=receipt['genesis_sha256'],vault_input=STATE,harness=sha(src.encode('ascii')),
                script=sha(Path(__file__).read_bytes()),observed=obs,failed_frame=3000000,
                accepted_frame=12000000,threshold=3500000,delegated_allowlist=True,price_wei=str(c.PRICE),
                creator_wei=str(c.PRICE-c.UNIT_FEE),fee_wei=str(c.UNIT_FEE),direct_vault_refused=True,
                deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print(obs)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for arg in ('fixture','state','roles','seed','capsule','forge','solc','output'):
        cli.add_argument('--'+arg,type=Path,required=True)
    main(cli.parse_args())
