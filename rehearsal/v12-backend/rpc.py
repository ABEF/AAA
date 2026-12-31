"""Loopback, read-only synthetic V12 transport for the isolated wallet rehearsal.

The ABI replies and constructor emulation are controlled fixtures. No EVM,
deployment, chain provider, key, signer or runtime acceptance is implied.
"""
from collections import Counter, deque
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
import unittest

from tests_python.test_earnings import native_put
from tests_python.test_exact_lp_profile7 import Fresh7API
from tests_python.test_frontend_api import addr, words
from tests_python.test_wallet_aggregate_v2 import query
from tests_python.test_wallet_summary_all import WrappedSummaryRPC
from tests_python.v12_wallet_fixture import bind_v12, put_artwork
from zzz_ops.abi import keccak256


LP_USD_18 = 2_500 * 10**18
MAX_REQUEST = 64 * 1024


def _population(base, distinct):
    inner, c, q = base.rpc, base.c, base.q
    c.update(fees=addr(40), membership=addr(41))

    def put(target, signature, args, values):
        native_put(inner, target, signature, args, values)

    bind_v12(base.config, c, put, inner.codes)
    base.config.update(wallet_read_batch=1, wallet_summary_batch=1, wallet_rpc_batch=1,
                       wallet_proof_batch=1, wallet_royalty_batch=1, wallet_binding_batch=1,
                       wallet_transport_batch=1)
    # Freeze both physical legs before the financial-history fixture layers
    # its currency/claim replies on the same plain getter dictionary.
    q.secondary, q.secondary_count, q.summed = 124, 1, (130, 240)
    physical = inner.responses
    inner.responses = dict(physical)
    for key in physical.selected:
        inner.responses[key] = physical[key]
    put(c['royalties'], 'mintEndRevision()', (), (1,))
    owners = {}
    for ordinal in range(1, 1001):
        payload = bytes.fromhex(words(31337, c['vault'], ordinal)[2:])
        identifier = int.from_bytes(keccak256(payload), 'big')
        owner = addr(30 + ((ordinal - 1) % 4 if distinct else 0))
        owners[identifier] = owner
        put_artwork(c, put, ordinal, identifier)
        for role, name, values in (
                ('nft', 'ownerOf', (owner,)), ('nft', 'currentLPValue', (1, LP_USD_18)),
                ('vault', 'nftStatus', (1,)), ('vault', 'contributionUSD', (100 * 10**18,)),
                ('principal_exit', 'principalOf', (0, 0, 0, 0))):
            put(c[role], name + '(uint256)', (identifier,), values)
    if len(owners) != 1000:
        raise ValueError('Synthetic mint population is not unique')
    for owner, count in Counter(owners.values()).items():
        put(c['nft'], 'balanceOf(address)', (owner,), (count,))
    return owners


