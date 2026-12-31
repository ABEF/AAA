"""Only the two private synthetic RC1 plans. Compare ABI encodings and exercise refusal gates."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import rc_preseal as gate

CAST = '610eab893dfb497ad358f7c99b81f4fb0001a5ee8f4f02c0a0ea0a7ec35c90a8'
# Never forward an operator's private values to a command-line utility.
PLANS = ('c01bffdb12d5f87cc5552a85f391137d1c3e82271d05cde0294edd215a28642d',
         '27a8970a00d2721b92e7d4ef346009802bc88801f7205fa297c1bb5d92620f6f')


def kind(field):
    if field['type']!='tuple':
        return field['type']
    return '('+','.join(map(kind, field['components']))+')'


def literal(item, val):
    if item['type']=='tuple':
        return '('+','.join(literal(sub,val[sub['name']]) for sub in item['components'])+')'
    if item['type'].endswith('[]'):
        return '['+','.join(literal(dict(item,type=item['type'][:-2]), v) for v in val)+']'
    return ('true' if val else 'false') if isinstance(val,bool) else val


def compare(D, build, cast, plan, checked):
    calls = [c for s in plan['steps'] for c in s['calls']] + plan['optional_royalty_balance_policy']['calls']
    for call in calls:
        code = build.contract(call['contract'])[1]
        item, = (v for v in code['abi'] if v['type']=='function' and v['name']==call['function'])
        abi = item['inputs']
        gate.check(item['stateMutability']=='nonpayable' and
                   [i['name'] for i in abi]==[a['name'] for a in call['arguments']], 'parameter names')
        params = [literal(i,a['value']) for i,a in zip(abi,call['arguments'],strict=True)]
        sig = call['signature']
        gate.check(item['name']+'('+','.join(map(kind,abi))+')' == sig, 'solc ABI signature')
        key = D.sha(D.canonical([sig,params]))
        if key not in checked:
            raw = subprocess.run([str(cast),'calldata',sig,*params],capture_output=True,timeout=12,check=True)
            checked[key] = raw.stdout.decode('ascii').strip()
        gate.check(checked[key]==call['calldata'], 'Cast calldata')
    return len(calls)


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for k in ('capsule','cast','normal','extra','output'):
        parser.add_argument('--'+k, type=Path,required=True)
    arg = parser.parse_args()
    cap = arg.capsule.resolve(strict=True)
    D,obs = gate.load(cap)
    from zzz_ops import opensea_drop as drop
    gate.check(D.sha(gate.bounded(arg.cast,256<<20))==CAST,'Cast identity')
    build = D.Artifacts(build_profile=gate.BUILD,source_capsule=cap)
    checked, cases, denied = {}, [], []
    for path,expected in zip((arg.normal,arg.extra),PLANS,strict=True):
        raw = gate.bounded(path/'plan.json',D.MAX_OUTPUT)
        gate.check(D.sha(raw)==expected,'synthetic plan')
        plan = D.decode(raw,D.MAX_OUTPUT)
        source = D.decode(gate.bounded(path/'input.json',D.MAX_INPUT))
        graph = drop.decode(gate.bounded(path/'graph.json',drop.MAX_INPUT))
        sale = drop.decode(gate.bounded(path/'sale.json',drop.MAX_OUTPUT),drop.MAX_OUTPUT)
        gate.check(D.sha(D.canonical(source))==plan['input_sha256'] and
                   D.sha((path/'sale.json').read_bytes())==plan['seadrop_manifest']['artifact_sha256'],
                   'fixture input binding')
        count = compare(D,build,arg.cast,plan,checked)
        cases.append(dict(total=count,review_sha256=expected,checks=len(plan['seal_boundary_review']['checks']),
                          sale_digest=plan['seadrop_manifest']['artifact_sha256'],
                          semantic_sale_sha256=D.sha(D.canonical(sale)),
                          graph_sha256=D.sha((path/'graph.json').read_bytes()),
                          input_sha256=D.sha((path/'input.json').read_bytes())))
        print(count,'encodings checked',flush=True)
    gate.check(cases[0]['semantic_sale_sha256']==cases[1]['semantic_sale_sha256'],'sale content')
    addresses = {k:v['address'] for k,v in (graph['contracts']|graph['policy_plan']['contracts']).items()}
    addresses['seadrop'] = D.SEADROP

    def reject(expected, change):
        inp = deepcopy([source,plan,graph,addresses,sale,'0'])
        change(inp)
        try:
            gate.reconcile(D,*inp)
        except gate.Refusal as exc:
            gate.check(str(exc)==expected,'unexpected refusal')
            denied.append(expected)
        else:
            raise ValueError('Accepted '+expected)

    # Mutation of one condition at a time at the cross-review layer, beyond the
    # separate input/byte comparison, which would reject edited material earlier.
    reject('incomplete offline review',lambda x:x[1].update(ready_for_submission=True))
    reject('closed before TEAM',lambda x:x[2]['policy_plan']['observed_block'].update(timestamp=100))
    reject('bootstrap',lambda x:x[2]['policy_plan'].update(bootstrap=x[2]['guardian']))
    reject('constructor roles',lambda x:x[2].update(guardian=x[0]['bootstrap']))
    reject('direct CREATE order',lambda x:x.__setitem__(5,'1'))
    reject('top and helper inventory',lambda x:x[0]['child_addresses'].update(claim_router=None))
    reject('artwork directory',lambda x:x[2]['policy_plan'].update(content_uri='ipfs://other/'))
    reject('LP converter policy',lambda x:x[2]['policy_plan']['lp_rewards'].update(converter_enabled=False))
    reject('fresh Policy2 terms and revisions',lambda x:x[2]['policy_plan']['policy2'].update(royalty_balance_gas='50000'))
    reject('explicit operating stops',lambda x:x[1].update(explicit_operating_stops=['stopped']))
    reject('sale participant and contract overlap',lambda x:x[4]['request']['allowlist'].append(x[3]['royalty_data_part0']))
    reject('price feed address overlap',lambda x:x[0]['settings']['dual_usd']['zzz']['primary'].update(source=x[3]['royalty_data_part1']))
    reject('ordered families',lambda x:x[1]['steps'].reverse())
    reject('configuration dependencies',lambda x:x[1]['steps'][0]['requires'].append('configure:mint_end'))
    reject('sale revisions',lambda x:x[2]['policy_plan'].update(helper_revision=7))
    reject('setup targets',lambda x:x[1]['steps'][0]['calls'][0].update(to=x[3]['nft']))
    out = dict(cases=cases,unique_encodings=len(checked),cast_sha256=CAST,
               comparison_layer_refusals=denied,submitted_transactions=0,deployment=False,
               sealing=False,production_approved=False)
    with arg.output.open('xb') as f:
        f.write(D.render(out))
    print(len(checked),'distinct encodings and',len(denied),'refusals')


if __name__=='__main__':
    main()
