"""Join a restored history and separate catalogue under the reviewed RC1 reader.

Only a private, independently assembled and verified reader is an input.
No service installation, signing, network access or package modification.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
REVIEW = 'd40dbf10bf38bf21b5e686941503136cf935c93de766929ab6ac2c47392d0b11'
VERIFY = 'be259ce81858287d58f6199b9e38fa031fef0a637653551f44e7c0571870d602'
MANIFEST = 'dbdfb7d1d3d9cd9fe95848ebec58c89937a9fb97513a3d19ae7807a96ba1fd97'
SERVICE = '242fa2e983411a068e6f99233ffc656b209c239ab82abcf8b24c499292081768'
PREFIXES = ('frontend_api', 'zzz_ops', 'indexer', 'keeper')


def pinned(path, digest, maximum=65536):
    with path.open('rb') as stream:
        raw = stream.read(maximum + 1)
    if len(raw) > maximum or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError('Unverified source')
    return raw


def verify_package(folder):
    builder = HERE.parent/'popl-complete/rc1_reader.py'
    pinned(builder, VERIFY)
    run = subprocess.run([sys.executable, '-I', '-B', str(builder), '--verify', str(folder)],
                         stdin=subprocess.DEVNULL, capture_output=True, timeout=60, check=True)
    if json.loads(run.stdout) != dict(mode='verified', offline_only=True, production_approved=False,
             reader_manifest_sha256=MANIFEST, service_files=175, service_map_sha256=SERVICE):
        raise ValueError('Reader verification refused')
    return json.loads(pinned(folder/'READER.json', MANIFEST))['service_sha256']


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, 'Invalid review inputs. See --help for the file interface.\n')


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--reader', type=Path, required=True, help='Private package with READER.json and service')
    for key in ('restored', 'manifest-sha256', 'receipt-sha256', 'catalogue', 'vault', 'vault-code-hash'):
        parser.add_argument('--'+key, required=True)
    args = vars(parser.parse_args())
    folder = args.pop('reader').absolute()
    stage = 'reader admission'
    try:
        if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
            raise ValueError('Use python -I -B')
        if any(name.split('.')[0] in PREFIXES for name in sys.modules):
            raise ValueError('Preloaded source')
        pins = verify_package(folder)
        service = folder/'service'
        checker = HERE.parents[1]/'zzz_ops/history_restore_review.py'
        source = pinned(checker, REVIEW)
        sys.path.insert(0, str(service))
        api = dict(__file__=str(checker), __name__='restore_review')
        exec(compile(source, str(checker), 'exec'), api)
        stage = 'offline restore verification'
        try:
            result = api['review'](**args)
        except api['Refused'] as exc:
            # Reviewer exposes only fixed stage names.
            print('Restore review stopped at '+str(exc)+'. Preserve all files.', file=sys.stderr)
            return 1
        stage = 'reader recheck'
        for name, module in list(sys.modules.items()):
            if name.split('.')[0] in PREFIXES:
                path = Path(module.__file__).resolve(strict=True)
                pinned(path, pins[path.relative_to(service).as_posix()], 64 << 20)
        if pins != verify_package(folder):
            raise ValueError('Reader drift')
        result.update(reader_manifest_sha256=MANIFEST, service_map_sha256=SERVICE,
                      reviewer_sha256=REVIEW, offline_only=True)
    except Exception:
        print('Restore review stopped at '+stage+'. Preserve all files.', file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
