"""Rehearse RC1 price, creator, fee and deadline transitions in an offline EVM."""
import argparse
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rc_presale import ROLES, SEED, BASE, LOADER, ORDER, PRICE, addr, read, need, labels, runner, sha

PREFIX = '8f36e4557af9de31291c79df8c3c11e68cb9fbde7f3d656515f9c1ab5c7d890f'
FORGE = '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101'
SOLC = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
ODD = PRICE + 19
END = 1796862479

CHECK = r"""
    event log_named_bytes(string name,bytes value);
    address constant nominee=address(100006);
    uint256 constant revised=price+19;
    uint256 constant changedEnd=end+173;
    uint256 oldNet;
    uint256 newNet;
    uint256 fees;
    uint256 spent;

    function refuse(address target,bytes memory op) private {
        vm.prank(access.governance());
        (bool ok,bytes memory ret)=target.call{gas:12000000}(op);
        require(!ok && ret.length>=4,"operator refusal");
    }

    function buy(uint8 phase,address buyer,uint256 amount,uint256 gross,bytes memory op,
                 bool success,bool rotated,uint256 rate) private {
        uint256 beforePhase=book.phaseMinted(phase);
        uint256 beforeBuyer=book.lifetimeMinted(buyer);
        uint256 beforeListed=book.allowlistMinted(buyer);
        if(success) vm.recordLogs();
        vm.prank(payer);
        (bool ok,bytes memory ret)=drop.call{value:gross,gas:12000000}(op);
        require(ok==success && (ok ? ret.length==0 : ret.length>=4),"checkout");
        if(!ok) {
            ++rejected;
            amount=0;
        } else {
            emit log_named_bytes("checkout events",abi.encode(vm.getRecordedLogs()));
            uint256 take=gross*rate/10000;
            fees+=take;
            spent+=gross;
            if(rotated) newNet+=gross-take;
            else oldNet+=gross-take;
        }
        require(creator.balance==initialCreator+oldNet && nominee.balance==newNet &&
            fee.balance==initialFee+fees && payer.balance==1 ether-spent && drop.balance==initialDrop &&
            spent==fees+oldNet+newNet,"settlement");
        require(book.phaseMinted(phase)==beforePhase+amount && book.lifetimeMinted(buyer)==beforeBuyer+amount &&
            book.allowlistMinted(buyer)==beforeListed+(phase==2 ? amount : 0),"rights");
        for(uint256 i=1;i<=amount;++i) {
            verifyOrdinal(count+i,phase,buyer);
            require(nft.originalMintRecipient(nft.tokenAtOrdinal(count+i))==buyer,"original recipient");
        }
        count+=amount;
        require(book.totalMinted()==count && vault.sequence()==count && nft.mintedCount()==count &&
            nft.tokenAtOrdinal(count+1)==0 && book.originalMintRecipient(count+1)==address(0) &&
            book.lifetimeMinted(payer)==0 && !book.minting() && book.activeRecipient()==address(0),"slots");
    }

    function creatorChange() private {
        INITIAL
        atTime(end-270,1);
        buy(1,team,1,0,hex"FREE",true,false,0);
        atTime(end-195,2);
        NOMINATE
        // A nomination by itself does not change primary-sale proceeds.
        buy(2,allow,1,price,hex"FIRST",true,false,250);
        PAUSE
        TOO_EARLY
        vm.prank(nominee);
        policy.acceptMintRecipient();
        // Deliberately reopen too soon only in this mismatch control.
        RESUME
        buy(2,firstExtra,1,price,hex"SECOND",false,true,250);
        PAUSE
        ACCEPTED
        RESUME
        // Same proof and original payment. The new creator can fail delivery.
        vm.etch(nominee,hex"60006000fd");
        vm.expectCall(nominee,price-price/40,bytes(""));
        buy(2,firstExtra,1,price,hex"SECOND",false,true,250);
        vm.etch(nominee,hex"");
        buy(2,firstExtra,1,price,hex"SECOND",true,true,250);
    }

    function priceChange() private {
        atTime(end-150,2);
        PAUSE
        SET_PRICE
        STALE_QUOTE
        STALE_ROOT
        AMEND_PRICE
        RESUME
        buy(2,secondExtra,1,price,hex"THIRD_OLD",false,true,250);
        buy(2,secondExtra,1,price,hex"THIRD_NEW",false,true,250);
        buy(2,secondExtra,1,revised,hex"THIRD_NEW",true,true,250);
        require(book.allowlistMinted(allow)==1 && book.allowlistMinted(firstExtra)==1,"old counts");
    }

    function publicChange() private {
        atTime(end-95,3);
        bytes memory pending=abi.encodeWithSignature("mintPublic(address,address,address,uint256)",
            address(nft),fee,outsider,3);
        PAUSE
        BAD_RATE_ROOT
        AMEND_RATE
        RESUME
        // Gross price and fee recipient unchanged. PUBLIC calldata does not commit the rate.
        uint256 batchTake=(3*revised)*333/10000;
        require(batchTake!=3*(revised*333/10000),"batch rounding control");
        vm.etch(fee,hex"60006000fd");
        vm.expectCall(fee,batchTake,bytes(""));
        buy(3,outsider,3,3*revised,pending,false,true,333);
        vm.etch(fee,hex"");
        buy(3,outsider,3,3*revised,pending,true,true,333);

        atTime(end-22,3);
        PAUSE
        AMEND_END
        RESUME
        bytes memory last=abi.encodeWithSignature("mintPublic(address,address,address,uint256)",
            address(nft),fee,outsider,1);
        // Last dependency still has the old cutoff. Even a current-window mint must fail.
        buy(3,outsider,1,revised,last,false,true,333);
        PAUSE
        EXTEND_END
        RESUME
        require(royalties.mintEnd()==changedEnd && royalties.royaltiesOpenAt()==changedEnd+3600,"new cutoff");
        atTime(changedEnd,3);
        buy(3,outsider,1,revised,last,true,true,333);
        atTime(changedEnd+1,0);
        TOO_LATE
        atTime(end+3600,0);
        require(!royalties.royaltiesOpen(),"old cutoff");
        atTime(changedEnd+3599,0);
        require(!royalties.royaltiesOpen(),"early cutoff");
        atTime(changedEnd+3600,0);
        require(royalties.royaltiesOpen(),"late cutoff");
    }

    function testMaximum() public {
        start();
        require(nominee.balance==0 && nominee.code.length==0 && fee.code.length==0,"fixture recipients");
        creatorChange();
        priceChange();
        publicChange();
        require(book.phaseMinted(1)==1 && book.phaseMinted(2)==3 && book.phaseMinted(3)==4 &&
            book.lifetimeMinted(outsider)==4 && book.lifetimeMinted(team)==1,"final stage counts");
        emit log_named_uint("issued",count);
        emit log_named_uint("checkout refusals",rejected);
        emit log_named_uint("prior creator wei",oldNet);
        emit log_named_uint("new creator wei",newNet);
        emit log_named_uint("platform wei",fees);
        emit log_named_uint("paid wei",spent);
        emit log_named_uint("opening",royalties.royaltiesOpenAt());
    }
}
"""


