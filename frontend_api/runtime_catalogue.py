"""Optional reviewed exact-runtime data, never cached chain or financial state.

An offline candidate/checker verifies Ethereum Keccak against the configured
runtime pins. Adoption separately pins the complete candidate with SHA-256.
Readers compare their own live canonical code bytes against those exact bytes;
the returned known Keccak still faces each caller's own expected-pin comparison.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

from zzz_ops.abi import keccak256
from zzz_ops.errors import WorkLimit
from zzz_ops.work_budget import checkpoint


ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 1024 * 1024
MAX_RUNTIME_BYTES = 24_576
SOURCES = ('frontend_api/runtime_catalogue.py', 'frontend_api/canonical_cache.py',
           'frontend_api/service.py', 'zzz_ops/abi.py', 'scripts/build-runtime-catalogue.py')
DOMAIN = 'popl_reviewed_exact_runtime_catalogue_v1'
ADDRESS = re.compile(r'0x[0-9a-f]{40}')
HASH = re.compile(r'0x[0-9a-f]{64}')
SHA = re.compile(r'[0-9a-f]{64}')


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _unique_pairs(rows):
    result = {}
    for key, value in rows:
        _require(key not in result, 'Duplicate runtime catalogue field')
        result[key] = value
    return result


def source_identity():
    return {name: hashlib.sha256((ROOT / name).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
            for name in SOURCES}


def configuration_identity(config):
    """Exclude transport secrets and the two independently reviewed pointers."""
    copied = {k: v for k, v in config.items() if k not in ('rpc_urls', 'runtime_catalogue')}
    if type(copied.get('earnings_history')) is dict:
        copied['earnings_history'] = {k: v for k, v in copied['earnings_history'].items() if k != 'checkpoint'}
    if (copied.get('mint_integration_version') == 3 and copied.get('canonical_schema') == 12
            and copied.get('mint_artwork_profile') == 3 and copied.get('protocol_policy_version') == 2):
        # The catalogue attests runtime identities, not the physical location
        # of SQLite. Keep each epoch's chain, contracts, start, parent, limits
        # and order. The API configuration and recovery manifest separately
        # bind actual paths and backed-up bytes, respectively.
        def epoch(row, index):
            if type(row) is not dict or type(row.get('history')) is not dict:
                return row
            history = row['history']
            _require(type(history.get('database')) is str and history['database'],
                     'Runtime catalogue requires an explicit history path')
            return {**row, 'history': {**history, 'database': f'databases/{index:03d}.sqlite'}}
        peers = copied.get('predecessors', [])
        _require(type(peers) is list and len(peers) <= 8, 'Invalid runtime catalogue lineage')
        if 'predecessors' in copied:
            copied['predecessors'] = [epoch(row, index) for index, row in enumerate(peers)]
        copied = epoch(copied, len(peers))
    return hashlib.sha256(json.dumps(copied, sort_keys=True, separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def reviewed_pins(config):
    """Collect explicit address/code_hash pairs; missing live targets fail later."""
    pins = {}
    remaining = 20_000
    def visit(value, depth):
        nonlocal remaining
        remaining -= 1
        _require(remaining >= 0 and depth <= 24, 'Runtime catalogue configuration exceeds bounds')
        if type(value) is dict:
            if 'address' in value and 'code_hash' in value and value['code_hash'] is not None:
                target, digest = value['address'], value['code_hash']
                _require(type(target) is str and ADDRESS.fullmatch(target.lower()) is not None and
                         int(target, 16) != 0 and type(digest) is str and HASH.fullmatch(digest.lower()) is not None and
                         int(digest, 16) != 0, 'Invalid reviewed runtime pin')
                target, digest = target.lower(), digest.lower()
                _require(target not in pins or pins[target] == digest, 'Conflicting reviewed runtime pins')
                pins[target] = digest
            for key, item in value.items():
                if key not in ('runtime_catalogue', 'rpc_urls', 'checkpoint'):
                    visit(item, depth + 1)
        elif type(value) is list:
            for item in value:
                visit(item, depth + 1)
    visit(config, 0)
    _require(bool(pins), 'Runtime catalogue requires reviewed address pins')
    return tuple(sorted(pins.items()))


@dataclass(frozen=True)
class Catalogue:
    path: str
    sha256: str
    configuration_sha256: str
    pins: tuple

    def identity(self):
        return {'schema': 1, 'sha256': self.sha256,
                'configuration_sha256': self.configuration_sha256}


@dataclass(frozen=True)
class Candidate:
    raw: bytes
    bodies: dict


def body_directory(path):
    return Path(str(path) + '.bodies')


def configured(config):
    value = config.get('runtime_catalogue')
    if value is None and 'runtime_catalogue' not in config:
        return None
    _require(type(config.get('accounting_version')) is int and config['accounting_version'] == 7 and type(config.get('wallet_read_batch')) is int and
             config['wallet_read_batch'] == 1, 'Runtime catalogue requires explicit exact read batching')
    _require(type(value) is dict and set(value) == {'schema', 'path', 'sha256'} and
             type(value['schema']) is int and value['schema'] == 1 and
             type(value['path']) is str and 0 < len(value['path']) <= 4096 and '\x00' not in value['path'] and
             type(value['sha256']) is str and SHA.fullmatch(value['sha256']) is not None,
             'Invalid reviewed runtime catalogue configuration')
    return Catalogue(value['path'], value['sha256'], configuration_identity(config), reviewed_pins(config))


def _validate(raw, spec):
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES and
             hashlib.sha256(raw).hexdigest() == spec.sha256, 'Runtime catalogue SHA-256 differs')
    try:
        payload = json.loads(raw, object_pairs_hook=_unique_pairs)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError('Malformed runtime catalogue') from exc
    _require(type(payload) is dict and set(payload) == {'schema', 'kind', 'configuration_sha256', 'sources', 'rows'} and
             type(payload['schema']) is int and payload['schema'] == 1 and
             payload['kind'] == 'reviewed_exact_runtime_catalogue_candidate' and
             payload['configuration_sha256'] == spec.configuration_sha256 and
             payload['sources'] == source_identity(), 'Runtime catalogue source/configuration binding differs')
    rows = payload['rows']
    _require(type(rows) is list and len(rows) == len(spec.pins), 'Runtime catalogue inventory differs')
    result = {}
    for row, (target, expected) in zip(rows, spec.pins):
        checkpoint()
        _require(type(row) is dict and set(row) == {'address', 'keccak256', 'body_sha256'} and
                 row['address'] == target and row['keccak256'] == expected and
                 type(row['body_sha256']) is str and SHA.fullmatch(row['body_sha256']) is not None,
                 'Runtime catalogue row differs from reviewed pins')
        result[target] = (expected, row['body_sha256'])
    return result


def _read(spec, *, recompute=False):
    with Path(spec.path).open('rb') as handle:
        raw = handle.read(MAX_BYTES + 1)
    rows = _validate(raw, spec)
    bodies, keccaks, total = {}, {}, 0
    for expected, digest in rows.values():
        checkpoint()
        if digest not in bodies:
            with (body_directory(spec.path) / (digest + '.bin')).open('rb') as handle:
                body = handle.read(MAX_RUNTIME_BYTES + 1)
            _require(0 < len(body) <= MAX_RUNTIME_BYTES and hashlib.sha256(body).hexdigest() == digest,
                     'Runtime catalogue body size or SHA-256 differs')
            code = '0x' + body.hex()
            total += len(code)
            _require(total <= 8 * 1024 * 1024, 'Runtime catalogue bodies exceed the unchanged retained bound')
            bodies[digest] = code
            if recompute:
                keccaks[digest] = '0x' + keccak256(body).hex()
        if recompute:
            _require(keccaks[digest] == expected, 'Runtime catalogue Ethereum Keccak differs')
    return rows, bodies


def check(config, path, sha256):
    """Explicit offline admission check; generation alone is never approval."""
    spec = configured({**config, 'runtime_catalogue': {'schema': 1, 'path': str(path), 'sha256': sha256}})
    rows, bodies = _read(spec, recompute=True)
    return {'schema': 1, 'candidate_sha256': sha256, 'runtime_count': len(rows),
            'candidate_bytes': Path(path).stat().st_size, 'distinct_bodies': len(bodies),
            'all_ethereum_keccak_recomputed': True,
            'approval_or_adoption': False}


def create(config, rpc, block):
    """Read exact reviewed pins at one caller-selected canonical block."""
    _require(type(block) is dict and set(block) == {'blockHash', 'requireCanonical'} and
             block['requireCanonical'] is True and type(block['blockHash']) is str and
             HASH.fullmatch(block['blockHash']) is not None, 'Runtime catalogue needs a canonical block')
    _require(type(config.get('accounting_version')) is int and config['accounting_version'] == 7 and type(config.get('wallet_read_batch')) is int and
             config['wallet_read_batch'] == 1, 'Runtime catalogue requires explicit exact read batching')
    sources = source_identity()
    rows, bodies = [], {}
    for target, expected in reviewed_pins(config):
        checkpoint()
        raw = rpc.call('eth_getCode', [target, dict(block)])
        _require(type(raw) is str and re.fullmatch(r'0x(?:[0-9a-fA-F]{2}){1,24576}', raw) is not None,
                 'Missing or oversized reviewed runtime')
        raw = raw.lower()
        _require('0x' + keccak256(bytes.fromhex(raw[2:])).hex() == expected,
                 'Actual runtime differs from reviewed Ethereum Keccak pin')
        body = bytes.fromhex(raw[2:])
        body_sha = hashlib.sha256(body).hexdigest()
        bodies[body_sha] = body
        rows.append({'address': target, 'keccak256': expected, 'body_sha256': body_sha})
    _require(source_identity() == sources, 'Runtime catalogue sources changed during construction')
    payload = {'schema': 1, 'kind': 'reviewed_exact_runtime_catalogue_candidate',
               'configuration_sha256': configuration_identity(config), 'sources': sources, 'rows': rows}
    raw = (json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()
    _require(len(raw) <= MAX_BYTES, 'Runtime catalogue exceeds one MiB')
    _require(sum(2 + 2 * len(body) for body in bodies.values()) <= 8 * 1024 * 1024,
             'Runtime catalogue bodies exceed the unchanged retained bound')
    return Candidate(raw, bodies)


def publish(candidate, path):
    """Publish body files exclusively, then the index; preserve failed outputs."""
    from frontend_api.earnings_checkpoint_build import publish_candidate
    path = Path(path)
    if path.exists():
        raise FileExistsError('Runtime catalogue candidate already exists')
    directory = body_directory(path)
    directory.mkdir(mode=0o700)  # Existing or failed bundles are never repaired.
    for digest, body in sorted(candidate.bodies.items()):
        _require(type(body) is bytes and 0 < len(body) <= MAX_RUNTIME_BYTES and
                 hashlib.sha256(body).hexdigest() == digest, 'Runtime candidate body changed')
        publish_candidate(directory / (digest + '.bin'), body)
    return publish_candidate(path, candidate.raw)


def digest(spec, target, raw, *, state=None):
    """Exact-byte verification; retained static data shares the raw-cache quota."""
    from frontend_api.canonical_cache import MAX_ENTRY_BYTES, MAX_RETAINED_BYTES, _json_size
    checkpoint()
    domain = (DOMAIN, spec.sha256, spec.configuration_sha256)
    marker = (*domain, 'loaded')
    if state is not None and marker in state.replies:
        row = state.replies.get((*domain, target))
        code = None if row is None else state.replies.get((*domain, 'body', row[1]))
    else:
        rows, bodies = _read(spec)
        if state is not None:
            pending = {(*domain, address): value for address, value in rows.items()}
            pending.update({(*domain, 'body', digest): code for digest, code in bodies.items()})
            pending[marker] = True
            total = 0
            for key, value in pending.items():
                key_size = _json_size(key, MAX_ENTRY_BYTES)
                value_size = _json_size(value, MAX_ENTRY_BYTES)
                _require(key_size is not None and value_size is not None and key_size + value_size <= MAX_ENTRY_BYTES,
                         'Runtime catalogue entry exceeds the unchanged cache bound')
                total += key_size + value_size
            if state.retained_bytes + total > MAX_RETAINED_BYTES:
                raise WorkLimit('rpc_budget')
            checkpoint()
            state.replies.update(pending)
            state.retained_bytes += total
        row = rows.get(target)
        code = None if row is None else bodies.get(row[1])
    _require(row is not None and code == raw.lower(), 'Live runtime differs from reviewed exact catalogue')
    checkpoint()
    return row[0]
