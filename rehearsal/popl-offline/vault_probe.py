"""Offline size experiment only. Never write modified Solidity or produce deployable artifacts."""
import argparse
import json
from pathlib import Path
import runpy

C = runpy.run_path(str(Path(__file__).with_name('compile_release.py')))
require, read, sha = C['require'], C['read'], C['sha']
SOURCE = 'src/ZZZVault.sol'
NAME = 'ZZZVault'


def variant(text):
    """Factor immutable loads only. No external budget read or validation is cached."""
    marker = '    receive() external payable'
    require(text.count(marker) == 1, 'Missing receive boundary')
    prefix, body = text.split(marker)
    require(body.count('migrationBudget.') == 25 and body.count('budget = migrationBudget;') == 1
            and body.count('migrationBudget') == 26 and '_budgetRef' not in text, 'Reference set')
    helper = '    function _budgetRef() private view returns (ZZZMigrationBudget) { return migrationBudget; }\n\n'
    return prefix + helper + marker + body.replace('migrationBudget', '_budgetRef()')


def layout(artifact):
    """Compare every storage field recursively without compiler-specific declaration numbers."""
    doc = artifact['storageLayout']

    def describe(ref):
        info = doc['types'][ref]
        return (info['label'], info['encoding'], info['numberOfBytes'],
                [(k, describe(info[k])) for k in ('key', 'value', 'base') if k in info],
                fields(info.get('members', [])))

    def fields(rows):
        return [(r['contract'], r['label'], r['slot'], r['offset'], describe(r['type'])) for r in rows]

    return fields(doc['storage'])


def probe(tree, capture, exe):
    build, spec, _ = C['inputs'](tree)
    normal = json.loads(read(capture/'normal.json', build['output_sha256'], 32*C['MIB']))
    prior = normal['contracts'][SOURCE][NAME]
    changes = variant(spec['sources'][SOURCE]['content'])
    spec['sources'][SOURCE]['content'] = changes
    spec['settings']['outputSelection'] = {SOURCE: {NAME: [
        'abi', 'storageLayout', 'evm.bytecode.object', 'evm.deployedBytecode.object',
        'evm.deployedBytecode.immutableReferences']}}
    body = C['compile_one'](exe, build['compiler_sha256'], spec, 8*C['MIB'])
    result = json.loads(body)
    require(all(e['severity'] == 'warning' for e in result.get('errors', [])), 'Size probe compile error')
    trial = result['contracts'][SOURCE][NAME]
    require(trial['abi'] == prior['abi'] and layout(trial) == layout(prior), 'Interface or layout drift')
    require([a['type'] for i in prior['abi'] if i['type']=='constructor' for a in i['inputs']]
            == ['address', 'uint256', 'address'], 'Vault ABI')
    sizes = {}
    for key, artifact in [('release', prior), ('experiment', trial)]:
        runtime = len(bytes.fromhex(artifact['evm']['deployedBytecode']['object']))
        init = len(bytes.fromhex(artifact['evm']['bytecode']['object'])) + 96
        require(0 < runtime <= 24576 and 96 < init <= 49152, 'Size limit')
        sizes[key] = dict(runtime=runtime, runtime_margin=24576-runtime, init_with_args=init)
    return dict(production_approved=False, release_change=False, runtime_equivalence_verified=False,
                abi_and_storage_shape_equal=True, base_output=build['output_sha256'],
                experiment_input=sha(C['encode'](spec)), experiment_output=sha(body),
                experiment_source=sha(changes.encode()), script=sha(Path(__file__).read_bytes()),
                sizes=sizes, immutable_load_counts=sorted(len(refs) for refs in
                    trial['evm']['deployedBytecode']['immutableReferences'].values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('assembly', 'capture', 'solc'):
        parser.add_argument('--'+param, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(probe(args.assembly.resolve(), args.capture.resolve(), args.solc.resolve()),
                     sort_keys=True, indent=2))