def main(a):
    read(a.forge, FORGE)
    read(a.solc, SOLC)
    seed = read(a.fixture/'private-genesis.json', SEED)
    roles = json.loads(read(a.roles, ROLES))[0]
    capsule = a.capsule.resolve(strict=True)
    loader = HERE/'vault_rc_review.py'
    read(loader, LOADER)
    release = runpy.run_path(str(loader))['load'](capsule)
    from zzz_ops import opensea_drop as drop, preseal_plan
    from zzz_ops.abi import keccak256
    singleton = roles['seadrop']
    code = json.loads(seed)['alloc'][singleton]['code']
    need(singleton==release.SEADROP and '0x'+keccak256(bytes.fromhex(code[2:])).hex()==release.SEADROP_HASH, 'SeaDrop')
    raw, = re.findall(rb'ORDER = hex"([0-9a-fA-F]+)"', (capsule/'src/libraries/ZZZFixedArtwork.sol').read_bytes())
    need(len(raw)==4000 and keccak256(bytes.fromhex(raw.decode())).hex()==ORDER, 'Order')
    payer, team, first, second, third = [addr(i) for i in range(100000,100005)]
    nominee, fee = addr(100006), addr(65261)
    policy = dict(schema=1, chain_id='4663', nft_contract=roles['nft'], seadrop=singleton,
                  seadrop_runtime_keccak256=release.SEADROP_HASH, fee_recipient=fee, max_batch='4',
                  public_wallet_limit='4', allowed_payers=[payer], release_unused_team_to_public=False,
                  team_allocation='20', allowlist_allocation='500', team=[dict(address=team,quantity='2')],
                  allowlist=[first,second,third], source_sha256=drop.source_identity(source_capsule=capsule),
                  review_notes_sha256=sha(b'RC1 synthetic changes during mint'))
    for i, phase in enumerate(('team','allowlist','public')):
        policy[phase+'_window'] = dict(start=str(END-299+100*i), end=str(END-200+100*i))

    def prepare(price, rate, recipient=nominee, end=END):
        req = dict(policy, mint_price_wei=str(price), fee_bps=str(rate), creator_payout_address=recipient,
                   public_window=dict(start=str(END-99),end=str(end)))
        return drop.prepare(req, source_capsule=capsule)

    old, rotated, priced, rated, extended = plans = [
        prepare(PRICE,250,addr(41122)), prepare(PRICE,250), prepare(ODD,250), prepare(ODD,333),
        prepare(ODD,333,end=END+173)]
    roots = [p['allowlist_root'] for p in plans]
    need(roots[0]==roots[1] and roots[3]==roots[4] and len(set(roots))==3, 'Proof lifetimes')
    need(len({p['review_hash'] for p in plans})==5, 'Distinct reviews')
    abi = preseal_plan._ABI(release.Artifacts(build_profile=release.GUARDED_BUILD_PROFILE,source_capsule=capsule))
    contracts = {role:name for role,name,_ in release.TOP}

    def encode(role, method, values, reject=False):
        target = {'seadrop_mint':'book', 'nft':'nft', 'protocol_policy':'policy'}[role]
        payload = abi.encode(contracts[role],method,values)[1][2:]
        command = 'refuse' if reject else 'setup'
        return f'{command}(address({target}),hex"{payload}");'

    def amend(p, replace_proofs=True):
        operations = [encode('seadrop_mint','configure',[p['mint_config'],p['request']['mint_price_wei'],p['review_hash']]),
                      encode('nft','updatePublicDrop',[singleton,p['public_drop']])]
        if replace_proofs:
            data = dict(merkleRoot=p['allowlist_root'],publicKeyURIs=[],allowListURI='ar://'+'A'*43+'/fixture/')
            operations.append(encode('nft','updateAllowList',[singleton,data]))
        return '\n        '.join(operations)

    def proof(p, who):
        item, = [v for v in p['proofs'] if v['minter']==who]
        need(item['proof'], 'Nontrivial proof')
        args = [int(roles['nft'],16),int(fee,16),int(who,16),1]
        args.extend(int(item['mint_params'][k]) for k in drop.PARAM_FIELDS)
        need(len(args)==12,'Parameters')
        args += [13*32,len(item['proof']),*(int(x,16) for x in item['proof'])]
        return keccak256(drop.ALLOWLIST_MINT.encode()).hex()[:8]+''.join(format(i,'064x') for i in args)

    base = read(HERE.parent/'popl-integrity/sale_capacity.t.sol',BASE).decode('ascii')
    template = read(HERE/'rc_presale.sol.inc',PREFIX).decode('ascii')
    src = base[:base.index('    function issue(')]+template[:template.index('    function mint(')]+CHECK
    src = src.replace('interface Read {','''interface Read {
    function sequence() external view returns(uint256);
    function minting() external view returns(bool);
    function activeRecipient() external view returns(address);
    function royaltiesOpenAt() external view returns(uint256);
    function royaltiesOpen() external view returns(bool);
    function acceptMintRecipient() external;
    function currentPhase() external view returns(uint8);''')
    src = src.replace('interface Vm {','''interface Vm {
    struct Log {bytes32[] topics; bytes data; address emitter;}
    function recordLogs() external;
    function getRecordedLogs() external returns(Log[] memory);
    function expectCall(address,uint256,bytes calldata) external;''')
    src = src.replace('contract SaleCapacity {','contract SaleCapacity { Read constant policy=Read(ROLE_PROTOCOL_POLICY_ADDR);')
    for role in ('nft','seadrop_mint','access','vault','royalties','seadrop','protocol_policy'):
        src = src.replace('ROLE_'+role.upper()+'_ADDR','address(uint160(0x00'+roles[role][2:]+'))')
    pause = encode('nft','setMintPaused',[True])
    resume = encode('nft','setMintPaused',[False])
    mapping = dict(
        ORDER_BYTES=raw[:32].decode(),
        INITIAL=pause+amend(old)+encode('nft','updatePayer',[singleton,payer,True])+resume,
        PAUSE=pause, RESUME=resume,
        NOMINATE=encode('protocol_policy','proposeMintRecipient',[nominee,rotated['review_hash']]),
        TOO_EARLY=encode('nft','updateCreatorPayoutAddress',[singleton,nominee],True),
        ACCEPTED=encode('nft','updateCreatorPayoutAddress',[singleton,nominee]),
        SET_PRICE=encode('protocol_policy','setMintPrice',[str(ODD),priced['review_hash']]),
        STALE_QUOTE=encode('seadrop_mint','configure',[priced['mint_config'],str(PRICE),priced['review_hash']],True),
        STALE_ROOT=encode('seadrop_mint','configure',[rotated['mint_config'],str(ODD),priced['review_hash']],True),
        AMEND_PRICE=amend(priced),
        BAD_RATE_ROOT=encode('seadrop_mint','configure',[
            dict(rated['mint_config'],merkleRoot=roots[2]),str(ODD),rated['review_hash']],True),
        AMEND_RATE=amend(rated), AMEND_END=amend(extended,False),
        EXTEND_END=encode('nft','setMintEnd',[str(END+173)]),
        TOO_LATE=encode('nft','setMintEnd',[str(END+200)],True),
        FREE=proof(old,team), FIRST=proof(old,first), SECOND=proof(old,second),
        THIRD_OLD=proof(old,third), THIRD_NEW=proof(priced,third))
    for k,v in mapping.items():
        src,n = re.subn(r'\b'+k+r'\b',lambda _:v,src)
        need(n>0,k)
    a.output.mkdir(exist_ok=False)
    for i,plan in enumerate(plans):
        (a.output/f'private-plan-{i}.json').write_bytes(drop.canonical(plan))
    log = runner(a,'changes',seed,src)
    receipts = re.findall(r'^  checkout events: 0x([0-9a-f]+)$',log,re.M)
    need(len(receipts)==6,'Mint receipt count')
    for i,receipt in enumerate(receipts):
        (a.output/f'private-logs-{i}.abi').write_bytes(bytes.fromhex(receipt))
    observed = labels(log)
    total = 2*PRICE+5*ODD
    take = 2*(PRICE//40)+ODD//40+3*ODD*333//10000+ODD*333//10000
    prior = PRICE-PRICE//40
    need(observed=={'issued':'8','checkout refusals':'6','prior creator wei':str(prior),
                    'new creator wei':str(total-take-prior),'platform wei':str(take),'paid wei':str(total),
                    'opening':str(END+173+3600)},'Settlement totals')
    result = dict(state=SEED, roles=ROLES, base=BASE, prefix=PREFIX, loader=LOADER, order_keccak=ORDER,
                  script=sha(Path(__file__).read_bytes()), harness=sha(src.encode('ascii')),
                  proof_helper=sha((HERE/'rc_presale.py').read_bytes()), runner=sha((HERE/'rc_handoff.py').read_bytes()),
                  receipt=sha((a.output/'changes/private-run.txt').read_bytes()), forge=FORGE, solc=SOLC,
                  plans=[sha(drop.canonical(p)) for p in plans],observed=observed,
                  creator_proof_reused=True, price_and_fee_each_rekeyed=True, public_calldata_reused_after_fee_change=True,
                  phase_counts=[1,3,4], price_wei=[str(PRICE),str(ODD)], platform_bps=[250,333],
                  deadline_extension_seconds=173, operator_refusals=5,
                  scope='Pinned RC1 in-memory EVM. Synthetic sparse presale lists and delegated payer. '
                        'Creator and fee delivery faults injected separately. No marketplace, live wallets, gas or publication proof.',
                  deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print(observed)


if __name__=='__main__':
    cli = argparse.ArgumentParser(allow_abbrev=False)
    for arg in ('fixture','roles','capsule','forge','solc','output'):
        cli.add_argument('--'+arg,type=Path,required=True)
    main(cli.parse_args())