class _Batches(WrappedSummaryRPC):
    """Reuse the independent record encoder, without retaining raw call logs."""
    def __init__(self, values, roles):
        super().__init__(None, roles)
        self.values = values
        self.creation_summary = super().summary_creation()
        path = Path(__file__).resolve().parents[2]/'frontend_api/read_batch/WalletRoyaltyBatch.json'
        self.royalty_code = json.loads(path.read_bytes())['creation_bytecode']
        self.binding_code = json.loads(path.with_name('WalletBindingBatch.json').read_bytes())['creation_bytecode']
        self.binding_calls = 0
        if not self.royalty_code.startswith('0x') or not bytes.fromhex(self.royalty_code[2:]):
            raise ValueError('Missing royalty constructor')
        self.royalty_modes = Counter()
        self.royalty_rows = Counter()
        self.batch_sizes = deque(maxlen=1)
        self.summary_sizes = deque(maxlen=1)

    def summary_creation(self):
        return self.creation_summary

    def scalar(self, target, data):
        return self.values[target, data]

    def bindings(self, tx):
        """Decode against the frozen selector map without importing the reader."""
        roles = ('access nft vault rewards royalties claim_router rewards_canonical seadrop_mint '
                 'principal_exit pools strategy liquidity budget portfolio_policy rebalance_confirmation '
                 'balancing_router lp_balance_math lp_position_executor protocol_policy state_view '
                 'position_manager vault_canonical handoff').split()
        targets = [self.roles[role] for role in roles]
        args = bytes.fromhex(tx['data'][len(self.binding_code):])
        plan = args[800:1645]
        if (len(args) != 1664 or args[1645:] != bytes(19) or
                args[:800] != b''.join(int(a,16).to_bytes(32,'big') for a in targets) +
                (768).to_bytes(32,'big') + (845).to_bytes(32,'big') or
                keccak256(plan).hex() != '5ecacde904475a74690d167e0ce1d83237a89dd390922cb101bd8d2a7e0d107a'):
            raise ValueError('Unexpected binding arguments')
        cursor = 0
        words_out = []
        for i in range(105):
            target = targets[plan[cursor]]
            end = cursor + (5 if i < 95 else 37)
            raw = self.scalar(target, '0x'+plan[cursor+1:end].hex())
            if len(raw) != 66 or not raw.startswith('0x'):
                raise ValueError('Unrecognized binding reply')
            words_out.append(raw[2:])
            cursor = end
        self.binding_calls += 1
        header = keccak256(b'PoPL.WalletBindingBatch.v1') + self.chain.to_bytes(32, 'big') + keccak256(args)
        return '0x'+header.hex()+f'{105:064x}'+''.join(words_out)

    def constructor(self, tx):
        data = tx['data']
        if data.startswith(self.binding_code):
            return self.bindings(tx)
        if not data.startswith(self.royalty_code):
            return super().constructor(tx)
        if (set(tx) != {'from', 'gas', 'value', 'data'} or tx['from'] != addr(0)
                or tx['gas'] != hex(24_000_000) or tx['value'] != '0x0'):
            raise ValueError('Changed royalty constructor envelope')
        # Decode the exact ABI independently. The fixture has a fixed, full
        # ledger and must not accept subsets, duplicate or reordered entries.
        encoded = data[len(self.royalty_code):]
        args = bytes.fromhex(encoded)
        if not 160 <= len(args) <= 160+65*32 or len(args) % 32 or encoded != args.hex():
            raise ValueError('Changed royalty constructor encoding')
        ledger, mode, count, offset, length, *currencies = (
            int.from_bytes(args[i:i+32], 'big') for i in range(0, len(args), 32))
        target = self.roles['royalties']
        if (ledger != int(target, 16) or mode not in (0, 1, 2) or offset != 128
                or not 1 <= count <= 65 or length != (count if mode else 0) or len(currencies) != length
                or self.scalar(target, query('assetCount()')) != words(count)):
            raise ValueError('Changed royalty constructor selection')

        def one(signature, arg):
            raw = self.scalar(target, query(signature, arg))
            value = int(raw, 16)
            if len(raw) != 66 or raw != words(value):
                raise ValueError('Malformed royalty fixture word')
            return value

        assets = [one('assets(uint256)', i) for i in range(count)]
        if assets[0] or len(set(assets)) != count or max(assets) >= 1 << 160 or (mode and currencies != assets):
            raise ValueError('Changed royalty ledger order')
        if mode == 0:
            rows = assets
        else:
            count_getter = 'eligibleCount(address)' if mode == 1 else 'effectiveEligibleCount(address)'
            rows = [one(signature, asset) for asset in currencies
                    for signature in ('allocationCursor(address)', count_getter, 'eligibleWeight(address)')]
        self.royalty_modes[mode] += 1
        self.royalty_rows[mode] += len(rows)
        header = keccak256(b'PoPL.WalletRoyaltyBatch.v1') + self.chain.to_bytes(32, 'big') + keccak256(args)
        return '0x' + header.hex() + words(len(rows), *rows)[2:]


class _Pinned:
    def __init__(self, history, inner, c):
        self.history, self.codes, self.nft = history, inner.codes, c['nft']
        self.hash = history.hash
        self.safe = 98
        self.states = {self.hash(21): _Batches(inner.responses.copy(), c)}

    def header(self, number):
        if not 9 <= number <= self.safe:
            raise ValueError('Unserved fixture header')
        return dict(number=hex(number), hash=self.hash(number), parentHash=self.hash(number-1),
                    timestamp=hex(self.history.timestamp(number)))

    def call(self, method, params=None):
        if method not in ('eth_chainId', 'eth_blockNumber', 'eth_getBlockByNumber', 'eth_call', 'eth_getCode'):
            raise ValueError('Unsupported fixture RPC method')
        if method == 'eth_chainId' and not params:
            return 31337
        if method == 'eth_blockNumber' and not params:
            return hex(self.safe + 11)
        if method == 'eth_getBlockByNumber' and len(params) == 2 and params[1] is False:
            return self.header(int(params[0], 16))
        if method not in ('eth_call', 'eth_getCode') or len(params) != 2:
            raise ValueError('Unexpected fixture parameters')
        req, block = params
        if (type(block) is not dict or set(block) != {'blockHash', 'requireCanonical'}
                or block['requireCanonical'] is not True):
            raise ValueError('Expected a pinned canonical block')
        digest = block['blockHash']
        if method == 'eth_getCode':
            if req == self.nft and digest in (self.hash(9), self.hash(10)):
                return '0x' if digest == self.hash(9) else self.codes[req]
            if digest not in self.states:
                raise ValueError('Unexpected runtime block')
            return self.codes[req]
        batch = self.states[digest]
        if 'to' not in req:
            return batch.constructor(req)
        if set(req) != {'to', 'data'}:
            raise ValueError('Unexpected read envelope')
        return batch.scalar(req['to'], req['data'])


