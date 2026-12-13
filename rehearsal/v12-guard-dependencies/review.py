"""V12 external dependencies. Fixed public read targets, no credentials or signing.

Run with --mode pinax for a single EIP-1898 anchor, --mode archive for the
preserved 12 December raw capture, or --mode sourcify for public source receipts.
Use --record to create one exclusive JSON receipt. No raw RPC/source bodies saved.
"""
import argparse
import hashlib
import http.client
import json
from pathlib import Path
import re
import runpy
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'evidence/v12-guard-dependencies-20261213'
sys.path.insert(0, str(ROOT))
from zzz_ops.abi import keccak256
from zzz_ops.rpc import _unique_object, _reject_constant, _finite_float

PINS = runpy.run_path(str(ROOT / 'scripts/verify-hookless-pool.py'))
GENESIS = '0xaad15f3d702aaea00caf3e9bb56395efe9127bc3b31b24921abf1eee3409305c'
ROLES = ('zzz', 'positions', 'core', 'permit2', 'state')
ADDRESS = {role: PINS['ADDRESSES'][role] for role in ROLES}
TAGS = ('implementation', 'admin', 'beacon')
READS = [('positions', 'poolManager', 'core'), ('positions', 'permit2', 'permit2'),
         ('state', 'poolManager', 'core'), ('core', 'owner', None),
         ('core', 'protocolFeeController', None), ('zzz', 'decimals', 18),
         ('zzz', 'totalSupply', None)]


class Refused(Exception):
    """Only locally defined failures enter receipts."""


def need(condition, reason):
    if not condition:
        raise Refused(reason)


def parse(raw):
    return json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant,
                      parse_float=_finite_float)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def digest(raw):
    return '0x' + keccak256(raw).hex()


def payload(value):
    need(isinstance(value, str) and re.fullmatch('0x([a-fA-F0-9]{2}){1,24576}', value), 'invalid_runtime')
    return bytes.fromhex(value[2:])


def runtime(role, value):
    code = payload(value)
    pin = digest(code)
    need(pin == PINS['EXPECTED_RUNTIME_HASHES'][role], 'runtime_mismatch')
    # These pinned Solidity images end in INVALID then one known CBOR shape.
    # Skip PUSH operands. This is a bytecode inventory, not reachability proof.
    end = len(code) - 2 - int.from_bytes(code[-2:], 'big')
    meta = code[end:-2]
    need(end > 1 and code[end - 1] == 254 and
         re.fullmatch(rb'(?:\xa1|\xa2\x64ipfs\x58\x22\x12\x20.{32})\x64solc\x43.{3}', meta, re.S),
         'metadata')
    sites = {}
    pc = 0
    names = {0x55: 'SSTORE', 0xf0: 'CREATE', 0xf1: 'CALL', 0xf2: 'CALLCODE', 0xf4: 'DELEGATECALL',
             0xf5: 'CREATE2', 0xfa: 'STATICCALL', 0xff: 'SELFDESTRUCT'}
    while pc < end:
        op = code[pc]
        if op in names:
            sites.setdefault(names[op], []).append(pc)
        pc += op - 94 if 96 <= op < 128 else 1
    need(pc == end, 'instruction_boundary')
    if role == 'positions':
        need(sites.get('DELEGATECALL') == [7137] and code[7135:7137] == b'\x30\x5a',
             'unexpected_delegation')
    else:
        need('DELEGATECALL' not in sites, 'unexpected_delegation')
    need(not {'CREATE', 'CREATE2', 'CALLCODE', 'SELFDESTRUCT'}.intersection(sites), 'unexpected_control')
    if role == 'zzz':
        need(set(sites) == {'SSTORE'}, 'unexpected_token_interaction')
    return dict(address=ADDRESS[role], runtime_keccak=pin, length=len(code),
                solc='.'.join(map(str, meta[-3:])), opcode_offsets=sites)


