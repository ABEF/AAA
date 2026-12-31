"""One RC1 synthetic governance envelope. No public RPC, signing or deployment."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import GRAPH, ROLES, ROOT, labels, need, read, runner, sha
from rc_nonce import STATE

SOURCE='e8cd6930efa2765c846e845a820e824a02af2931abe623e281fedbde48741dd6'
PLAN='ab41ea5f6f9668d493f1071c24fe6fefcbbd75fd7838c2718b532fbeaf891972'
ROLES_USED=dict(access='access',actor='external_actor',manager='pool_manager',stateView='state_view',
    vault='vault',canonical='vault_canonical',pools='pools',strategy='strategy',migration='migration',
    fees='fees',rewards='rewards',positions='position_manager',liquidity='liquidity',
    nft='nft',royalty='royalty_rewards',zzz='zzz')


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    roles=json.loads(read(a.roles,ROLES))[0]
    state=json.loads(read(a.source,SOURCE))
    current=json.loads(read(a.state,STATE))
    graph=json.loads(read(ROOT/'release/vault-rc1/graph.json',GRAPH))['instances']
    need(len(graph)==39 and [k for k in graph if state['alloc'][roles[k]]['code'] !=
         current['alloc'][roles[k]]['code']]==['vault'],'Runtime mismatch')
    vault=roles['vault']
    state['alloc'][vault]['code']=current['alloc'][vault]['code']
    seed=json.dumps(state,sort_keys=True,separators=(',',':')).encode('ascii')
    plan=json.loads(read(a.plan,PLAN))
    swap,=[r for r in plan['actions'] if r['number']==1367]
    sender=swap['row']['submitted']['from']
    constants=['Read constant '+k+'=Read(address(uint160(0x00'+roles[v][2:]+')));' for k,v in ROLES_USED.items()]
    text=(HERE/'rc_wallet_move.sol.inc').read_bytes()
    test=text.decode('ascii').replace('ADDRESS_CONSTANTS','\n    '.join(constants)).replace('TRADER','address(uint160(0x00'+sender[2:]+'))')
    a.output.mkdir(exist_ok=False)
    obs=labels(runner(a,'cutover',seed,test))
    need(0<int(obs['new mark'])<int(obs['old mark']) and
         int(obs['changed liquidity'])>=int(obs['reviewed liquidity'])*99//100 and
         obs['changed liquidity']!=obs['reviewed liquidity'],'Review delta')
    need(all(0<int(obs[k])<24000000 for k in ('late rollback frame','earlier proposal frame','recovery frame')),'Frame')
    result=dict(source=SOURCE,rc1_peers=STATE,plan=PLAN,roles=ROLES,graph=GRAPH,
                seed=sha(seed),receipt=sha((a.output/'cutover/private-run.txt').read_bytes()),
                observed=obs,template=sha(text),script=sha(Path(__file__).read_bytes()),harness=sha(test.encode('ascii')),
                source_deposits_restored_on_late_rejection=True,outer_nonce_consumed=True,
                stale_wallet_nonce_refused=True,prior_floor_could_execute=True,new_review_recovered=True,
                minted=1000,active=999,frame_allowance=24000000,
                scope='One in-memory governance model. Measured frame deltas only. No signing, wallet fee, provider or market qualification.',
                deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    with (a.output/'result.json').open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print(obs)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for name in ('fixture','roles','source','state','plan','solc','forge','output'):
        cli.add_argument('--'+name,type=Path,required=True)
    main(cli.parse_args())