class _Server(ThreadingHTTPServer):
    # A persistent idle socket must not stall the other workers. Allow
    # bounded teardown overlap, then join all handlers on server_close.
    daemon_threads = False
    block_on_close = True
    request_queue_size = 16

    def __init__(self, *args):
        self.slots = threading.BoundedSemaphore(16)
        super().__init__(*args)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.lab.error('HandlerLimit')
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        self.lab.error('UnexpectedSocketFailure')

    def get_request(self):
        sock, client = super().get_request()
        sock.settimeout(3)
        return sock, client


def _unique(rows):
    result = dict(rows)
    if len(result) != len(rows):
        raise ValueError('Duplicate fixture RPC field')
    return result


def _requests(payload, safe=99):
    batch = type(payload) is list
    requests = payload if batch else [payload]
    if not 1 <= len(requests) <= 16:
        raise ValueError('Unexpected fixture batch size')
    seen = set()
    for row in requests:
        if (type(row) is not dict or set(row) != {'jsonrpc', 'id', 'method', 'params'}
                or row['jsonrpc'] != '2.0' or type(row['method']) is not str
                or type(row['params']) is not list or type(row['id']) is not int
                or row['id'] <= 0 or row['id'] in seen):
            raise ValueError('Invalid fixture RPC request')
        seen.add(row['id'])
    if batch:
        if requests[0]['method'] == 'eth_chainId':
            if any(row['method'] != 'eth_chainId' or row['params'] for row in requests):
                raise ValueError('Invalid fixture chain checks')
        elif requests[0]['method'] == 'eth_getBlockByNumber':
            if len(requests) != 2 or any(
                    r['method'] != 'eth_getBlockByNumber' or len(r['params']) != 2 or
                    r['params'][1] is not False or r['params'][0] not in ('0xa',*(hex(i) for i in range(99,min(110,safe)+1)))
                    for r in requests):
                raise ValueError('Unexpected live anchor pair')
        elif (requests[0]['method'] == 'eth_call' and type(requests[0]['params'][0]) is dict
              and 'to' not in requests[0]['params'][0]):
            # _Batches.constructor independently decodes the reviewed creation and arguments.
            if not 1 <= len(requests) <= 6:
                raise ValueError('Unexpected helper count')
            for row in requests:
                tx, at = row['params']
                if (row['method'] != 'eth_call' or at != requests[0]['params'][1] or type(tx) is not dict
                        or set(tx) != {'from', 'gas', 'value', 'data'} or tx['from'] != '0x'+'0'*40
                        or tx['gas'] != hex(24_000_000) or tx['value'] != '0x0'):
                    raise ValueError('Unexpected grouped wallet helper')
        else:
            for row in requests:
                method, params = row['method'], row['params']
                if (method not in ('eth_call', 'eth_getCode') or len(params) != 2
                        or params[1] != requests[0]['params'][1]
                        or (method == 'eth_call' and
                            (type(params[0]) is not dict or set(params[0]) != {'to', 'data'}))
                        or (method == 'eth_getCode' and type(params[0]) is not str)):
                    raise ValueError('Expected only same-block static reads')
    return requests