class Public:
    def __init__(self):
        self.started = time.monotonic()
        self.previous = None
        self.requests = 0

    def fetch(self, host, path, body=None):
        if self.previous is not None:
            time.sleep(max(0, 1.5 + self.previous - time.monotonic()))
        self.previous = time.monotonic()
        need(self.requests < 32 and self.previous - self.started < 110, 'request_budget')
        self.requests += 1
        connection = http.client.HTTPSConnection(host, timeout=9)
        try:
            connection.request('GET' if body is None else 'POST', path, body=body,
                               headers={'User-Agent': 'PoPL-public-contract-review/1.0',
                                        'Content-Type': 'application/json', 'Accept-Encoding': 'identity'})
            reply = connection.getresponse()
            need(reply.status == 200, 'http_' + str(reply.status))
            raw = reply.read(2*1024*1024 + 1)
            need(len(raw) <= 2*1024*1024 and time.monotonic() - self.started <= 120, 'response_budget')
            return parse(raw)
        finally:
            connection.close()

    def rpc(self, method, params):
        need(method in {'eth_chainId', 'eth_getBlockByNumber', 'eth_getStorageAt', 'eth_getCode', 'eth_call'},
             'method')
        query = dict(jsonrpc='2.0', id=self.requests + 1, method=method, params=params)
        result = self.fetch('robinhood.rpc.pinax.network', '/', json.dumps(query).encode())
        return checked(query, result)


def checked(query, result):
    need(type(result) is dict and type(result.get('id')) is int and result['id'] == query['id']
         and result.get('jsonrpc') == '2.0' and set(result) == {'jsonrpc', 'id', 'result'},
         'invalid_or_refused_rpc')
    return result['result']


def archived(receipt):
    path = ROOT / 'cache-v10-launch-20261212/markets/identity-001/RPC_READONLY.jsonl'
    raw = path.read_bytes()
    receipt['capture_sha256'] = sha(raw)
    rows = [parse(line) for line in raw.splitlines()]

    def rpc(method, params):
        matches = [r for r in rows if r['request']['method'] == method and r['request']['params'] == params]
        need(len(matches) == 1 and matches[0]['http'] == 200, 'archived_query')
        return checked(matches[0]['request'], matches[0]['response'])

    return rpc


def word(v):
    need(isinstance(v, str) and re.fullmatch('0x[0-9a-f]{64}', v), 'word')
    return int(v, 16)


def anchor(header):
    need(word(header['hash']) and word(header['stateRoot']), 'empty_header')
    for k in ('number', 'timestamp'):
        need(re.fullmatch('0x[1-9a-f][0-9a-f]{0,15}', header[k]), 'quantity')
    return {k: header[k] for k in ('number', 'hash', 'timestamp', 'stateRoot')}


def observe(out, rpc, online):
    out['stage'] = 'identity'
    need(rpc('eth_chainId', []) == '0x1237', 'chain')
    genesis = rpc('eth_getBlockByNumber', ['0x0', False])
    need(genesis['hash'] == GENESIS and genesis['number'] == '0x0', 'genesis')
    head = anchor(rpc('eth_getBlockByNumber', ['latest', False]))
    if not online:
        recorded = parse((ROOT / 'evidence/v10-launch-20261212/MARKET_IDENTITY.json').read_bytes())
        need(head == anchor(recorded['anchor']) and recorded['canonical_rechecked'] is True, 'archive_scope')
    at = dict(blockHash=head['hash'], requireCanonical=True)
    out.update(anchor=head, runtimes={}, reads={})
    for role, address in ADDRESS.items():
        out['stage'] = role + '.runtime'
        out['runtimes'][role] = runtime(role, rpc('eth_getCode', [address, at]))
    for role, name, target in READS:
        out['stage'] = role + '.' + name
        call = dict(to=ADDRESS[role], data=digest((name + '()').encode())[:10], gas='0x7a120')
        value = word(rpc('eth_call', [call, at]))
        if name not in ('decimals', 'totalSupply'):
            need(0 < value < 2**160, 'address')
            value = f'0x{value:040x}'
            target = ADDRESS[target] if target else None
        need((target is None or value == target) and value, 'getter')
        out['reads'][out['stage']] = str(value)
    if online:
        out['zero_eip1967_slots'] = {}
        for role, address in ADDRESS.items():
            out['zero_eip1967_slots'][role] = []
            for tag in TAGS:
                out['stage'] = role + '.' + tag
                slot = hex(int(digest(('eip1967.proxy.' + tag).encode()), 16) - 1)
                need(word(rpc('eth_getStorageAt', [address, slot, at])) == 0, 'nonzero_proxy_slot')
                out['zero_eip1967_slots'][role].append(tag)
    out['stage'] = 'canonical'
    need(head == anchor(rpc('eth_getBlockByNumber', [head['number'], False])), 'changed_anchor')
    out.update(stage='completed', canonical_rechecked=True)


