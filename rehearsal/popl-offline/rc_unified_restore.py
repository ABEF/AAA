"""Check a private restored checkpoint and external catalogue against joined RC1.

Read-only. Resolve project imports from verified source bytes only. No RPC,
installation, journal changes or canonical-state approval.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
LOADER = '2944451afc8588f41e58120314b54b4a037089984fa76e8481440ab494086d60'
REVIEW = 'd40dbf10bf38bf21b5e686941503136cf935c93de766929ab6ac2c47392d0b11'


def source():
    path = HERE/'rc_unified_history.py'
    with path.open('rb') as stream:
        raw = stream.read(65537)
    if len(raw) > 65536 or sha256(raw).hexdigest() != LOADER:
        raise ValueError('Unverified reader loader')
    api = dict(__file__=str(path), __name__='verified_reader')
    exec(compile(raw, str(path), 'exec'), api)
    return api


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, 'Invalid review arguments. See --help.\n')


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--release', type=Path, required=True)
    for key in ('restored', 'manifest-sha256', 'receipt-sha256', 'catalogue', 'vault', 'vault-code-hash'):
        parser.add_argument('--'+key, required=True)
    args = vars(parser.parse_args())
    stage = 'release verification'
    try:
        api = source()
        tools = api['tools']()
        reader = api['install_reader'](args.pop('release'), tools)
        stage = 'restore reviewer'
        reviewer = tools['load_tool'](HERE.parents[1]/'zzz_ops/history_restore_review.py', REVIEW)
        stage = 'offline restore verification'
        try:
            result = reviewer['review'](**args)
        except reviewer['Refused'] as exc:
            # Refused carries only the reviewer's bounded stage labels.
            print('Hold at '+str(exc)+'. Preserve the archive and restore.', file=sys.stderr)
            return 1
        stage = 'final release verification'
        if api['verified'](reader.root, tools) != reader.pins:
            raise ValueError('Release drift')
        result.update(release_tree_sha256=api['TREE'], release_manifest_sha256=api['MANIFEST'],
                      service_map_sha256=api['SERVICE'], reviewer_sha256=REVIEW, offline_only=True)
    except Exception:
        print('Hold at '+stage+'. Preserve the archive and restore.', file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
