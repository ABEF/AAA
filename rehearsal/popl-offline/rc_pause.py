"""Exercise an isolated RC1 unsealed pause sequence with three exact projected runtimes."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vault_rc_review as review
from rc_handoff import GRAPH, NEW, bind, labels, need, read, runner, sha

PLAN = '27a8970a00d2721b92e7d4ef346009802bc88801f7205fa297c1bb5d92620f6f'
BINDINGS = '496c8f23f0b07b920409358f6e6bc6d702caacd950238ab2742677b0b82ba026'


def run(a):
    read(a.forge, '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc, '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    capsule = (a.home / 'assembled').resolve()
    D = review.load(capsule)
    from zzz_ops.guarded_v12 import LABELS
    build = json.loads(read(capsule / 'guarded-v12/compiler-output.json', NEW))['contracts']
    specs = json.loads(read(capsule / 'release/vault-rc1/graph.json', GRAPH))['instances']
    graph = json.loads(read(a.home / 'config23c/graph.json', BINDINGS))
    plan = json.loads(read(a.home / 'config23c/plan.json', PLAN))
    base = graph['policy_plan']
    roles = base['contracts'] | graph['contracts']
    controls = dict(boot=base['bootstrap'], gov=base['governance'], guardian=graph['guardian'],
                    keeper=base['lp_rewards']['keeper'])
    targets = dict(ctrl='access', collection='nft', ledger='royalty_rewards')
    constants = controls | {alias:roles[key]['address'] for alias,key in targets.items()}
    need(len(set(constants.values())) == 7 and plan['bootstrap'] == controls['boot'], 'Fixture roles')
    calls = [c for step in plan['steps'] for c in step['calls']] + plan['optional_royalty_balance_policy']['calls']
    need(len(calls)==26 and not any(c['function'] in ('setPaused','setMintPaused') for c in calls),
         'Review scope changed')
    deadline, = [c for c in calls if c['signature']=='setMintEnd(uint64)']
    need(deadline['to']==constants['collection'] and deadline['from']==controls['boot'], 'Deadline target')
    code = [f'address constant {n}=address(uint160(0x00{v[2:]}));' for n,v in constants.items()]
    template = (HERE / 'rc_pause.sol.inc').read_bytes()
    test = template.decode('ascii').replace('CONSTANTS','\n    '.join(code)).replace('DEADLINE',deadline['calldata'][2:])

    def word(v):
        return '0x'+format(int(v,16) if isinstance(v,str) else v, '064x')

    def index(key, slot):
        return '0x'+D.keccak256(bytes.fromhex(word(key)[2:] + word(slot)[2:])).hex()

    # Synthetic clean, unsealed fields required by this path only. No account from a live chain.
    data = {
        'access': {word(0):word(controls['gov']),word(5):word(controls['boot']),
                   index(controls['guardian'],4):word(1),index(controls['keeper'],3):word(1)},
        'nft': {word(6):word(roles['seadrop_mint']['address']),word(7):word(1)},
        'royalty_rewards': {word(0):word(1),word(12):word(16),word(13):word(constants['ctrl']),
                            word(18):word(1),index(0,19):word(1)},
    }
    runtimes, alloc = {}, {}
    for role, name in [('access','ZZZAccessController'),('nft','ZZZNFT'),('royalty_rewards','ZZZRoyaltyRewards')]:
        host = build['src/'+name+'.sol'][name]
        body = bytes.fromhex(host['evm']['deployedBytecode']['object'])
        spec = specs[role]
        need(sha(body)==spec['template_sha256'],'Template')
        values = {k:int(roles[LABELS.get(k,k)]['address'],16) for k in spec['offsets']}
        payload = bind(body,spec['offsets'],values)
        runtime = bytes.fromhex(payload[2:])
        need('0x'+D.keccak256(runtime).hex()==roles[role]['runtime_keccak256'], 'Projected runtime')
        runtimes[role] = sha(runtime)
        balance = '0x11' if role=='royalty_rewards' else '0x0'
        alloc[roles[role]['address']] = dict(balance=balance,code=payload,storage=data[role],nonce='0x1')
    seed = D.canonical(dict(alloc=alloc))
    a.output.mkdir(exist_ok=False)
    a.fixture = a.home/'construction23-01/evm'
    log = runner(a,'evm',seed,test)
    events = labels(log)
    names = dict(global_pause='PauseChanged(bool)',mint='MintPauseChanged(bool)',
                 deadline='MintEndConfigured(uint64,uint256)')
    need(events=={k.removesuffix('_pause'):'0x'+D.keccak256(n.encode('ascii')).hex()
                  for k,n in names.items()},'Event signatures')
    result = dict(schema=1,build=D.GUARDED_BUILD_PROFILE,manifest=review.PIN,bindings=BINDINGS,
                  script=sha(Path(__file__).read_bytes()),template=sha(template),harness=sha(test.encode('ascii')),
                  seed=sha(seed),receipt=sha(log.encode('ascii')),plan=PLAN,runtime_sha256=runtimes,events=events,
                  required_pauses_omitted_from_planner=2,planned_calls=26,
                  global_pause=['bootstrap','governance','guardian'],global_unpause=['bootstrap','governance'],
                  mint_pause_and_unpause=['bootstrap'],separate_roles=True,
                  both_initially_false=True,both_finally_true=True,
                  deadline=399,opening=3999,deadline_revision=1,raw_uncredited_wei_unchanged=17,minted=0,
                  scope='Three in-memory RC1 runtimes, focused synthetic unsealed storage and separate callers. '
                        'No other setup calls executed. No authority history or fee proof.',
                  submitted_transactions=0,deployment=False,sealing=False,production_approved=False)
    with (a.output/'result.json').open('xb') as f:
        f.write(D.render(result))
    print('RC1 isolated pause and mint end passed')


if __name__=='__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for k in ('home','forge','solc','output'):
        parser.add_argument('--'+k,type=Path,required=True)
    run(parser.parse_args())
