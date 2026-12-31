"""Attribute every transformed expression to the original immutable and reproduce both code objects."""
import argparse
import collections
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault_runtime import P, C, SCOPE, sha, read, need, pins


def walk(node):
    if isinstance(node,dict):
        yield node
        for child in node.values():
            yield from walk(child)
    elif isinstance(node,list):
        for child in node:
            yield from walk(child)


def single(items):
    item, = items
    return item


def locate(result, text, trial):
    source = result['sources'][SCOPE]
    vault = single(n for n in source['ast']['nodes'] if n.get('name')=='ZZZVault')
    var = single(n for n in vault['nodes'] if n.get('name')=='migrationBudget')
    need(var['stateVariable'] and var['mutability']=='immutable','Changed budget binding')
    def reader(node):
        return (node.get('nodeType')=='Identifier' and node.get('referencedDeclaration')==var['id']
                and node['typeDescriptions']==var['typeDescriptions'])
    def span(node):
        start,size,unit = map(int,node['src'].split(':'))
        need(unit==source['id'] and 0<=start<start+size<=len(text),'Invalid span')
        return start,start+size

    if trial:
        helper = single(n for n in vault['nodes'] if n.get('name')=='_budgetRef')
        only = single(helper['body']['statements'])
        need(helper['visibility']=='private' and helper['stateMutability']=='view' and
             not helper['modifiers'] and not helper['parameters']['parameters'] and
             only['nodeType']=='Return' and reader(only['expression']),'Unexpected helper body')
        def target(node):
            return (node.get('nodeType')=='FunctionCall' and not node['arguments']
                    and node['expression'].get('referencedDeclaration')==helper['id']
                    and node['typeDescriptions']==var['typeDescriptions'])
        first,last = span(helper)
        need(text[last:last+6]==b'\n\n    ','Helper boundary')
        last += 6
    else:
        target = reader
        first = last = 0

    records = []
    for fn in vault['nodes']:
        if fn.get('nodeType')!='FunctionDefinition' or fn['kind']=='constructor':
            continue
        for expr in walk(fn):
            if target(expr):
                start,end = span(expr)
                expected = b'_budgetRef()' if trial else b'migrationBudget'
                need(text[start:end]==expected,'Wrong source expression')
                records.append((start,end,fn['name'] or fn['kind']))
    need(len(records)==26,'Changed call count')
    recovered = bytearray(text)
    for start,end,_ in sorted(records,reverse=True):
        recovered[start:end] = b'migrationBudget'
    del recovered[first:last]
    return bytes(recovered),collections.Counter(name for _,_,name in records)


def check(assembly, capture, probe, solc):
    pin = pins()
    build,spec,_ = C['inputs'](assembly)
    normal = json.loads(read(capture/'normal.json',pin['base_output'],32*C['MIB']))
    measured = json.loads(read(probe,pin['experiment_output'],8*C['MIB']))
    src = spec['sources'][SCOPE]
    initial = src['content'].encode()
    src['content'] = P['variant'](src['content'])
    need(sha(src['content'].encode())==pin['experiment_source'],'Candidate source')
    spec['settings']['outputSelection'] = {SCOPE:{'':['ast'],'ZZZVault':[
        'abi','storageLayout','evm.bytecode.object','evm.deployedBytecode.object',
        'evm.deployedBytecode.immutableReferences']}}
    raw = C['compile_one'](solc,build['compiler_sha256'],spec,8*C['MIB'])
    result = json.loads(raw)
    need(result['contracts'][SCOPE]['ZZZVault']==measured['contracts'][SCOPE]['ZZZVault'],
         'Diagnostic compiler output differs')
    original,sites = locate(normal,initial,False)
    recovered,changed = locate(result,src['content'].encode(),True)
    need(original==recovered==initial and sites==changed,'Source delta outside verified reads')
    return dict(recovered_sha256=sha(recovered),reads=sites,diagnostic_output_sha256=sha(raw),
                diagnostic_input_sha256=sha(C['encode'](spec)),measured_artifact_equal=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser(allow_abbrev=False)
    for key in ('assembly','capture','probe','solc','output'):
        cli.add_argument('--'+key,type=Path,required=True)
    opt = cli.parse_args()
    result = check(*(p.resolve(strict=True) for p in (opt.assembly,opt.capture,opt.probe,opt.solc)))
    C['write'](opt.output,C['encode'](result))
    print(sum(result['reads'].values()),'verified reads across',len(result['reads']),'functions')
