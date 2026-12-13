"""Recover compiler-defined immutable offsets only. Never deploy or encode a constructor."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[2]
CHECK = runpy.run_path(str(ROOT / 'rehearsal/v12-fee-accounting/check_candidate.py'))
BUILD = CHECK['build']
ROLES = dict(access='access', positionExecutor='lp_position_executor', posm='position_manager',
             stateView='state_view', poolManager='pool_manager', permit2='permit2',
             balancingRouter='balancing_router', liquidityManager='liquidity')
TARGETS = dict(liquidity='ZZZLiquidityManager', lp_position_executor='ZZZLPPositionExecutor')


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def streams(folder):
    raw = gzip.decompress((folder/'input.json.gz').read_bytes())
    result = gzip.decompress((folder/'output.json.gz').read_bytes())
    need(sha(raw) == CHECK['INPUT'] and sha(result) == CHECK['OUTPUT'], 'Candidate compiler streams')
    return json.loads(raw), json.loads(result)


def names(sources):
    ids = {}
    def visit(node):
        if isinstance(node, dict):
            if node.get('nodeType') == 'VariableDeclaration' and node.get('mutability') == 'immutable':
                ids[str(node['id'])] = node['name']
            for v in node.values():
                visit(v)
        elif isinstance(node, list):
            for v in node:
                visit(v)
    visit(sources)
    return ids


def extract(folder, solc):
    source, normal = streams(folder)
    selection = {'*': {'': ['ast']}}
    for name in TARGETS.values():
        selection['src/'+name+'.sol'] = {name: ['evm.deployedBytecode.object',
                                               'evm.deployedBytecode.immutableReferences']}
    source['settings']['outputSelection'] = selection
    solc = solc.resolve(strict=True)
    BUILD['read_pinned'](solc, BUILD['SOLC_WINDOWS_SHA'], 128 << 20)
    raw = json.dumps(source, separators=(',', ':')).encode('ascii')
    result = subprocess.run([str(solc), '--standard-json'], input=raw, cwd=folder,
                            env=BUILD['execution_environment'](solc), capture_output=True,
                            timeout=420, check=True)
    BUILD['read_pinned'](solc, BUILD['SOLC_WINDOWS_SHA'], 128 << 20)
    out = json.loads(result.stdout)
    need(not any(e['severity'] == 'error' for e in out.get('errors', [])), 'Compiler errors')
    ids = names(out['sources'])
    bindings = {}
    for role, name in TARGETS.items():
        path = 'src/'+name+'.sol'
        runtime = out['contracts'][path][name]['evm']['deployedBytecode']
        code = bytes.fromhex(runtime['object'])
        need(runtime['object'] == normal['contracts'][path][name]['evm']['deployedBytecode']['object'],
             'Runtime changed extracting immutable references')
        table = {}
        used = set()
        for key, offsets in runtime['immutableReferences'].items():
            target = ROLES[ids[key]]
            need(target not in table and offsets, 'Ambiguous immutable mapping')
            table[target] = []
            for loc in offsets:
                start = loc['start']
                span = set(range(start, start + 32))
                need(loc['length'] == 32 and code[start:start+32] == bytes(32)
                     and not span.intersection(used), 'Unexpected immutable shape')
                table[target].append(start)
                used.update(span)
        need(set(table) == set(ROLES.values()) - {role}, 'Missing dependency')
        bindings[role] = dict(template_sha256=sha(code), offsets=table)
    return dict(schema=1, compiler_sha256=BUILD['SOLC_WINDOWS_SHA'], guarded_output_sha256=CHECK['OUTPUT'],
                offset_query_sha256=sha(raw), bindings=bindings)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ('comparison', 'solc', 'output'):
        parser.add_argument('--'+opt, required=True, type=Path)
    args = parser.parse_args()
    data = extract(args.comparison, args.solc)
    with args.output.open('x', encoding='ascii', newline='\n') as f:
        f.write(json.dumps(data, sort_keys=True, indent=2)+'\n')
    print('Exact normal runtimes matched, seven immutable addresses per contract.')
