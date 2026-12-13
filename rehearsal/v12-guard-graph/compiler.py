"""Recover all compiler immutable references from the exact guarded V12 streams."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'v12-guard-gas'))
from bindings import BUILD, need, sha, streams, names, CHECK
from fixture import load, record

PLAN = '0c89787c4b1b988394b71fbe0a7acaf8c5047f777d4fcae2c5d301d68164b8b1'


def extract(comparison, plan, solc):
    inventory = load(plan, PLAN)['constructor_plan']['instances']
    need(len(inventory)==len({r['role'] for r in inventory})==39, 'Graph inventory')
    source, normal = streams(comparison)
    source['settings']['outputSelection'] = {'*': {'': ['ast'], '*': [
        'evm.deployedBytecode.object', 'evm.deployedBytecode.immutableReferences']}}
    raw = json.dumps(source, separators=(',', ':')).encode('ascii')
    solc = solc.resolve(strict=True)
    BUILD['read_pinned'](solc, BUILD['SOLC_WINDOWS_SHA'], 128 << 20)
    proc = subprocess.run([str(solc), '--standard-json'], input=raw, cwd=comparison,
                          env=BUILD['execution_environment'](solc), capture_output=True,
                          timeout=540, check=True)
    BUILD['read_pinned'](solc, BUILD['SOLC_WINDOWS_SHA'], 128 << 20)
    result = json.loads(proc.stdout)
    need(not any(e['severity']=='error' for e in result.get('errors',[])), 'Compiler refusal')
    labels = names(result['sources'])
    graph = {}
    for instance in inventory:
        role, path, contract = (instance[k] for k in ('role','source','contract'))
        deployed = result['contracts'][path][contract]['evm']['deployedBytecode']
        body = bytes.fromhex(deployed['object'])
        original = normal['contracts'][path][contract]['evm']['deployedBytecode']['object']
        need(body and len(body)<=24576 and deployed['object']==original, 'Normal template identity')
        offsets = {}
        used = set()
        for key, spans in deployed['immutableReferences'].items():
            name = labels[key]
            need(name not in offsets and spans, 'Duplicate immutable')
            offsets[name] = []
            for item in spans:
                p = item['start']
                words = set(range(p,p+32))
                need(item['length']==32 and not words.intersection(used) and
                     body[p:p+32]==bytes(32), 'Malformed immutable')
                offsets[name].append(p)
                used.update(words)
        graph[role] = dict(source=path, contract=contract, template_sha256=sha(body), offsets=offsets)
    return dict(inventory_sha256=PLAN, guarded_output_sha256=CHECK['OUTPUT'],
                compiler_sha256=BUILD['SOLC_WINDOWS_SHA'], query_sha256=sha(raw), instances=graph)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('comparison','plan','solc','output'):
        cli.add_argument('--'+name, required=True, type=Path)
    opt = cli.parse_args()
    record(opt.output, extract(opt.comparison, opt.plan, opt.solc))
