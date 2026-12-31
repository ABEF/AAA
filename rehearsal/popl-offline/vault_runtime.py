"""Recover the measured Vault's code for isolated call overrides. No deployer or signing."""
import argparse
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE/'vault_probe.py'))
C = P['C']
need, sha, read = C['require'], C['sha'], C['read']
BASE = '0b88797cfbee0bf255f3172a24696235ddeac97f205456e44685f164f060fafd'
PROBE = '89fefb81b34d5cba9c6643471b3370c176e7541c209ecce2c5c59c101425cab0'
SCOPE = 'src/ZZZVault.sol'


def pins():
    result = json.loads(read(HERE.parents[1]/'evidence/popl-offline-20261231/VAULT_PROBE.json', PROBE))
    need(sha(read(HERE/'vault_probe.py'))==result['script'], 'Changed transformation')
    return result


def recover(assembly, solc, output):
    # The size probe recorded digests, not executable output. Recover only the measured bytes.
    pin = pins()
    build, spec, _ = C['inputs'](assembly)
    text = spec['sources'][SCOPE]['content']
    changed = P['variant'](text)
    need(sha(changed.encode())==pin['experiment_source'] and build['output_sha256']==pin['base_output'],
         'Changed source')
    spec['sources'][SCOPE]['content'] = changed
    spec['settings']['outputSelection'] = {SCOPE:{'ZZZVault':[
        'abi','storageLayout','evm.bytecode.object','evm.deployedBytecode.object',
        'evm.deployedBytecode.immutableReferences']}}
    need(sha(C['encode'](spec))==pin['experiment_input'], 'Probe input')
    raw = C['compile_one'](solc,build['compiler_sha256'],spec,8*C['MIB'])
    need(sha(raw)==pin['experiment_output'], 'Probe output')
    C['write'](output,raw)


def templates(capture, recovered):
    pin = pins()
    baseline = json.loads(read(capture/'normal.json',pin['base_output'],32*C['MIB']))
    trial = json.loads(read(recovered,pin['experiment_output'],8*C['MIB']))
    def vault(doc):
        return doc['contracts'][SCOPE]['ZZZVault']
    a, b = vault(baseline), vault(trial)
    need(a['abi']==b['abi'] and P['layout'](a)==P['layout'](b), 'Contract shape')
    base = json.loads(read(HERE.parent/'v12-guard-graph/graph.json',BASE))['instances']['vault']
    original = bytes.fromhex(a['evm']['deployedBytecode']['object'])
    runtime = b['evm']['deployedBytecode']
    optimized = bytes.fromhex(runtime['object'])
    need(sha(original)==base['template_sha256'] and len(original)==24544 and len(optimized)==23810,
         'Runtime templates')
    # Compiler declaration numbers may move across builds. The three uniquely sized
    # sets are exact for this digest. Separately prove every getter against each runtime.
    names = {25:'access',2:'migrationBudget',1:'canonicalChainId'}
    refs = runtime['immutableReferences']
    need(sorted(map(len,refs.values()))==[1,2,25], 'Unknown reference sets')
    offsets = {names[len(items)]:[r['start'] for r in items] for items in refs.values()}
    need(all(r['length']==32 for items in refs.values() for r in items),'Immutable width')
    return (original,base['offsets']), (optimized,offsets)


def bind(template, offsets, values):
    code = bytearray(template)
    used = set()
    need(values.keys()==offsets.keys(), 'Immutable names')
    for key, positions in offsets.items():
        for p in positions:
            need(0<p<=len(code)-32 and code[p-1]==0x7f and code[p:p+32]==bytes(32)
                 and not used.intersection(range(p,p+32)), 'Not a clean immutable PUSH32')
            code[p:p+32] = values[key].to_bytes(32,'big')
            used.update(range(p,p+32))
    return '0x'+code.hex()


if __name__=='__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('assembly','solc','output'):
        parser.add_argument('--'+param,type=Path,required=True)
    opt = parser.parse_args()
    recover(opt.assembly.resolve(strict=True),opt.solc.resolve(strict=True),opt.output)
    print('Exact measured Vault compiler output recovered privately.')
