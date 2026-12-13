"""Reproduce the guarded V12 streams directly from Git, overlays and installed sources."""
import argparse
import gzip
import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[2]
ASSEMBLE = runpy.run_path(str(ROOT / 'scripts/prepare-fixed-artwork-source.py'))
BUILD = runpy.run_path(str(ROOT / 'scripts/build-fixed-artwork.py'))
sha, read = BUILD['sha'], BUILD['read_pinned']
PROFILE = 'guarded-fixed-artwork-review-20261213'
SOURCE = 'src/ZZZLPPositionExecutor.sol'
BASE_INPUT = '026f6ea7150201903d45c3e9478d9ad74f8f26224aa5b55b78e2938770bccbda'
BASE_EXECUTOR = '8bd510ad6fe0d553eca9a50a820dcd455d9b189942a5d65d157edc6eb53dc9de'
PATCH = 'f9e6340ec21d6ac6bcd928aec57d7349d6b029c37b29e2761ed94a53d34b8d98'
INPUT = '89951eb7eda45bda9f93a348f93157e31b278873761bd35974f3e923b1dc0141'
OUTPUT = '5002836376d7d36fdc650ad409fff5baf3095d9e7085d784c1edd6deceda15f5'
SOLC = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def standard(obj):
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')


def source():
    manifest = ASSEMBLE['load_manifest']()
    files, _ = ASSEMBLE['verified_sources'](manifest)
    controls = {name: sha(files.pop(name)) for name in BUILD['CONTROLS']}
    del files[ASSEMBLE['FOCUSED_TEST']]
    need(len(files) == 101 and sha(files[SOURCE]) == BASE_EXECUTOR, 'Base executor or closure')
    # Preserve the reviewed input ordering and settings. Replace *every* Solidity
    # source with bytes independently obtained from the admitted manifest.
    template = json.loads(gzip.decompress(read(BUILD['BASE'] / 'compiler-input.json.gz',
                                               BUILD['REFERENCE_INPUT_SHA'])))
    names = [*template['sources'], BUILD['FIXED_LIBRARY']]
    need(len(names) == 101 and set(names) == set(files), 'Source inventory')
    template['sources'] = {name: {'content': files[name].decode('utf-8')} for name in names}
    need(sha(standard(template)) == BASE_INPUT, 'Unreviewed base compiler input')
    files[SOURCE] = read(ROOT / 'profiles/v12-principal-debt' / SOURCE, PATCH)
    template['sources'][SOURCE]['content'] = files[SOURCE].decode('utf-8')
    raw = standard(template)
    need(sha(raw) == INPUT, 'Unreviewed guarded compiler input')
    return raw, {name: sha(body) for name, body in files.items()}, controls


def write(folder, name, data):
    with (folder / name).open('xb') as stream:
        stream.write(data)


def reproduce(solc, folder):
    solc = solc.resolve(strict=True)
    identity = source()
    read(solc, SOLC, 128 << 20)
    folder.mkdir(exist_ok=False)
    raw, _, _ = identity
    write(folder, 'input.json.gz', gzip.compress(raw, mtime=0))
    run = subprocess.run([str(solc), '--standard-json'], input=raw, capture_output=True,
                         env=BUILD['execution_environment'](solc), cwd=folder, timeout=600)
    write(folder, 'output.json.gz', gzip.compress(run.stdout, mtime=0))
    need(run.returncode == 0 and not run.stderr and sha(run.stdout) == OUTPUT,
         'Compiler reproduction failed')
    read(solc, SOLC, 128 << 20)
    need(source() == identity, 'Source changed during build')
    print(PROFILE, 'byte-identical compiler input and output')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solc', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    options = parser.parse_args()
    reproduce(options.solc, options.output.resolve())
