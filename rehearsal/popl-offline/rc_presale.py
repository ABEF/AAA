"""Check RC1 Merkle presales, proof replacement and public capacity, in memory only."""
import argparse
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))
from rc_handoff import ROLES, read, need, labels, runner, sha

SEED = '746cd539f8d20554d0b0233cb36df863a4a0f1f7f2590418299207d42aef10ce'
BASE = '54ebef5a6c21fd5007b0fafb98fb46ed737a51f8f27640dc1aed92c66d6c1fe5'
LOADER = '1affee5f57d773928dc3fac70de60fc034fd1be1d954128ea6045d27f47b791b'
ORDER = '971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646'
PRICE = 5 * 10**16


def addr(i):
    return '0x'+format(i,'040x')


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    capsule = a.capsule.resolve(strict=True)
    loader = HERE/'vault_rc_review.py'
    read(loader,LOADER)
    d = runpy.run_path(str(loader))['load'](capsule)
    from zzz_ops import opensea_drop as drop, preseal_plan
    from zzz_ops.abi import keccak256
    need(roles['seadrop']==d.SEADROP and
         '0x'+keccak256(bytes.fromhex(json.loads(seed)['alloc'][d.SEADROP]['code'][2:])).hex()==d.SEADROP_HASH,'SeaDrop')
    artwork = capsule/'src/libraries/ZZZFixedArtwork.sol'
    raw, = re.findall(rb'ORDER = hex"([0-9a-fA-F]+)"',artwork.read_bytes())
    need(len(raw)==4000 and keccak256(bytes.fromhex(raw.decode())).hex()==ORDER,'Order')
    payer, team, allow, first, second = [addr(i) for i in range(100000,100005)]
    fee = addr(65261)
    policy = dict(schema=1,chain_id='4663',nft_contract=roles['nft'],seadrop=d.SEADROP,
                  seadrop_runtime_keccak256=d.SEADROP_HASH,creator_payout_address=addr(41122),
                  fee_recipient=fee,fee_bps='250',mint_price_wei=str(PRICE),max_batch='4',
                  public_wallet_limit='4',allowed_payers=[payer],release_unused_team_to_public=False,
                  review_notes_sha256=d.sha(b'RC1 synthetic presale rotation'),
                  source_sha256=drop.source_identity(source_capsule=capsule))
    for i,phase in enumerate(('team','allowlist','public')):
        policy[phase+'_window'] = dict(start=str(1796862180+i*100),end=str(1796862279+i*100))
    def plan(team_quota,listed):
        req = dict(policy,team_allocation=str(team_quota),allowlist_allocation=str(len(listed)),
                   team=[dict(address=team,quantity='2')],allowlist=listed)
        return drop.prepare(req,source_capsule=capsule)
    others = [addr(101000+i) for i in range(498)]
    initial = plan(20,[allow,first,*others])
    revised = plan(20,[allow,second,*others])
    compact = plan(996,[allow,first,second])
    need(initial['allowlist_root']!=revised['allowlist_root'],'changed root')
    def proof(m,who,n):
        entry, = [v for v in m['proofs'] if v['minter']==who]
        need(len(entry['proof'])>0,'nontrivial proof')
        args = [int(roles['nft'],16),int(fee,16),int(who,16),n]
        args.extend(int(entry['mint_params'][k]) for k in drop.PARAM_FIELDS)
        need(len(args)==12,'static parameters')
        args += [13*32,len(entry['proof']),*(int(x,16) for x in entry['proof'])]
        return keccak256(drop.ALLOWLIST_MINT.encode()).hex()[:8]+''.join(format(i,'064x') for i in args)
    abi = preseal_plan._ABI(d.Artifacts(build_profile=d.GUARDED_BUILD_PROFILE,source_capsule=capsule))
    names = {role:name for role,name,_ in d.TOP}
    def configure(m,mode):
        steps = [('nft','setMintPaused',[True])]
        if mode!='singleton':
            steps.append(('seadrop_mint','configure',[m['mint_config'],str(PRICE),m['review_hash']]))
        if mode=='full':
            steps.append(('nft','updatePublicDrop',[d.SEADROP,m['public_drop']]))
        if mode!='helper':
            steps.append(('nft','updateAllowList',[d.SEADROP,dict(merkleRoot=m['allowlist_root'],
                           publicKeyURIs=[],allowListURI='ar://'+'A'*43+'/fixture/')]))
        if mode=='full':
            steps.append(('nft','updatePayer',[d.SEADROP,payer,True]))
        steps.append(('nft','setMintPaused',[False]))
        lines = []
        for role,method,values in steps:
            payload = abi.encode(names[role],method,values)[1][2:]
            name = 'book' if role=='seadrop_mint' else 'nft'
            lines.append(f'setup(address({name}),hex"{payload}");')
        return '\n        '.join(lines)
    template = (HERE/'rc_presale.sol.inc').read_bytes()
    base = read(HERE.parent/'popl-integrity/sale_capacity.t.sol',BASE).decode('ascii')
    src = base[:base.index('    function issue(')]+template.decode('ascii')
    src = src.replace('interface Read {','''interface Read {
    function sequence() external view returns(uint256);
    function minting() external view returns(bool);
    function activeRecipient() external view returns(address);
    function royaltiesOpenAt() external view returns(uint256);
    function currentPhase() external view returns(uint8);''')
    src = src.replace('interface Vm {','''interface Vm {
    function snapshotState() external returns(uint256);
    function revertToState(uint256) external returns(bool);''')
    for role in ('nft','seadrop_mint','access','vault','royalties','seadrop'):
        src = src.replace('ROLE_'+role.upper()+'_ADDR','address(uint160(0x00'+roles[role][2:]+'))')
    mapping = dict(DEFAULT_SETUP=configure(initial,'full'),COMPRESSED_SETUP=configure(compact,'full'),
                   CHANGE_HELPER=configure(revised,'helper'),CHANGE_SINGLETON=configure(revised,'singleton'),
                   FREE_TWO=proof(initial,team,2),ALLOW_FIRST=proof(initial,allow,1),
                   ALLOW_OLD=proof(initial,first,1),ALLOW_REFRESH=proof(revised,allow,1),
                   ALLOW_NEW=proof(revised,second,1),SMALL_TEAM=proof(compact,team,1),
                   SMALL_ALLOW=proof(compact,allow,1),ORDER_BYTES=raw[:28].decode())
    for k,v in mapping.items():
        need(k in src,k)
        src = src.replace(k,v)
    a.output.mkdir(exist_ok=False)
    obs = labels(runner(a,'presale',seed,src))
    need(obs=={'actual allocation refusals':'11','actual allocation mints':'7','creator wei':'243750000000000000',
               'fees wei':'6250000000000000','compressed mints':'5','compressed refusals':'2','team reserved':'995'},
         'Expected allocation and settlement')
    result = dict(state=SEED,roles=ROLES,harness=sha(src.encode('ascii')),template=sha(template),observed=obs,
                  script=sha(Path(__file__).read_bytes()),receipt=sha((a.output/'presale/private-run.txt').read_bytes()),
                  base=BASE,order_keccak=ORDER,loader=LOADER,unit_price_wei=str(PRICE),fee_bps=250,
                  plan_sha256=[sha(drop.canonical(p)) for p in (initial,revised,compact)],
                  scope='Synthetic local RC1 Merkle proofs. Independent 20/500/480 and 996/3/1 branches. '
                        'No live platform or fee approval, gas estimate, real wallet or full campaign proof.',
                  deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print(obs)


if __name__=='__main__':
    cli = argparse.ArgumentParser(allow_abbrev=False)
    for arg in ('fixture','roles','capsule','forge','solc','output'):
        cli.add_argument('--'+arg,type=Path,required=True)
    main(cli.parse_args())
