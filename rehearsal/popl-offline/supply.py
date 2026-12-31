"""Cross-check PoPL's selected compiler dependencies with offline npm content."""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import stat
import tarfile


ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'release/popl.json': '31cc730dd4d064af5f12a7eb2b5512e9fa5f6d3a2939e69e4c21abc840b605a1',
    'package.json': '932d4b2f7dd67c119223d3b7aaa667f3e7676320398c2aac0a1b56173973d083',
    'package-lock.json': '4f88f4ce04a06f93158e3def09b94414f2093745964e1996f207b180e8cc7a11',
}
MIB = 1 << 20


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(body):
    return hashlib.sha256(body).hexdigest()


def read(path, limit=MIB):
    meta = path.lstat()
    require(stat.S_ISREG(meta.st_mode) and meta.st_size <= limit
            and path.resolve(strict=True) == path, 'Unexpected file type, alias or size')
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    require(len(raw) == meta.st_size, 'Unexpected file length')
    return raw


def verified(body, pin):
    require(sha(body) == pin, 'Input digest mismatch')
    return body


def archive_bytes(cache, integrity):
    algorithm, value = integrity.split('-', 1)
    digest = base64.b64decode(value, validate=True)
    require(algorithm == 'sha512' and len(digest) == 64, 'Expected one SHA-512 lock')
    key = digest.hex()
    body = read(cache / '_cacache' / 'content-v2' / algorithm / key[:2] / key[2:4] / key[4:], 40 * MIB)
    # Authenticate the compressed bytes before giving them to a parser.
    require(hashlib.sha512(body).digest() == digest, 'Archive integrity mismatch')
    return body


def compare_members(body, package, version, selected):
    members = {'package/' + name: pin for name, pin in selected.items()}
    manifest = 'package/package.json'
    seen = set()
    expanded = 0
    count = 0
    with tarfile.open(fileobj=io.BytesIO(body), mode='r:gz') as archive:
        for member in archive:
            count += 1
            expanded += member.size
            require(count <= 4096 and 0 <= member.size <= 8 * MIB and expanded <= 96 * MIB,
                    'Unexpected archive dimensions')
            name = member.name
            require(name not in seen and member.isfile(), 'Duplicate or non-file member')
            seen.add(name)
            if name != manifest and name not in members:
                continue
            require(member.size <= MIB, 'Selected file too large')
            # Read in memory, never extract or run installation scripts.
            with archive.extractfile(member) as stream:
                raw = stream.read(MIB + 1)
            require(len(raw) == member.size, 'Truncated archive member')
            if name == manifest:
                metadata = json.loads(raw)
                require(metadata.get('name') == package and metadata.get('version') == version,
                        'Package identity mismatch')
            else:
                verified(raw, members[name])
    require(manifest in seen and members.keys() <= seen, 'Missing package sources')


def audit(root, cache):
    data = {n: json.loads(verified(read(root / n), h)) for n, h in PINS.items()}
    selection = data['release/popl.json']['compiler']['compiler_content_sha256']
    deps = {n: h for n, h in selection.items() if n.startswith('node_modules/')}
    versions = data['package.json']['devDependencies']
    packages = data['package-lock.json']['packages']
    require(versions == packages['']['devDependencies'] and len(versions) == 3 and
            len(packages) == 4 and len(deps) == 39, 'Dependency inventory mismatch')
    results = {}
    covered = set()
    for package, version in sorted(versions.items()):
        prefix = 'node_modules/' + package
        record = packages[prefix]
        require(record['version'] == version, 'Package version mismatch')
        archive = archive_bytes(cache, record['integrity'])
        selected = {n.removeprefix(prefix + '/'): h for n, h in deps.items() if n.startswith(prefix + '/')}
        require(selected, 'Unused dependency')
        compare_members(archive, package, version, selected)
        for relative, pin in selected.items():
            name = prefix + '/' + relative
            verified(read(root / name), pin)
            covered.add(name)
        results[package] = dict(version=version, sha512_integrity=record['integrity'],
                                archive_bytes=len(archive), selected_sha256=selected, matched=len(selected))
    require(covered == deps.keys(), 'Uncovered compiler dependency')
    return dict(pins=PINS, packages=results, matched=len(covered), production_approved=False,
                checker_sha256=sha(read(Path(__file__).resolve())),
                scope='Offline lockfile SHA-512 archive, package name/version, compiler selection and installed bytes.',
                limits='No independent publisher authentication, upstream advisory clearance, deployment, '
                       'transitive runtime validation or verification of unused archive content beyond integrity.')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--npm-cache', type=Path, required=True, help='Cache root containing _cacache')
    args = parser.parse_args()
    try:
        result = audit(ROOT, args.npm_cache.resolve(strict=True))
    except (OSError, ValueError, KeyError, TypeError, EOFError, tarfile.TarError) as error:
        parser.exit(1, 'Supply comparison refused (' + type(error).__name__ + '). Verify cache and pins.\n')
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
