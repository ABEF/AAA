"""Compare one confirmed history window using a separately pinned RC1 audit.

Run with python -I -B. Use private read configurations and their independently
reviewed file SHA-256 digests. The provider ID is a public label. No private
URL or filesystem path belongs in it. The receipt is new and exclusive.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import stat
import sys
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[2]
AUDIT = '74a04ed5cbb47ab0e23794760cd83d75eeb59aa9a76a57453475bef8d6f1c912'
BUILDER = 'be259ce81858287d58f6199b9e38fa031fef0a637653551f44e7c0571870d602'
MANIFEST = 'dbdfb7d1d3d9cd9fe95848ebec58c89937a9fb97513a3d19ae7807a96ba1fd97'
SERVICE = '242fa2e983411a068e6f99233ffc656b209c239ab82abcf8b24c499292081768'
PACKAGES = ('frontend_api', 'indexer', 'keeper', 'zzz_ops')


def require(ok):
    if not ok:
        raise ValueError('History review refused')


def read(path, digest, limit=65536):
    metadata = path.lstat()
    require(stat.S_ISREG(metadata.st_mode) and metadata.st_size <= limit
            and not getattr(metadata, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    with path.open('rb') as handle:
        data = handle.read(limit+1)
    require(len(data) == metadata.st_size and hashlib.sha256(data).hexdigest() == digest)
    return data


def load_tool(path, pin):
    namespace = dict(__file__=str(path), __name__='reviewed_tool')
    exec(compile(read(path, pin), str(path), 'exec'), namespace)
    return namespace


class Reader:
    """Resolve only manifest-listed Python sources, compiling the checked bytes.

    Never put the input directory on sys.path or rely on pyc discovery.
    """
    def __init__(self, folder):
        verifier = load_tool(ROOT/'rehearsal/popl-complete/rc1_reader.py', BUILDER)
        self.verify = lambda: verifier['run'](SimpleNamespace(verify=folder, output=None))
        require(self.verify() == dict(mode='verified', offline_only=True, production_approved=False,
                service_files=175, service_map_sha256=SERVICE, reader_manifest_sha256=MANIFEST))
        self.pins = json.loads(read(folder/'READER.json', MANIFEST))['service_sha256']
        self.root = folder/'service'

    def find_spec(self, fullname, path=None, target=None):
        if fullname.partition('.')[0] not in PACKAGES:
            return None
        prefix = fullname.replace('.', '/')
        package = prefix+'/__init__.py' in self.pins
        member = prefix+('/__init__.py' if package else '.py')
        require(member in self.pins)
        return importlib.util.spec_from_file_location(fullname, self.root/member, loader=self,
                                                     submodule_search_locations=[] if package else None)

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        path = Path(module.__file__)
        name = path.relative_to(self.root).as_posix()
        raw = read(path, self.pins[name], 2 << 20)
        exec(compile(raw, str(path), 'exec'), module.__dict__)


def config(path, digest, audit):
    def reject(_):
        raise ValueError('Invalid number')
    return json.loads(read(path, digest, 1 << 20), object_pairs_hook=audit['unique_object'],
                      parse_constant=reject)


def receipt_path(args, review, profile):
    out = args.output.absolute()
    require(out.resolve() == out and out.parent.is_dir() and not out.exists()
            and not out.is_symlink() and ':' not in out.name and out.name == out.name.rstrip(' .')
            and not out.is_relative_to(args.reader.absolute()))
    protected = {args.config.resolve(), args.audit_rpc_config.resolve()}
    for peer in review.peers:
        protected.update(Path(str(peer.history.database)+tail)
                         for tail in ('', '-wal', '-shm', '-journal'))
    for item in (profile.get('runtime_catalogue'), profile['earnings_history'].get('checkpoint')):
        if item:
            path = Path(item['path']).expanduser().resolve()
            protected.add(path)
            require(not out.is_relative_to(Path(str(path)+'.bodies')))
    require(out not in protected)
    return out


def compare(args):
    require(sys.flags.isolated and sys.flags.dont_write_bytecode
            and not any(k.partition('.')[0] in PACKAGES for k in sys.modules))
    reader = Reader(args.reader.absolute())
    sys.meta_path.insert(0, reader)
    audit = load_tool(ROOT/'frontend_api/history_audit.py', AUDIT)
    profile = config(args.config, args.config_sha256, audit)
    provider = config(args.audit_rpc_config, args.audit_rpc_config_sha256, audit)
    require(profile.get('mint_integration_version') == 3 and profile.get('canonical_schema') == 12)
    review = audit['HistoryAudit'](profile, provider)
    out = receipt_path(args, review, profile)
    try:
        report = review.run(args.controller, args.from_block, args.to_block)
    except audit['AuditError'] as exc:
        # The pinned auditor raises only constant non-secret codes.
        report = dict(schema=1, status='unavailable', error=str(exc))
    except Exception:
        report = dict(schema=1, status='unavailable', error='audit_failed_closed')
    require(reader.verify()['reader_manifest_sha256'] == MANIFEST)
    report.update(reader_manifest_sha256=MANIFEST, service_map_sha256=SERVICE,
                  audit_source_sha256=AUDIT, production_approved=False)
    raw = json.dumps(report, indent=2, allow_nan=False)+'\n'
    with out.open('x', encoding='utf-8', newline='\n') as handle:
        handle.write(raw)
    return dict(schema=1, status=report['status'], receipt_sha256=hashlib.sha256(raw.encode()).hexdigest())


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, 'Invalid review arguments. See --help.\n')


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    for name in ('reader', 'config', 'audit-rpc-config', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    for name in ('config-sha256', 'audit-rpc-config-sha256', 'controller'):
        parser.add_argument('--'+name, required=True)
    for name in ('from-block', 'to-block'):
        parser.add_argument('--'+name, type=int, required=True)
    args = parser.parse_args()
    try:
        result = compare(args)
    except Exception:
        result = dict(schema=1, status='unavailable', error='review_refused')
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'matched' else 2


if __name__ == '__main__':
    raise SystemExit(main())
