"""Exercise the pinned transient copy loops using distinct sentinel words, offline.

This tiny evaluator accepts only the straight-line arithmetic, bounded loops and
local words() copier in the selected AST. It models pointers, not EVM execution.
"""
import argparse
import json
from pathlib import Path
import runpy

S = runpy.run_path(str(Path(__file__).with_name('screen_release.py')))
C = S['C']
require = C['require']
MASK = (1 << 256) - 1


def exercise(block, mem, area, **env):
    # All selected blocks use one assignment per statement and pure operands.
    routines = {}
    ops = {'add':int.__add__, 'mul':int.__mul__, 'div':int.__floordiv__, 'and':int.__and__,
           'or':int.__or__, 'lt':int.__lt__, 'shr':lambda n,x: x>>n, 'shl':lambda n,x: x<<n,
           'mload':mem.__getitem__, 'tload':area.__getitem__,
           'mstore':mem.__setitem__, 'tstore':area.__setitem__}

    def evaluate(node, scope):
        kind = node['nodeType']
        if kind == 'YulIdentifier':
            return scope[node['name']]
        if kind == 'YulLiteral':
            return int(node['value'],0)
        require(kind == 'YulFunctionCall', 'Unexpected expression')
        name = node['functionName']['name']
        args = [evaluate(a,scope) for a in node['arguments']]
        if name == 'words':
            routine = routines[name]
            local = dict(zip([p['name'] for p in routine['parameters']],args,strict=True))
            execute(routine['body'],local)
            return
        value = ops[name](*args)
        if value is not None:
            return value & MASK

    def execute(body, scope):
        for row in body['statements']:
            kind = row['nodeType']
            if kind == 'YulFunctionDefinition':
                require(row['name']=='words' and not routines, 'Unexpected function')
                routines['words'] = row
            elif kind in ('YulVariableDeclaration','YulAssignment'):
                target, = row.get('variables') or row['variableNames']
                scope[target['name']] = evaluate(row['value'],scope)
            elif kind == 'YulExpressionStatement':
                evaluate(row['expression'],scope)
            elif kind == 'YulForLoop':
                local = scope.copy()
                execute(row['pre'],local)
                for _ in range(50):
                    if not evaluate(row['condition'],local):
                        break
                    execute(row['body'],local)
                    execute(row['post'],local)
                else:
                    raise ValueError('Unexpected loop length')
            else:
                raise ValueError('Unexpected statement')

    execute(block,env)


def blocks(units, name):
    ast = units['src/'+name+'.sol']['ast']
    return {f['name']:n['AST'] for f in S['walk'](ast) if f['nodeType']=='FunctionDefinition'
            for n in S['walk'](f) if n['nodeType']=='InlineAssembly'}


def run(units):
    oracle = blocks(units,'ZZZOracle')
    pricing = blocks(units,'ZZZContributionPricing')
    length = 49*32
    # Deliberately separate each nested memory array, both markets and the venue.
    ptr = {1024+32*i:v for i,v in [(7,2048),(8,3072),(9,4096),(11,5120),(16,10240)]}
    ptr.update({5120:6144,5152:8192,6240:7168,8288:9216,10336:11264})
    def span(p,n):
        return [p+32*i for i in range(n)]
    dest = (span(1024,7)+span(2048,4)+span(3072,2)+span(4096,4)+[1344]+
            span(6144,3)+span(7168,5)+[6272]+span(8192,3)+span(9216,5)+[8320]+
            span(1408,4)+span(10240,3)+span(11264,5)+[10368])
    require(len(set(dest))==49 and not set(dest).intersection(ptr), 'Independent layout')
    area = {9:0}
    for seed in (100,1000):
        payload = {32*(i+1):seed+i for i in range(49)}
        exercise(oracle['_saveExecution'],payload,area,slot=9,base=100,encoded=0,previous=0,length=length)
        require(area == {9:length,**{100+i:seed+i for i in range(49)}}, 'Save operation')
        for method, indices in [('_loadExecution',range(49)),('_loadQuote',[*range(7),*range(11,18),38])]:
            mem = ptr.copy()
            exercise(oracle[method],mem,area,base=100,c=1024)
            require(mem == {**ptr,**{dest[i]:seed+i for i in indices}}, method+' projection')
        exercise(oracle['_clearExecution'],{},area,slot=9,base=100,length=length)
        require(area == dict.fromkeys([9,*range(100,149)],0), 'Stale execution record')

    for method, key, values in [('_clearBasis','base',[1]*13),('_clearAssets','slot',[34]+[1]*34)]:
        area = dict(enumerate(values,100))
        exercise(pricing[method],{},area,**{key:100})
        require(area == dict.fromkeys(range(100,100+len(values)),0), method)
    area = {}
    for pair in [(1,(1<<128)-1,10**18,MASK),(0,0,0,0)]:
        source = dict(zip(span(1024,4),pair,strict=True))
        exercise(pricing['_writeMark'],source,area,slot=500,m=1024)
        require(area == {500:pair[0] | (pair[1]<<128),501:pair[2],502:pair[3]}, 'Mark packing')
        mem = {}
        exercise(pricing['_readMark'],mem,area,slot=500,m=1024)
        require(mem == source,'Mark round trip')
    return dict(oracle_records=2, oracle_words=49, quote_words=15, basis_cleared=13,
                listed_assets_cleared=34, mark_vectors=2, evm_execution=False, production_approved=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--capture',type=Path,required=True)
    capture = parser.parse_args().capture.resolve()
    body = C['read'](capture/'normal.json','5002836376d7d36fdc650ad409fff5baf3095d9e7085d784c1edd6deceda15f5',
                     32*C['MIB'])
    result = run(json.loads(body)['sources'])
    result.update(script=C['sha'](Path(__file__).read_bytes()),compiler_output=C['sha'](body))
    print(json.dumps(result,sort_keys=True,indent=2))
