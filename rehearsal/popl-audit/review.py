"""Read-only cross-check of the reviewed PoPL standard JSON and published call set.

No rebuild, chain, external services, operational files or credentials. Direct
source references are a screen only. Compiler-generated code, indirect calls,
live immutable values and variable init arguments require separate evidence.
"""
from collections import Counter, defaultdict
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from zzz_ops.abi import keccak256


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def nodes(value):
    stack = [value]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            if 'nodeType' in item:
                yield item
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def cycles(edges, names):
    # Report every declaration reachable from itself. Never join by spelling.
    found = []
    for initial, targets in edges.items():
        seen = set()
        todo = list(targets)
        while todo:
            target = todo.pop()
            if target == initial:
                found.append(names[target])
                break
            if target not in seen:
                seen.add(target)
                todo.extend(edges.get(target, ()))
    return sorted(found)


def scan(sources):
    names, structs, calls = {}, {}, {}
    observations = defaultdict(list)
    counts = Counter()
    for path, unit in sources.items():
        for node in nodes(unit['ast']):
            kind = node['nodeType']
            if kind in ('FunctionDefinition', 'ModifierDefinition', 'StructDefinition'):
                counts[kind] += 1
                ident = node['id']
                label = path + ':' + node['name'] + '@' + node['src'].split(':')[0]
                names[ident] = label
                if kind == 'StructDefinition':
                    structs[ident] = {n.get('referencedDeclaration') for n in nodes(node['members'])
                                      if n['nodeType'] == 'UserDefinedTypeName'}
                else:
                    children = list(nodes(node))
                    calls[ident] = {n['referencedDeclaration'] for n in children
                                    if 'referencedDeclaration' in n}
                    for n in children:
                        if n['nodeType'] == 'FunctionCall':
                            callee = n['expression']
                            if callee.get('name') == 'require':
                                counts['require'] += 1
                                if any(arg.get('names') for arg in n['arguments']):
                                    observations['named_require'].append(label)
                            if callee.get('typeDescriptions', {}).get('typeString','').startswith('function (') and (
                                    callee['nodeType'] == 'Identifier' and 'referencedDeclaration' not in callee):
                                counts['unresolved_calls'] += 1
                        if n['nodeType'] == 'YulFunctionCall':
                            op = n['functionName']['name']
                            if op in ('tstore','delegatecall','selfdestruct','callcode'):
                                observations[op].append(label)
    return dict(counts=counts, struct_cycles=cycles(structs, names),
                direct_reference_cycles=cycles(calls, names),
                sites={k:sorted(set(v)) for k,v in observations.items()})


def canonical(arg):
    kind = arg['type']
    if kind.startswith('tuple'):
        return '(' + ','.join(map(canonical, arg['components'])) + ')' + kind[5:]
    return kind


def shape(args):
    def describe(arg):
        kind = arg['type']
        if kind.startswith('tuple'):
            kind = shape(arg['components']) + kind[5:]
        return kind + (' '+arg['name'] if arg.get('name') else '')
    return '(' + ', '.join(map(describe, args)) + ')'