class _ReadOnly(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    disable_nagle_algorithm = True

    def setup(self):
        super().setup()
        self.preflight = None
        lab = self.server.lab
        with lab.lock:
            lab.connections += 1
            self.sequence = lab.connections

    def log_message(self, *args):
        pass

    def do_POST(self):
        lab = self.server.lab
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if (self.path != '/' or not 1 <= size <= MAX_REQUEST or self.headers.get('Transfer-Encoding')
                    or self.headers.get_all('Content-Length') != [str(size)]):
                raise ValueError('Invalid fixture RPC transport')
            payload = json.loads(self.rfile.read(size), object_pairs_hook=_unique)
            batch = type(payload) is list
            requests = _requests(payload,lab.rpc.safe)
            chain = requests[0]['method'] == 'eth_chainId'
            shape = (batch, len(requests))
            if not chain and self.preflight != shape:
                raise ValueError('Missing same-socket chain check')
            self.preflight = None
            # Delay outside the ledger lock so independent sockets can
            # overlap. The interrupted POST counts on the wire but does not
            # reach the ledger. Its replacement needs a new chain check.
            with lab.lock:
                lab.posts += 1
                lab.batches += int(batch)
                lab.single_chain += int(chain and not batch)
                spike = lab.distinct and lab.posts % 64 == 0
                delay_ms = 12 if spike else lab.base_ms
                lab.spikes += int(spike)
                lab.planned_ms += delay_ms
                lab.inflight += 1
                lab.peak = max(lab.peak, lab.inflight)
                interrupt = lab.distinct and not lab.dropped and chain and shape == (True, 1)
                if interrupt:
                    lab.dropped = self.sequence
            try:
                time.sleep(delay_ms / 1000)
                if interrupt:
                    self.close_connection = True
                    return
                with lab.lock:
                    data = self.answer(lab, requests, batch)
                    if chain:
                        self.preflight = shape
                    else:
                        lab.guarded += 1
            finally:
                with lab.lock:
                    lab.inflight -= 1
        except Exception as exc:
            lab.error(type(exc).__name__)
            self.send_error(400, 'Unsupported fixture request')
            return
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    @staticmethod
    def answer(lab, requests, batch):
        if batch and requests[0]['method'] == 'eth_call' and 'to' not in requests[0]['params'][0]:
            for row in requests:
                program = row['params'][0]['data']
                binding = lab.rpc.states[lab.rpc.hash(99)].binding_code
                if program.startswith(binding) != (len(requests) == 1):
                    raise ValueError('Wrong binding group')
            lab.helper_groups[len(requests)] += 1
        if batch and requests[0]['method'] == 'eth_getBlockByNumber':
            lab.anchor_pairs[tuple(r['params'][0] for r in requests)] += 1
        answers = []
        # Deliberately reverse replies. The client must join by RPC ID.
        for request in reversed(requests):
            method = request['method']
            result = lab.rpc.call(method, request['params'])
            answers.append(dict(jsonrpc='2.0', id=request['id'],
                                result=hex(result) if method == 'eth_chainId' else result))
        data = json.dumps(answers if batch else answers[0]).encode()
        if len(data) > MAX_REQUEST:
            raise ValueError('Unexpected fixture RPC response size')
        lab.calls.update(row['method'] for row in requests)
        return data


class _Lab:
    clock = staticmethod(time.time)

    def __init__(self, root, distinct, base, url):
        from history import build
        self.config, self.c, self.inner = base.config, base.c, base.rpc
        self.url = url
        self.config['rpc_urls'] = [url]
        self.owners = _population(base, distinct)
        self.epoch = self.inner.epoch = int(time.time()) - 98 * 1200 - 2
        self.history = build(root, self.inner, self.config, self.c, self.owners)
        self.rpc = _Pinned(self.history, self.inner, self.c)
        self.calls = Counter()
        self.helper_groups = Counter()
        self.anchor_pairs = Counter()
        self.posts = self.batches = self.single_chain = 0
        self.lock = threading.Lock()
        self.distinct = distinct
        self.base_ms = 2 if distinct else 5
        self.connections = self.peak = self.inflight = self.guarded = 0
        self.dropped = self.planned_ms = self.spikes = 0
        self.errors = []

    def error(self, label):
        with self.lock:
            if len(self.errors) < 8:
                self.errors.append(label)

    def finalize(self):
        """Append a fresh 99 after offline construction at 21. Never retime an existing block."""
        if self.rpc.safe != 98:
            raise ValueError('Fixture is already finalized')
        self.history.install(99)
        self.history.finalize(int(time.time()))
        self.rpc.states[self.rpc.hash(99)] = _Batches(self.inner.responses, self.c)
        self.rpc.safe = 99


@contextmanager
def serve(root: Path, distinct=False):
    """Run one private HTTP listener and clean only its own fixture resources."""
    case = unittest.TestCase()
    try:
        with _Server(('127.0.0.1', 0), _ReadOnly) as server:
            lab = server.lab = _Lab(root, distinct, Fresh7API(case),
                                    f'http://127.0.0.1:{server.server_port}')
            thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .05}, daemon=True)
            thread.start()
            try:
                yield lab
            finally:
                server.shutdown()
                thread.join(5)
                if thread.is_alive():
                    raise RuntimeError('Synthetic RPC listener did not stop')
    finally:
        case.doCleanups()
