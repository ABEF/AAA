"""Capture or check two adjacent Safe payout ledgers with the unified RC1 release.

A new capture uses the verified release for both the rollup helper and the
contract graph. Review is offline and never authorizes retry or submission.
"""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOADER = '2944451afc8588f41e58120314b54b4a037089984fa76e8481440ab494086d60'
PAIR = '7f139d8082d4827fbe3fbce910278d8dd8d4ada6f2d09de6f02450e450e1ac0e'
REPLAY = '979c0172fff5d2db1c913d7c98ddd45f7a1fdac4749a7006d0e74930e02bb148'
INTERVAL = 'ffd73240dab207a69bb720baf782211a6f225afa9be6c8fcbd63a53e51f30fc7'
DIRECT = '007b67a2308266f40c30d34aae48077312397f57f6dc443723ebe39f79a3791a'
SNAPSHOT = 'fa186738369c55696ca2e16d9354090d8b2f72385caa216d9a075c9a9d01fbe5'


def require(ok):
    if not ok:
        raise ValueError('Principal review refused')


class Release:
    def __init__(self, path):
        loader = HERE/'rc_unified_history.py'
        with loader.open('rb') as stream:
            raw = stream.read(65537)
        require(len(raw) <= 65536 and hashlib.sha256(raw).hexdigest() == LOADER)
        api = dict(__file__=str(loader), __name__='verified_reader')
        exec(compile(raw, str(loader), 'exec'), api)
        self.api = api
        self.tools = api['tools']()
        self.reader = api['install_reader'](path, self.tools)
        self.root = self.reader.root
        self.pair = self.tools['load_tool'](HERE/'rc_principal_pair.py', PAIR)
        name = 'scripts/reconcile-principal.py'
        self.r = SimpleNamespace(**self.tools['load_tool'](self.root/name, self.reader.pins[name]))
        self.catalog = self.r.offline.FixedArtworkCatalog(self.root, guarded_only=True)
        require(self.catalog.source_snapshot_sha256 == SNAPSHOT)

    def verify(self):
        require(self.api['verified'](self.root, self.tools) == self.reader.pins)

    def safe(self):
        # The independent event replay also imports these two trusted checkout
        # scripts. Its project package imports still use the verified finder.
        check = self.tools['load_tool'](HERE/'rc_review_pair.py', REPLAY)
        self.tools['read'](ROOT/'scripts/check-principal-interval.py', INTERVAL)
        self.tools['read'](ROOT/'scripts/reconcile-principal.py', DIRECT)
        return check, self.tools['load_tool'](check['REVIEW'], check['PIN'])

    def save(self, folder, txid, result):
        before, after, anchors, guard = result
        guard()
        folder.mkdir(mode=0o700, exist_ok=False)
        files = {}
        for name, book in (('parent.json', before), ('included.json', after)):
            require(book['source_sha256'] == SNAPSHOT and
                    book['principal_read_profile'] == self.pair['PROFILE'])
            data = self.r.serialize(book)
            self.r.write_exclusive(folder/name, data)
            files[name] = self.pair['sha'](data)
            self.tools['read'](folder/name, files[name], 16 << 20)
        # Bind the actual executing tree. An older two-file pair with the
        # same helper bytecode cannot substitute for this receipt.
        record = dict(schema=1, kind='principal_pair', chain=4663, inventory_sha256=files,
                      principal_package=self.api['TREE'], principal_read_profile=self.pair['PROFILE'],
                      transaction=txid, transaction_index=anchors[2], rpc_receipt_sha256=anchors[3],
                      parent=anchors[0], inclusion=anchors[1], valid_until=before['valid_until'],
                      settlement_verified=False, ready_for_submission=False)
        marker = self.r.serialize(record)
        guard()
        self.r.write_exclusive(folder/'PAIR.json', marker)
        pin = self.pair['sha'](marker)
        self.tools['read'](folder/'PAIR.json', pin)
        guard()
        return pin

    def capture(self, args):
        def inputs():
            return [self.r.offline.decode(self.tools['read'](path, pin, self.r.offline.MAX_DOCUMENT))
                    for path,pin in ((args.policy, args.policy_sha256), (args.read_config, args.read_config_sha256))]
        paths = SimpleNamespace(output=args.output, package=self.root, fixed_artwork_source=self.root)
        self.pair['check_output'](paths)
        policy, config = inputs()
        gov, _ = self.r.validate_policy(policy, self.catalog)
        started = time.monotonic()
        with self.pair['page'](self.r):
            p = self.r.Projection(config)
            self.r.validate_catalog_projection(p, self.catalog)
        ledgers = self.pair['capture'](self.r, p, policy, SNAPSHOT, gov,
                                       args.transaction, args.inclusion_hash, started)
        self.verify()
        self.pair['check_output'](paths)
        inputs()
        return dict(pair_sha256=self.save(args.output, args.transaction, ledgers),
                    release_tree_sha256=self.api['TREE'], ready_for_submission=False)

    def review(self, args):
        check, safe = self.safe()
        pinned = safe['pinned']
        folder = args.pair.absolute()
        names = {'parent.json','included.json'}
        require(folder.resolve(strict=True) == folder and folder.is_dir()
                and {p.name for p in folder.iterdir()} == names | {'PAIR.json'})
        pair = pinned(folder/'PAIR.json', args.pair_sha256)
        pins = pair['inventory_sha256']
        require(set(pins) == names and pair['principal_package'] == self.api['TREE'])
        books = [pinned(folder/k, pins[k]) for k in ('parent.json','included.json')]
        require(all(book['source_sha256'] == SNAPSHOT for book in books))
        record = pinned(args.capture, args.capture_sha256)
        # The same independent decoder enforces the full Safe ledger, payout,
        # event and ownership checks. Only the expected release ID differs.
        rule = dict(self.pair, PACKAGE=self.api['TREE'])
        report = check['bind'](rule, safe, pair, *books, record)
        self.verify()
        report.update(release_tree_sha256=self.api['TREE'], pair_sha256=args.pair_sha256)
        return report


class Parser(ArgumentParser):
    def error(self, message):
        self.exit(1, 'Invalid arguments. See --help.\n')


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest='operation', required=True)
    for operation in ('capture','review'):
        cmd = sub.add_parser(operation, allow_abbrev=False)
        cmd.add_argument('--release', required=True, type=Path)
        for k in (('policy','read-config') if operation=='capture' else ('pair','capture')):
            cmd.add_argument('--'+k, required=True, type=Path)
            cmd.add_argument('--'+k+'-sha256', required=True)
        if operation=='capture':
            cmd.add_argument('--transaction', required=True)
            cmd.add_argument('--inclusion-hash', required=True)
            cmd.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        release = Release(args.release)
        result = release.capture(args) if args.operation=='capture' else release.review(args)
    except Exception:
        parser.exit(1,'No accepted principal result. Keep partial evidence and reconcile independently.\n')
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0 if args.operation=='capture' or result['result']=='selection_paid' else 2


if __name__=='__main__':
    raise SystemExit(main())