def audit(capsule, *, vault_candidate=False):
    path = ROOT/('release/vault-rc1/popl.json' if vault_candidate else 'release/popl.json')
    release = json.loads(path.read_bytes())
    pin = digest(path)
    graph_path = 'rehearsal/v12-guard-graph/graph.json'
    if vault_candidate:
        # Reconstruct the changed service bytes independently of the supplied
        # capsule. Never import code from the directory being reviewed.
        tools = runpy.run_path(str(ROOT/'scripts/popl-vault-candidate.py'))
        require(pin == tools['PIN'], 'Unreviewed candidate')
        base = tools['base']
        prior = json.loads(base['checked'](ROOT,base['MANIFEST'],base['PIN']))
        service = {key:base['checked'](ROOT,key,value) for key,value in prior['service_sha256'].items()}
        graph_path = tools['FOLDER']+'graph.json'
        mapping = base['checked'](ROOT,graph_path,release['service_sha256'][graph_path])
        service = tools['adapt'](service,prior['compiler'],release['compiler'],mapping)
        require(base['hashes'](service)==release['service_sha256'], 'Candidate tool mismatch')
    receipt = json.loads((capsule/'POPL.json').read_bytes())
    require(release['production_approved'] is False and receipt['production_approved'] is False and
            receipt['offline_only'] is True and receipt['manifest_sha256'] == pin and
            digest(capsule/'release/popl.json') == pin and
            receipt['output_sha256'] == release['compiler']['output_sha256'] and
            receipt['build'] == release['compiler']['profile'], 'Release approval or identity changed')
    for key, prefix in [('service_sha256',''), ('website_sha256','web/v12')]:
        for filename, expected in release[key].items():
            require(digest(capsule/prefix/filename) == expected, filename)
            if not prefix and not vault_candidate:
                require(digest(ROOT/filename) == expected, filename)
    profile = release['compiler']
    data = {}
    for kind in ('input','output'):
        file = capsule/'guarded-v12'/('compiler-'+kind+'.json')
        require(digest(file) == profile[kind+'_sha256'], kind)
        data[kind] = json.loads(file.read_bytes())
    src, out = data['input'], data['output']
    require(src['settings'] == release['settings'], 'Compiler settings')
    expected_sources = profile['compiler_content_sha256']
    require(set(src['sources']) == set(out['sources']) == set(expected_sources), 'Source inventory')
    for name, sha in expected_sources.items():
        require(sha256(src['sources'][name]['content'].encode()).hexdigest() == sha ==
                digest(capsule/name) == digest(ROOT/release['sources'].get(name,name)), name)
    require(all(row['severity'] == 'warning' for row in out.get('errors',[])), 'Compiler diagnostic')
    graph = json.loads((ROOT/graph_path).read_bytes())['instances']
    require(len(graph) == 39, 'Graph instances')
    for row in graph.values():
        rt = out['contracts'][row['source']][row['contract']]['evm']['deployedBytecode']['object']
        require(sha256(bytes.fromhex(rt)).hexdigest() == row['template_sha256'], row['contract'])

    manual = ROOT/'docs/V12_CALLS.md'
    doc, roles = {}, Counter()
    for line in manual.read_text('utf8').splitlines():
        if line.startswith('### '):
            contract = line[4:]
            require(contract not in doc, contract)
            doc[contract] = {}
        if line.startswith('| `'):
            match = re.match(r'\| `([A-Z])` `([^`]+)`<br>`(\w+)` (\w+) \|', line)
            require(match, 'Unparsed call row')
            role, sig, selector, mutability = match.groups()
            roles[role] += 1
            require(sig not in doc[contract], sig)
            doc[contract][sig] = (selector,mutability,line.split(' | ')[1])
    require(set(doc) == {x['contract'] for x in graph.values()} | {'ZZZPythPriceFeed','ZZZV4SpotPriceFeed'},
            'Contract headings')
    sizes, abi_counts = {}, Counter()
    matched = set()
    for file, contracts in out['contracts'].items():
        for name, entry in contracts.items():
            if name not in doc:
                continue
            require(name not in matched, name)
            matched.add(name)
            sizes[name] = len(bytes.fromhex(entry['evm']['deployedBytecode']['object']))
            require(sizes[name] <= 24576, name)
            methods, selectors = {}, set()
            for item in entry['abi']:
                kind = item['type']
                if kind not in ('constructor','receive','fallback','function'):
                    continue
                sig = item.get('name', kind) + '(' + ','.join(map(canonical, item.get('inputs', []))) + ')'
                selector = '0x'+keccak256(sig.encode()).hex()[:8] if kind == 'function' else kind
                require(selector not in selectors, name+' collision '+sig)
                selectors.add(selector)
                inputs = shape(item.get('inputs',[]))
                outputs = shape(item.get('outputs',[]))
                methods[sig] = (selector,item['stateMutability'],f'`{inputs}` → `{outputs}`')
                abi_counts[kind] += 1
            for sig in set(methods) | set(doc[name]):
                require(methods.get(sig) == doc[name].get(sig), name+' ABI mismatch '+sig)
    require(matched == set(doc), 'Missing ABI')
    return dict(manifest_sha256=pin, compiler_input=profile['input_sha256'], compiler_output=profile['output_sha256'],
                sources=len(expected_sources), service_files=len(release['service_sha256']),
                web_files=len(release['website_sha256']), graph_instances=len(graph), abi_contracts=len(doc),
                abi_rows=abi_counts, argument_and_output_shapes_verified=True,
                documented_roles=roles, calls_sha256=digest(manual),
                warnings=Counter(row['errorCode'] for row in out.get('errors',[])),
                runtime_template_bytes=sizes, ast=scan(out['sources']), production_approved=False,
                scope='Exact candidate inputs and templates. Direct references only. No live state, executed permissions, constructor arguments or compiler safety claim.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(allow_abbrev=False)
    cli.add_argument('capsule',type=Path)
    cli.add_argument('--vault-candidate',action='store_true')
    args = cli.parse_args()
    print(json.dumps(audit(args.capsule.resolve(strict=True),vault_candidate=args.vault_candidate),
                     indent=2, sort_keys=True))
