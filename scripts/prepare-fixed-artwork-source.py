"""Assemble the exact offline fixed-artwork source profile without building it."""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / 'profiles' / 'fixed-artwork'
BASE_REVISION = '7b55c8900f657e29416c887f8223673b128081e9'
MANIFEST_SHA256 = 'ab1bcdcf3bb1b1effb1967e6d3e53a2bf4271f70d8b76b25d99951ffda91b5d0'
CONTROL_FILES = frozenset(('foundry.toml', 'package.json', 'package-lock.json', 'scripts/install-deps.sh'))
DEPENDENCIES = ('node_modules/@openzeppelin/contracts/', 'node_modules/@uniswap/v4-core/',
                'node_modules/@uniswap/v4-periphery/')
FOCUSED_TEST = 'test/FixedArtworkMint.t.sol'
RECEIPT = 'FIXED_ARTWORK_SOURCE.json'
MAX_MANIFEST_BYTES = 64 * 1024
MAX_FILE_BYTES = 512 * 1024
MAX_CLOSURE_BYTES = 8 * 1024 * 1024
GIT_TIMEOUT_SECONDS = 30
SAFE_PATH = re.compile(r'[A-Za-z0-9_@.-]+(?:/[A-Za-z0-9_@.-]+)*\Z')
SHA256 = re.compile(r'[a-f0-9]{64}\Z')


class AssemblyError(ValueError):
    pass


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


def read_file(root, relative, limit=MAX_FILE_BYTES):
    path = root / relative
    try:
        if path.resolve(strict=True) != path or not stat.S_ISREG(path.lstat().st_mode):
            raise AssemblyError(f'not a regular in-place file: {relative}')
        with path.open('rb') as stream:
            raw = stream.read(limit + 1)
    except OSError:
        raise AssemblyError(f'cannot read required file: {relative}') from None
    if not raw or len(raw) > limit:
        raise AssemblyError(f'file outside size bounds: {relative}')
    return raw


def unique_keys(items):
    value = {}
    for key, entry in items:
        if key in value:
            raise AssemblyError('duplicate manifest key')
        value[key] = entry
    return value


def category(path, origin):
    if path in CONTROL_FILES and origin == 'git':
        return 'controls'
    if path.startswith('src/') and path.endswith('.sol') and origin in ('git', 'overlay'):
        return 'project'
    if path.startswith(DEPENDENCIES) and path.endswith('.sol') and origin == 'local':
        return 'dependencies'
    if path == FOCUSED_TEST and origin == 'overlay':
        return 'tests'
    raise AssemblyError(f'file or origin outside source profile: {path}')


def load_manifest():
    raw = read_file(PROFILE, 'manifest.json', MAX_MANIFEST_BYTES)
    if sha256(raw) != MANIFEST_SHA256:
        raise AssemblyError('fixed-artwork manifest SHA-256 mismatch')
    manifest = json.loads(raw, object_pairs_hook=unique_keys)
    if (not isinstance(manifest, dict) or set(manifest) != {'schema', 'base_revision', 'files'} or
            type(manifest['schema']) is not int or manifest['schema'] != 1 or
            manifest['base_revision'] != BASE_REVISION or not isinstance(manifest['files'], list) or
            not 105 <= len(manifest['files']) <= 106):
        raise AssemblyError('invalid fixed-artwork manifest envelope')
    counts = Counter()
    paths = set()
    for row in manifest['files']:
        if not isinstance(row, dict) or set(row) != {'path', 'origin', 'sha256'}:
            raise AssemblyError('invalid source manifest row')
        path, origin, digest = row['path'], row['origin'], row['sha256']
        if (not isinstance(path, str) or len(path) > 240 or not SAFE_PATH.fullmatch(path) or
                any(part in ('.', '..') or part.endswith('.') for part in path.split('/')) or
                path.casefold() in paths or not isinstance(digest, str) or not SHA256.fullmatch(digest)):
            raise AssemblyError('invalid or duplicate source manifest path or digest')
        paths.add(path.casefold())
        counts[category(path, origin)] += 1
    if counts['project'] != 62 or counts['dependencies'] != 39 or counts['controls'] != 4:
        raise AssemblyError('fixed-artwork closure counts disagree')
    return manifest