def source(role, address, fetch, inspect):
    path = '/server/v2/contract/4663/' + address + '?fields=runtimeBytecode,compilation,sources,abi'
    d = fetch('sourcify.dev', path)
    need(d['chainId'] == '4663' and d['address'].lower() == address and
         d['runtimeMatch'] in ('exact_match', 'match'), 'source_identity')
    rb = d['runtimeBytecode']
    onchain = payload(rb['onchainBytecode'])
    pin = digest(onchain)
    need(pin == PINS['EXPECTED_RUNTIME_HASHES'][role], 'source_wrong_runtime')
    compiled = bytearray(payload(rb['recompiledBytecode']))
    end = len(onchain) - int.from_bytes(onchain[-2:], 'big') - 2
    need(len(compiled) == len(onchain) and compiled[-2:] == onchain[-2:], 'compiled_shape')
    # Only fill compiler-listed PUSH32 zero placeholders, verify repeat values
    # and compare every other byte before Solidity's trailing metadata.
    seen = set()
    for ranges in (rb['immutableReferences'] or {}).values():
        values = set()
        for ref in ranges:
            i = ref['start']
            need(1 <= i <= end - 32 and ref['length'] == 32 and compiled[i-1] == 127
                 and not any(compiled[i:i+32]) and i not in seen, 'immutable_shape')
            seen.add(i)
            values.add(onchain[i:i+32])
            compiled[i:i+32] = onchain[i:i+32]
        need(len(values) == 1, 'immutable_repetition')
    need(compiled[:end] == onchain[:end], 'compiled_body')
    sources = d['sources']
    unit = d['compilation']['fullyQualifiedName']
    need(re.fullmatch(r'[A-Za-z0-9._/@:-]{1,250}', unit) and unit.split(':')[0] in sources, 'source_name')
    if inspect:
        print(unit)
        for name, entry in sources.items():
            if name == unit.split(':')[0] or name.endswith(('/ERC20Burnable.sol', '/ERC20.sol')):
                for line in entry['content'].splitlines():
                    if re.match(r'^\s*(function |contract |abstract contract |_[a-z]+\(|.*immutable )', line):
                        print(ascii(line.strip())[:140])
    index = {k: sha(v['content'].encode()) for k, v in sources.items()}
    return dict(address=address, runtime_keccak=pin, unit=unit,
                runtime_match=d['runtimeMatch'], creation_match=d['creationMatch'],
                compiler=d['compilation']['compilerVersion'], source_count=len(index),
                source_set_sha256=sha(json.dumps(index, sort_keys=True).encode()),
                source_sha256=index[unit.split(':')[0]], immutable_operands=len(seen),
                compiled_body_match_after_immutable_fill=True, metadata_equal=compiled[end:] == onchain[end:],
                independent_recompile=False)


def reason(exc):
    return str(exc) if isinstance(exc, Refused) else type(exc).__name__


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['archive', 'pinax', 'sourcify'], required=True)
    parser.add_argument('--record', action='store_true')
    parser.add_argument('--inspect', action='store_true', help='show public contract declarations locally')
    args = parser.parse_args()
    path = BASE / (args.mode.upper() + '.json')
    need(not args.record or not path.exists(), 'receipt_exists')
    out = dict(chain=4663, scope=args.mode, release_approved=False, canonical_rechecked=False,
               tool_sha256=sha(Path(__file__).read_bytes()))
    client = Public()
    if args.mode == 'sourcify':
        out['contracts'] = {}
        for role, address in ADDRESS.items():
            try:
                out['contracts'][role] = source(role, address, client.fetch, args.inspect)
            except (KeyError, OSError, TypeError, ValueError, http.client.HTTPException, Refused) as exc:
                out['contracts'][role] = dict(refused=reason(exc))
        out['stage'] = 'completed' if all('refused' not in x for x in out['contracts'].values()) else 'incomplete'
    else:
        try:
            online = args.mode == 'pinax'
            observe(out, client.rpc if online else archived(out), online)
        except (KeyError, OSError, TypeError, ValueError, http.client.HTTPException, Refused) as exc:
            out['refused'] = reason(exc)
    out['requests'] = client.requests
    if args.record:
        BASE.mkdir(exist_ok=True)
        with path.open('x', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(out, indent=2, sort_keys=True) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k not in ('runtimes', 'reads', 'zero_eip1967_slots')}))
    return 0 if out.get('stage') == 'completed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
