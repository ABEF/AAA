"""Read all V12 bindings on the populated synthetic graph, without changing pre-seal criteria."""
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import archive
import population
import screen
from fixture import load, need, number, record
from maintenance import data
from seed import hx
from bindings import sha, streams


def verify(args):
    folder=args.output.resolve()
    folder.mkdir(exist_ok=False)
    ctx,info,_,node=screen.restart(args,folder)
    a=ctx['contracts']
    inputs=load(args.cache/'preflight-002/construction/offline-plan.json',
                'b8666e35790f4e5682ab7dcf62dd69e1b4befb4920ed8ba65ac12cda5477e386')['inputs']['inputs']
    _,normal=streams(args.comparison)
    body=normal['contracts']['src/ZZZRoyaltyRewards.sol']['ZZZRoyaltyRewards']
    ledger=bytes.fromhex(body['evm']['bytecode']['object'])
    # Use the known synthetic metadata URI, never the placeholder sold as a launch URI.
    inventory=archive.REVIEW['expected_bindings'](a,inputs,ledger,build_profile=archive.PROFILE)
    # Differences between a constructed, unconfigured graph and this particular
    # already operating fixture are explicit here, never in the release checker.
    changes={
        ('access','bootstrap()'):0, ('access','isSealed()'):1,
        ('nft','mintedCount()'):1000, ('seadrop_mint','configured()'):1,
        ('seadrop_mint','totalMinted()'):1000, ('royalty_rewards','mintEnd()'):ctx['sale_end'],
        ('activation_assets','zzz()'):number(a['zzz']), ('migration','currentZZZ()'):number(a['zzz']),
        ('rebalance_confirmation','maxObservationGap()'):300, ('rewards','assetCount()'):2,
        ('rewards','isAsset(address)'):1, ('vault','bucketCount()'):1, ('liquidity','activeSecondaryCount()'):1}
    with node as local:
        screen.verify(local,ctx,info)
        h=local.head()
        checked=[]
        for (role,sig,values),(expected,_) in inventory.items():
            if (role,sig) in changes:
                need(number(expected)!=changes[role,sig], 'Spurious lifecycle difference')
                expected=hx(changes.pop((role,sig)))
            args_int=[number(v) if v.startswith('0x') else int(v) for v in values]
            result=local.call('eth_call',dict(to=a[role],data=data(sig,*args_int),gas=hex(1_000_000)),'latest')
            need(result==expected,'Unexpected wiring: '+role+' '+sig)
            checked.append([role,sig,values,expected])
        need(not changes and len(checked)==124 and local.head()==h,'Readback coverage')
        need(population.read(local,ctx,'royalty_rewards','assetCount()')==65 and
             population.read(local,ctx,'activation_entry','access()')==number(a['access']) and
             population.read(local,ctx,'rebalance_confirmation','duration()')==600 and
             population.read(local,ctx,'rebalance_confirmation','requireReferenceExit()')==1,
             'Activation or adjustment controls')
        record(folder/'bindings.json',dict(anchor=h['hash'],runtime_graph_sha256=screen.GRAPH_SHA,
              calls=len(checked), modules=sum(s=='module(bytes32)' for _,s,_,_ in checked),
              expected_lifecycle_changes=13,synthetic_metadata_uri=True,
              observed_sha256=sha(screen.canonical(checked)),full_authority_history=False,
              release_approved=False,seal_calls=0))


if __name__=='__main__':
    cli=screen.parser()
    cli.add_argument('--comparison',type=Path,required=True)
    verify(cli.parse_args())