def read_git_blobs(paths):
    """Use raw pinned objects; working-tree sources and Git filters never apply."""
    requests = ''.join(f'{BASE_REVISION}:{path}\n' for path in paths).encode('ascii')
    try:
        result = subprocess.run(
            ['git', '--no-replace-objects', 'cat-file', '--batch'], cwd=ROOT, input=requests,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=GIT_TIMEOUT_SECONDS,
            env={**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_ALLOW_PROTOCOL': ''},
        )
    except (OSError, subprocess.SubprocessError):
        raise AssemblyError('cannot read the frozen Git source revision') from None
    payload = result.stdout
    if len(payload) > MAX_CLOSURE_BYTES:
        raise AssemblyError('frozen Git source response exceeds byte limit')
    cursor = 0
    blobs = {}
    for path in paths:
        end = payload.find(b'\n', cursor, cursor + 512)
        if end == -1:
            raise AssemblyError('truncated frozen Git source response')
        fields = payload[cursor:end].split()
        if len(fields) != 3 or fields[1] != b'blob' or not fields[2].isdigit():
            raise AssemblyError(f'frozen revision lacks the required regular blob: {path}')
        size = int(fields[2])
        cursor = end + 1 + size
        if not 0 < size <= MAX_FILE_BYTES or payload[cursor:cursor + 1] != b'\n':
            raise AssemblyError(f'frozen source blob outside size bounds: {path}')
        blobs[path] = payload[end + 1:cursor]
        cursor += 1
    if cursor != len(payload):
        raise AssemblyError('trailing frozen Git source data')
    return blobs


def verified_sources(manifest):
    rows = manifest['files']
    git_blobs = read_git_blobs([row['path'] for row in rows if row['origin'] == 'git'])
    data = {}
    size = 0
    for row in rows:
        path = row['path']
        origin = row['origin']
        raw = git_blobs[path] if origin == 'git' else read_file(PROFILE if origin == 'overlay' else ROOT, path)
        if sha256(raw) != row['sha256']:
            raise AssemblyError(f'source SHA-256 mismatch: {path} ({origin})')
        size += len(raw)
        if size > MAX_CLOSURE_BYTES:
            raise AssemblyError('verified source closure exceeds byte limit')
        data[path] = raw
    return data, size


def write_source_tree(output, data, receipt):
    """Reserve a new destination and clean only entries this process created."""
    if not output.name:
        raise AssemblyError('a fresh output directory name is required')
    output = output.parent.resolve(strict=True) / output.name
    try:
        output.mkdir()
    except FileExistsError:
        raise AssemblyError('output already exists; choose a fresh directory') from None
    directories = [output]
    files = []
    try:
        for relative, raw in [*data.items(), (RECEIPT, receipt)]:
            path = output / relative
            for parent in reversed(path.parents):
                if parent.is_relative_to(output) and parent not in directories:
                    parent.mkdir()
                    directories.append(parent)
            with path.open('xb') as stream:
                files.append(path)
                stream.write(raw)
    except BaseException:
        try:
            for path in reversed(files):
                path.unlink()
            for path in reversed(directories):
                path.rmdir()
        except OSError:
            raise AssemblyError('partial output could not be fully removed; never use it') from None
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True, help='new directory in an existing parent')
    args = parser.parse_args(argv)
    try:
        manifest = load_manifest()
        data, size = verified_sources(manifest)
        receipt = {
            'schema': 1, 'profile': 'fixed-artwork', 'base_revision': BASE_REVISION,
            'manifest_sha256': MANIFEST_SHA256, 'files': len(data), 'source_bytes': size,
        }
        raw = (json.dumps(receipt, sort_keys=True) + '\n').encode('ascii')
        write_source_tree(args.output, data, raw)
    except (AssemblyError, UnicodeError, json.JSONDecodeError) as error:
        print(f'Fixed artwork assembly refused: {error}', file=sys.stderr)
        return 1
    except OSError:
        print('Fixed artwork assembly refused: output filesystem error', file=sys.stderr)
        return 1
    print(raw.decode('ascii'), end='')
    return 0


if __name__ == '__main__':
    sys.exit(main())
