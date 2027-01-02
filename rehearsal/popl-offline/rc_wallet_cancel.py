"""Exercise competing wallet approvals on a private, preloaded RC1 state.

This lab intentionally retains the historical, synthetic LabWallet model.
No signing, live authority, queue service, Safe or transaction submission.
"""
from pathlib import Path
import argparse
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import ROLES, labels, need, read, runner, sha
from rc_turnover import ENTRY, SEED, SUPPORT

CONTROL = '40632af503a97985e16b2cf8d65bff3e8539e4d8b7bccea57eaac27dadcd3e80'
MODEL = '425fc05ae3426c5ecc19b99e8ef84cd02b0100dc9b63d069ccddfefe685570a4'
FORGE = '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101'
SOLC = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'


def run(a):
    read(a.forge,FORGE)
    read(a.solc,SOLC)
    seed=read(a.fixture/'private-genesis.json',SEED)
    roles=json.loads(read(a.roles,ROLES))[0]
    base=read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    entry=read(HERE/'rc_entry.sol.inc',ENTRY).decode('ascii')
    control=read(HERE/'rc_turnover.sol.inc',CONTROL).decode('ascii')
    model=read(HERE.parent/'popl-integrity/turnover.sol.inc',MODEL).decode('ascii')
    template=(HERE/'rc_wallet_cancel.sol.inc').read_bytes()
    constants=[]
    for name,key in dict(vault='vault',access='access',nft='nft',positions='position_manager',
                         liquidity='liquidity',rewards='rewards',royalty='royalty_rewards',fees='fees',
                         zzz='zzz',policy='protocol_policy').items():
        interface='Role' if name=='policy' else 'Read'
        constants.append(f'{interface} constant {name}={interface}(address(uint160(0x00{roles[key][2:]})));')
    # Reuse the exact previous voting code, reads and ownership/backing checks.
    wallet=model[:model.index('interface Authority')]
    head=control[:control.index('    function callAs')]
    head=head.replace('ADDRESS_CONSTANTS','\n    '.join(constants))
    head=head.replace('INTERFACES',wallet+base[base.index('struct Key'):base.index('contract WalletCutover')])
    head=head.replace('    BOOKS',base[base.index('    function funds'):base.index('    function ledger')])
    holders=entry[entry.index('    function holderSet'):entry.index('    function rawAmount')]
    need(holders.count('if(item!=id)')==1,'Holder loop changed')
    source=head.replace('    HOLDERS',holders.replace('if(item!=id)',''))+template.decode('ascii')
    a.output.mkdir(exist_ok=False)
    obs=labels(runner(a,'cancel',seed,source))
    need(set(obs)=={'first wallet nonce','second wallet nonce','ownership and backing','wallet runtime'}
         and obs['first wallet nonce']=='3' and obs['second wallet nonce']=='8'
         and all(int(obs[k],16)>0 for k in ('ownership and backing','wallet runtime')),'Outcomes')
    receipt=a.output/'cancel/private-run.txt'
    proof=dict(script=sha(Path(__file__).read_bytes()),template=sha(template),entry=ENTRY,support=SUPPORT,
               control=CONTROL,model=MODEL,forge=FORGE,solc=SOLC,roles=ROLES,state=SEED,
               harness=sha(source.encode('ascii')),receipt=sha(receipt.read_bytes()),observed=obs,
               nfts=1000,active=999,physical_positions=2,signers=3,quorum=2,
               rollback_branches=['revoked guardian','restored guardian','late vote','displaced candidate',
                                  'renominated governance','grant before revocation','cancel both','accept recipient'],
               checked=['same nonce competitors','duplicate vote','different wallet','inner failure consumes nonce',
                        'old grant on role restoration','delayed vote joins fresh vote','same wallet renomination',
                        'nomination survives nonce cancellation','separate nominee clearances',
                        'revoke then grant with fresh quorum'],
               scope='Pinned synthetic 2-of-3 LabWallet on RC1 in-memory state. No actual signatures, keys, '
                     'wallet modules, transport, external wallet, provider, finality or gas qualification.',
               submitted_transactions=0,deployment=False,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x',encoding='ascii',newline='\n') as f:
        f.write(json.dumps(proof,indent=2,sort_keys=True)+'\n')
    print('Compared',len(proof['rollback_branches']),'branches. Retained nonces',3,8)


if __name__=='__main__':
    cli=argparse.ArgumentParser(allow_abbrev=False)
    for name in ('fixture','roles','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    run(cli.parse_args())
