"""Compare confirmed local history with a second provider using the unified RC1 release.

Run with python -I -B from the trusted checkout. Both configuration files
require independent SHA-256 pins. This only reviews one bounded window.
"""
import hashlib
import json
from pathlib import Path
import re
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = '26a159bcb5906522cef1d219397975a28d1d054d7103171a294421cc3ab56cd5'
BUILDER = '5b5aa5b71326aeed225b4ef280b9e40cadbcfc93f57af703386b01fe813f0729'
MANIFEST = '742999543bce70d7741dc4c6048afe44b55dbce89b5c0292718e0d6ff8a89f91'
SERVICE = '14bca9a8f3dc7ea7c7a5b555461b463cf162d0df3bd6d38e7d79509b08a518c4'
TREE = '6b5d79a6b7b6b527ee83b713624d579e04e406983cafa9bb0e467a9dfcf9359b'


def require(ok):
    if not ok:
        raise ValueError('Unified history review refused')


def tools():
    path = HERE/'rc_history_review.py'
    with path.open('rb') as handle:
        raw = handle.read(65537)
    require(len(raw) <= 65536 and hashlib.sha256(raw).hexdigest() == BASE)
    shared = dict(__file__=str(path), __name__='review')
    exec(compile(raw, str(path), 'exec'), shared)
    return shared


def verified(folder, shared):
    tool = HERE.parent/'popl-complete/rc1_unified_release.py'
    result = shared['load_tool'](tool, BUILDER)['verify'](folder)
    require(result['tree_sha256'] == TREE
            and result['manifest_sha256'] == MANIFEST and result['service_map_sha256'] == SERVICE
            and result['corrected_reader_included'] is True and result['files'] == 2466
            and result['signing_authorized'] is False and result['service_adoption_authorized'] is False
            and result['offline_only'] is True and result['production_approved'] is False)
    pins = json.loads(shared['read'](folder/'release/popl.json', MANIFEST, 1 << 20))['service_sha256']
    require(len(pins) == 176 and hashlib.sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest() == SERVICE)
    return pins


def install_reader(folder, shared):
    require(sys.flags.isolated and sys.flags.dont_write_bytecode
            and not any(k.partition('.')[0] in shared['PACKAGES'] for k in sys.modules))

    class Unified(shared['Reader']):
        """Only compile verified service sources. Never add the release to sys.path."""
        def __init__(self, path):
            self.root = path.absolute()
            self.pins = verified(self.root, shared)

    reader = Unified(folder)
    sys.meta_path.insert(0, reader)
    return reader


def compare(args, shared):
    reader = install_reader(args.reader, shared)
    audit = shared['load_tool'](ROOT/'frontend_api/history_audit.py', shared['AUDIT'])
    profile = shared['config'](args.config, args.config_sha256, audit)
    provider = shared['config'](args.audit_rpc_config, args.audit_rpc_config_sha256, audit)
    require(profile.get('mint_integration_version') == 3 and profile.get('canonical_schema') == 12)
    review = audit['HistoryAudit'](profile, provider)
    out = shared['receipt_path'](args, review, profile)
    try:
        report = review.run(args.controller, args.from_block, args.to_block)
    except audit['AuditError'] as exc:
        report = dict(schema=1, status='unavailable', error=str(exc))
    except Exception:
        report = dict(schema=1, status='unavailable', error='audit_failed_closed')
    require(verified(reader.root, shared) == reader.pins)
    shared['read'](args.config, args.config_sha256, 1 << 20)
    shared['read'](args.audit_rpc_config, args.audit_rpc_config_sha256, 1 << 20)
    require(shared['receipt_path'](args, review, profile) == out)
    report.update(release_tree_sha256=TREE, release_manifest_sha256=MANIFEST,
                  service_map_sha256=SERVICE, audit_source_sha256=shared['AUDIT'], production_approved=False)
    raw = (json.dumps(report, indent=2, allow_nan=False)+'\n').encode()
    with out.open('xb') as handle:
        handle.write(raw)
    return dict(schema=1, status=report['status'], receipt_sha256=hashlib.sha256(raw).hexdigest())


def height(text):
    require(re.fullmatch('[0-9]{1,19}', text))
    return int(text)


def main():
    try:
        shared = tools()
        parser = shared['Parser'](description=__doc__, allow_abbrev=False)
        parser.add_argument('--release', dest='reader', type=Path, required=True)
        for name in ('config', 'audit-rpc-config', 'output'):
            parser.add_argument('--'+name, type=Path, required=True)
        for name in ('config-sha256', 'audit-rpc-config-sha256', 'controller'):
            parser.add_argument('--'+name, required=True)
        for name in ('from-block', 'to-block'):
            parser.add_argument('--'+name, type=height, required=True)
        args = parser.parse_args()
        result = compare(args, shared)
    except Exception:
        result = dict(schema=1, status='unavailable', error='review_refused')
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'matched' else 2


if __name__ == '__main__':
    raise SystemExit(main())
