"""Reproduce the reviewed UnixFS root offline. No daemon, pin, upload or wallet."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / 'evidence/v12-sale-content-20261213'
ARCHIVE = '2e0eaa6b333b938042d82645c73f1a26abb041e34c6c74d804f15486238cd708'
KUBO = '002422bb5665f94afe32cf1de17c473aed8020fa87c1e38dd6d7f2215395b2f6'
FLAGS = ['--recursive', '--quieter', '--cid-version=1', '--hash=sha2-256',
         '--chunker=size-262144', '--raw-leaves=true', '--pin=false',
         '--trickle=false', '--preserve-mode=false', '--preserve-mtime=false']


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(f):
    with f.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def extract(archive, directory):
    # Limit extraction to the exact reviewed archive. Never follow member links,
    # honor archive permissions, or reuse a previous partial import.
    check(archive.stat().st_size == 264654743 and digest(archive) == ARCHIVE, 'archive pin')
    content = directory / 'content'
    (content / 'metadata').mkdir(parents=True)
    records = {}
    with tarfile.open(archive, 'r|gz') as stream:
        for obj in stream:
            check(obj.isfile() and re.fullmatch(r'content/(?:metadata/)?[A-Za-z0-9-]+\.(svg|json)', obj.name)
                  and obj.name not in records and 0 < obj.size <= 16*1024**2 and len(records) < 5571,
                  'unsupported archive member')
            buf = stream.extractfile(obj).read(obj.size+1)
            check(len(buf) == obj.size, 'length')
            with (directory/obj.name).open('xb') as f:
                f.write(buf)
            records[obj.name] = dict(bytes=len(buf), sha256=hashlib.sha256(buf).hexdigest())
    meta = json.loads((content/'SHA256-manifest.json').read_bytes())
    proof = json.loads((CAPTURE/'CONTENT.json').read_bytes())
    check(len(records) == 5571 and len(meta['files']) == 5569 and
          meta['catalog_sha256'] == proof['catalog_sha256'] == records['content/packed-catalog.json']['sha256']
          and all(records['content/'+k] == v for k, v in meta['files'].items()), 'content proof')
    return content


def build(archive, kubo, output):
    check(digest(kubo) == KUBO, 'Kubo executable pin')
    output.mkdir(exist_ok=False)
    content = extract(archive, output)
    repo = output/'private-node'
    env = {k:v for k,v in os.environ.items() if k.upper() in
           ('SYSTEMROOT', 'WINDIR', 'USERPROFILE', 'TEMP', 'TMP', 'LOCALAPPDATA', 'APPDATA')}
    env.update(IPFS_PATH=str(repo), IPFS_LOGGING='error')

    def offline(*args, dest=subprocess.PIPE):
        subprocess_args = [str(kubo), '--offline', *args]
        return subprocess.run(subprocess_args, env=env, cwd=output, stdin=subprocess.DEVNULL,
                              stdout=dest, stderr=subprocess.PIPE, timeout=420, check=True).stdout

    check(offline('version', '--number').strip() == b'0.39.0', 'version')
    offline('init', '--empty-repo', '--profile=test')
    cid = offline('add', *FLAGS, str(content)).decode('ascii').strip()
    check(re.fullmatch('bafy[a-z2-7]{55}', cid), 'CIDv1 directory')
    car = output/'artwork.car'
    with car.open('xb') as dest:
        offline('dag', 'export', cid, dest=dest)
    receipt = dict(schema=1, kubo='0.39.0-windows-amd64', exe_sha256=KUBO,
                   archive_sha256=ARCHIVE, manifest_sha256=digest(content/'SHA256-manifest.json'),
                   cid=cid, flags=FLAGS, car_sha256=digest(car), car_bytes=car.stat().st_size,
                   uploaded=False, pinned=False, approved=False)
    with (output/'IMPORT.json').open('x') as out:
        json.dump(receipt, out, sort_keys=True, indent=2)
    print(cid, car.stat().st_size)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('archive', 'kubo', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    cli = parser.parse_args()
    build(cli.archive.resolve(strict=True), cli.kubo.resolve(strict=True), cli.output.resolve())
