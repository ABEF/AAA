"""Assemble the guarded V12 planner inputs from the two reviewed compiler streams.

Works offline. No constructor, configuration, RPC, transaction or signer.
"""
import argparse
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rebuild as R
from zzz_ops import deployment_plan as D
from zzz_ops.function_reference import _constructor_bounds

PROFILE = 'guarded-fixed-artwork-20261214'
SUBDIR = 'guarded-v12'


def contents(build):
    # Rebuild the entire input from Git + dependencies + both overlays. Check
    # compiler bytes independently of gzip metadata or local directory names.
    raw, pins, controls = R.source()
    paths = {}
    for key, expected in (('input', R.INPUT), ('output', R.OUTPUT)):
        path = build / (key + '.json.gz')
        R.need(path.is_file() and path.resolve() == path and path.stat().st_size <= D.MAX_BUILD,
               'Invalid build file')
        with gzip.open(path, 'rb') as stream:
            body = stream.read(D.MAX_BUILD + 1)
        R.need(len(body) <= D.MAX_BUILD and R.sha(body) == expected, 'Compiler stream changed')
        paths['compiler-' + key + '.json'] = body
    R.need(raw == paths['compiler-input.json'], 'Different source graph')
    compiled = D.decode(paths['compiler-output.json'], D.MAX_BUILD)
    base = D.trusted_build(D.FIXED_ARTWORK_BUILD_PROFILE)
    name = base['gates']
    prior = json.loads(R.read(R.ROOT/base['directory']/name, base['files'][name]))
    names = {(row['path'],row['name']) for row in prior['gates']}
    gates = []
    for path, group in sorted(compiled['contracts'].items()):
        for name, obj in sorted(group.items()):
            creation = obj['evm']['bytecode']['object']
            if not path.startswith('src/') or not creation:
                continue
            arguments = _constructor_bounds(obj['abi'])['minimum_argument_bytes']
            init = len(bytes.fromhex(creation)) + arguments
            runtime = len(bytes.fromhex(obj['evm']['deployedBytecode']['object']))
            R.need((path,name) in names and 0 < runtime <= 24576 and init <= 49152, 'Size or role drift')
            gates.append(dict(path=path, name=name, runtime=runtime, minimum_init=init,
                              runtime_ok=True, creation_ok=True))
    R.need(len(gates) == len(names) == 49 and set(compiled['sources']) == set(pins), 'Missing objects')
    manifest = dict(profile=PROFILE, compiler_content_sha256=pins, gates=gates,
                    controls_sha256=controls, compiler_sha256=R.SOLC,
                    input_sha256=R.INPUT, output_sha256=R.OUTPUT, production_approved=False)
    paths['BUILD.json'] = D.canonical(manifest)
    return paths


def assemble(build, output):
    paths = contents(build.resolve(strict=True))
    R.need({name:R.sha(raw) for name,raw in paths.items()} ==
           D.trusted_build(PROFILE)['files'], 'Unreviewed guarded capsule')
    data = {name: row['content'].encode() for name,row in
            json.loads(paths['compiler-input.json'])['sources'].items()}
    data.update({SUBDIR+'/'+k:v for k,v in paths.items()})
    receipt = D.canonical(dict(profile=PROFILE, files=101, production_approved=False,
                               build_sha256=R.sha(paths['BUILD.json'])))
    R.ASSEMBLE['write_source_tree'](output,data,receipt)
    D.Artifacts(build_profile=PROFILE,source_capsule=output)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--build', type=Path, required=True)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    try:
        assemble(args.build,args.output)
    except (OSError,ValueError,KeyError,EOFError):
        cli.exit(1,'Guarded preparation refused. Preserve any output and inspect offline.\n')
    print(PROFILE,'101 sources, 49 size gates. Offline review only.')
