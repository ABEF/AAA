"""Only isolated, synthetic direct-bootstrap RC1 fixtures and original local art."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import rc_content as tool
import rc_preseal as gate

PLANS = ('c01bffdb12d5f87cc5552a85f391137d1c3e82271d05cde0294edd215a28642d',
         '27a8970a00d2721b92e7d4ef346009802bc88801f7205fa297c1bb5d92620f6f')


def run(home,delivery,output):
    output.mkdir(exist_ok=False)
    capsule = (home/'assembled').resolve(strict=True)
    metadata = tool.EVIDENCE/'v12-delivery-20261216/CAR.json'
    proof = json.loads(tool.checked(metadata,tool.CAR))
    D,observer = gate.load(capsule)
    from zzz_ops import preseal_plan as P
    uri = 'ipfs://'+proof['cid']+'/'
    results, refusals = [], []
    def refuse(label,fn,reason):
        try:
            fn()
        except tool.Stop as exc:
            gate.check(str(exc)==reason,'unexpected stop '+str(exc))
            refusals.append(label)
            return
        raise ValueError('Missed refusal '+label)

    for i,folder in enumerate(('config23b','config23c')):
        path = home/folder
        plan = D.decode(tool.checked(path/'plan.json',PLANS[i]), D.MAX_OUTPUT)
        source, graph, sale = [D.decode((path/name).read_bytes()) for name in ('input.json','graph.json','sale.json')]
        gate.check(source['settings']['seadrop_terms']['artifact_sha256']==D.sha((path/'sale.json').read_bytes()) and
                   (source['constructor_input']['inputs']['base_uri']=='')==bool(i),'fixture')
        def check():
            return tool.bind(D,proof,source,plan,graph,metadata)
        refuse(folder+' synthetic URI',check,'setup directory differs from the RC1 website CID')
        source['constructor_input']['inputs']['base_uri'] = '' if i else uri
        source['constructor_input']['qualification_evidence']['metadata'] = tool.CAR
        graph['policy_plan']['content_uri'] = uri
        source['settings']['artwork']['content_uri'] = uri
        plan = P.prepare(source,build_profile=gate.BUILD,source_capsule=capsule)
        addresses,_,_ = observer['graph_inputs'](graph,sale,capsule)
        calls = gate.reconcile(D,source,plan,graph,addresses,sale,'0')
        results.append(dict(mode=check(), setup_calls=calls, input_sha256=D.sha(D.render(source)),
                            bindings_sha256=D.sha(D.render(graph)), review_sha256=D.sha(D.render(plan))))
        if i:
            for name,obj in [('input',source),('plan',plan),('graph',graph)]:
                with (output/(name+'.json')).open('xb') as f:
                    f.write(D.render(obj))
    for label,value in [('missing slash',uri[:-1]),('extra subdirectory',uri+'content/'),('other CID',uri[:-2]+'q/')]:
        old = graph['policy_plan']['content_uri']
        graph['policy_plan']['content_uri']=value
        refuse(label,check,'setup directory differs from the RC1 website CID')
        graph['policy_plan']['content_uri']=old
    source['settings']['artwork']['order_hash']='0x'+'0'*64
    refuse('changed order hash',check,'artwork order')
    source['settings']['artwork']['order_hash']=proof['artwork_order_hash']
    refuse('wrong metadata receipt',lambda:tool.bind(D,proof,source,plan,graph,path/'graph.json'),'file size or digest')
    art, = (step for step in plan['steps'] if step['id']=='configure:artwork')
    art['calls'][0]['calldata']='0x00'
    refuse('wrong setter bytes',check,'one-time artwork write')
    art['calls'].clear()
    refuse('missing setter',check,'artwork write count')
    refuse('truncated CAR',lambda:tool.verify_car(path/'sale.json',proof),'CAR size')
    filename = 'blue-arcs-rare-dormant.svg'
    different = (delivery/'content'/filename).read_bytes()
    refuse('wrong body digest',lambda:tool.checked(delivery/'content'/filename,D.sha(different+b' ')),'file size or digest')
    cli = [sys.executable,'-I','-B',str(HERE/'rc_content.py'),'--source-capsule',str(capsule),
           '--delivery',str(delivery),'--input',str(output/'input.json'),'--review',str(output/'plan.json'),
           '--bindings',str(output/'graph.json'),'--starting-nonce','0','--manifest',str(path/'sale.json'),
           '--metadata-review',str(metadata)]
    completed = subprocess.run(cli,capture_output=True,timeout=240)
    gate.check(completed.returncode==0,'content comparison')
    full = json.loads(completed.stdout)
    gate.check(all(full[key]==results[1][key] for key in ('mode','input_sha256','review_sha256','bindings_sha256')) and
               full['car_sha256']==proof['car_sha256'] and full['production_approved'] is False,
               'command result')
    result = dict(schema=1, script=D.sha((HERE/'rc_content.py').read_bytes()), checker=D.sha(Path(__file__).read_bytes()),
                  helper=tool.GATE, manifest=tool.RC1, original_order_file=tool.ORDER, original_car_proof=tool.CAR,
                  private_fixture_pins=PLANS, cases=results, refused=refusals, whole=full, deployment=False,
                  production_approved=False,submitted_transactions=0,sealing=False,
                  scope='Two fresh synthetic setup reviews. One shared local delivery and full one-time setter CLI. '
                  'Original CAR audit reused by file SHA-256. Paths reconstructed from pinned code and tables. '
                  'No new renderer calls, publication, gateway, actual metadata approval or checkout.')
    with (output/'result.json').open('xb') as f:
        f.write(D.render(result))
    print('Content review',len(results),'cases',len(refusals),'refusals',D.sha((output/'result.json').read_bytes()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('home','delivery','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    opt = parser.parse_args()
    run(opt.home,opt.delivery,opt.output)
