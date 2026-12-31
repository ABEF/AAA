"""Read the trusted local compile_release capture. Report bounded compiler-advisory evidence."""
from collections import Counter
import argparse
import json
from pathlib import Path
import runpy

C = runpy.run_path(str(Path(__file__).with_name('compile_release.py')))
read, require, sha = C['read'], C['require'], C['sha']
MIB = C['MIB']
# Original 17 diagnostic request and response hashes, separate from the normal output.
CAPTURE = '63e1cd49baab6a8faa0f23011141466096eff4764c18f33fc90405fcfa16aa86'


def walk(value):
    if isinstance(value, dict):
        if 'nodeType' in value:
            yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def cycles(edges):
    """Report each recursive vertex. Each object has its own function namespace."""
    for start, targets in edges.items():
        pending = list(targets)
        seen = set()
        while pending:
            target = pending.pop()
            if target == start:
                yield start
                break
            if target in edges and target not in seen:
                pending.extend(edges[target])
                seen.add(target)


def source_screen(doc):
    stats = Counter()
    structs = {}
    for unit in doc['sources'].values():
        require(unit['ast']['nodeType'] == 'SourceUnit', 'Missing Solidity AST')
        stats['source_units'] += 1
        for node in walk(unit['ast']):
            kind = node['nodeType']
            if kind == 'StructDefinition':
                structs[node['id']] = {child['referencedDeclaration'] for child in walk(node['members'])
                                       if child['nodeType']=='UserDefinedTypeName'}
            elif kind == 'MemberAccess' and node['memberName'] == 'runtimeCode':
                stats['runtime_code'] += 1
            elif kind == 'FunctionCall' and node['expression'].get('name') == 'require':
                stats['requires'] += 1
                if any(c.get('names') for c in walk(node['arguments'][1:])):
                    stats['named_errors'] += 1
            elif kind == 'InlineAssembly':
                stats['inline_assembly'] += 1
                refs = {r['src'] for r in node['externalReferences'] if r.get('isSlot')}
                for inner in walk(node['AST']):
                    if inner['nodeType']=='YulAssignment':
                        stats['slot_rebindings'] += sum(v['src'] in refs for v in inner['variableNames'])
                    if inner['nodeType']=='YulFunctionCall' and inner['functionName']['name']=='sstore':
                        stats['explicit_sstore'] += 1
    stats['structs'] = len(structs)
    stats['recursive_structs'] = len(list(cycles(structs)))
    for k in ('runtime_code','named_errors','slot_rebindings'):
        stats.setdefault(k,0)
    return stats


def storage_extent(doc):
    highest = -1
    for entries in doc['contracts'].values():
        for artifact in entries.values():
            layout = artifact['storageLayout']
            for row in layout['storage']:
                length = int(layout['types'][row['type']]['numberOfBytes'])
                start = int(row['slot'])
                require(length > 0 and start >= 0 and 0 <= row['offset'] < 32, 'Storage layout')
                last = start + (row['offset'] + length - 1)//32
                require(last < 2**256, 'Declared storage wraps')
                highest = max(highest,last)
    return highest


def graph(block):
    """Group all definitions of a name conservatively, including nested declarations."""
    edges, guards = {}, []
    def visit(value, caller=None):
        if isinstance(value,list):
            for item in value:
                visit(item,caller)
        elif isinstance(value,dict):
            if value.get('nodeType') == 'YulFunctionDefinition':
                caller = value['name']
                edges.setdefault(caller,set())
            elif value.get('nodeType') == 'YulFunctionCall':
                name = value['functionName']['name']
                if name == 'memoryguard':
                    arg, = value['arguments']
                    require(arg['nodeType']=='YulLiteral' and arg['kind']=='number','Unexpected memory guard')
                    guards.append(int(arg['value'],0))
                if caller is not None:
                    edges[caller].add(name)
            for item in value.values():
                visit(item,caller)
    visit(block)
    calls = sum(len(targets & edges.keys()) for targets in edges.values())
    require(len(set(guards)) <= 1, 'Multiple memory guard values')
    return len(edges), calls, sorted(cycles(edges)), guards[0] if guards else None


def objects(root):
    require(root['nodeType']=='YulObject' and root['code']['block']['nodeType']=='YulBlock', 'Unexpected Yul object')
    yield root
    for sub in root['subObjects']:
        if sub['nodeType'] != 'YulData':
            yield from objects(sub)


def ir_counts(root):
    stats, guard_map = Counter(), {}
    for obj in objects(root):
        count, calls, loops, guard = graph(obj['code']['block'])
        require(not loops, 'Review recursive generated calls in '+obj['name']+': '+str(loops[:5]))
        stats.update(objects=1, function_names=count, internal_edges=calls,
                     with_memory_guard=int(guard is not None))
        require(obj['name'] not in guard_map, 'Duplicate object name')
        guard_map[obj['name']] = guard
    return stats,guard_map


def compare(artifact, reference, helper):
    require(artifact['abi']==reference['abi'], 'Diagnostic ABI changed')
    if helper:
        require('0x'+artifact['evm']['bytecode']['object']==reference['creation_bytecode'],
                'Reader creation code changed')
    else:
        for key in ('bytecode','deployedBytecode'):
            require(artifact['evm'][key]['object']==reference['evm'][key]['object'],
                    'Diagnostic bytecode changed')


def inspect(doc, reference, rows, helper=False):
    require(not any(row['severity']=='error' for row in doc.get('errors',[])), 'Compiler diagnostic')
    selected = {(path,name) for path,entries in doc['contracts'].items() for name in entries}
    require(selected == set(rows), 'Unexpected diagnostic inventory')
    initial, final = Counter(), Counter()
    widened, summary = [], {}
    for path, name in rows:
        contract = doc['contracts'][path][name]
        compare(contract, reference if helper else reference['contracts'][path][name],helper)
        first, guards = ir_counts(contract['irAst'])
        last, optimized = ir_counts(contract['irOptimizedAst'])
        initial.update(first)
        final.update(last)
        require(guards.keys()==optimized.keys(),'Object set changed')
        summary[path+':'+name] = [guards,optimized]
        for label in sorted(guards):
            old, new = guards[label], optimized[label]
            if new is not None and old is not None and new > old:
                widened.append([name,label,new-old])
    return initial,final,widened,sha(C['encode'](summary))


def check(tree, folder):
    build, spec, helpers = C['inputs'](tree)
    normal = json.loads(read(folder/'normal.json',build['output_sha256'],32*MIB))
    require(normal['sources'].keys()==spec['sources'].keys(),'Source omission')
    stats = source_screen(normal)
    final_slot = storage_extent(normal)
    for name in build['gates']:
        item = normal['contracts'][name['path']][name['name']]
        runtime = len(item['evm']['deployedBytecode']['object'])//2
        creation = len(item['evm']['bytecode']['object'])//2
        require(runtime==name['runtime']<=24576 and creation<=name['minimum_init']<=49152,
                'Reviewed size changed')
    inventory = json.loads(read(folder/'complete.json',CAPTURE))
    results = {}
    def part(label, query, rows, helper=None):
        require(query['settings']['optimizer'] == {'enabled':True,'runs':1,'details':{'yul':False}}
                and query['settings']['viaIR'] is True and query['settings']['evmVersion']=='cancun',
                'Different compiler settings')
        row = inventory[label]
        require(row['input']==sha(C['encode'](query)), 'Diagnostic input drift')
        raw = read(folder/(label+'.json'),row['output'],160*MIB)
        require(len(raw)==row['length'],'Diagnostic length mismatch')
        doc = json.loads(raw)
        if helper is not None:
            require(doc['sources'].keys()==query['sources'].keys(),'Missing helper AST')
            stats.update(source_screen(doc))
        before, after, larger, digest = inspect(doc, normal if helper is None else helper, rows,helper is not None)
        results[label] = dict(input_sha256=row['input'],output_sha256=row['output'],objects_sha256=digest,
                              targets=len(rows),before=before,after=after,guard_increases=larger)
    for i, group in enumerate(C['chunks'](normal)):
        part('group'+str(i), C['diagnostics'](spec,group), group)
    for path, (helper,request) in sorted(helpers.items()):
        label = Path(path).stem
        rows = [(path,label)]
        query = C['diagnostics'](request,rows)
        query['settings']['outputSelection'][path]['']=['ast']
        part(label,query,rows,helper)
    require(results.keys()==inventory.keys(),'Unexpected capture inventory')
    require(sum(v['targets'] for v in results.values())==76 and stats['source_units']==107,
            'Incomplete targets')
    require(not any(stats[key] for key in ('runtime_code','recursive_structs','named_errors','slot_rebindings')),
            'New source trigger requires review')
    return dict(manifest=C['MANIFEST'], build=C['BUILD'], compiler=build['compiler_sha256'],
                capture_manifest_sha256=CAPTURE,
                compiler_input=build['input_sha256'],compiler_output=build['output_sha256'],
                script_sha256={f:sha(read(Path(__file__).resolve().with_name(f)))
                               for f in ('compile_release.py','screen_release.py')},
                original_size_gates=len(build['gates']),last_declared_slot=final_slot,source_ast=stats,
                diagnostics=results,recursive_yul_names=0,production_approved=False,
                scope='One pinned published assembly. Trusted local compilation and local captures only. '
                      'Creation and runtime bytecode and ABI matched for the protocol. '
                      'Only creation bytecode and ABI are pinned for the six disabled-deployment readers. '
                      'Nested objects are counted within each target, including repeated dependencies.',
                limits='No independent compiler validation, proof of compiler correctness, dynamic slot or '
                       'manual assembly proof, new compiler selection, deployment, fees or external audit.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('assembly','capture'):
        parser.add_argument('--'+param,type=Path,required=True)
    args = parser.parse_args()
    print(json.dumps(check(args.assembly.resolve(strict=True),args.capture.resolve(strict=True)),
                     indent=2,sort_keys=True))
