"""Reconstruct the archived local Q03 workload for changed LP code only.

No user endpoint, key, contract creation or seal. Load the exact retained
166-active snapshot into a new owned process. Replay only the pinned local
successful fixture inputs needed to reach the original 999-active state.
"""
import argparse
import ctypes
import hashlib
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bindings import BUILD, need, sha
from zzz_ops.abi import keccak256

ANVIL = 'd438383b871c726407ecc5829279bea44ceac63a712be9e010813ca0a15434b6'
SNAP = '0307d9b0693bb3429255696ad5827638db32139cfe0dfc3b9be81b9c9d294939'
PLAN = 'ab41ea5f6f9668d493f1071c24fe6fefcbbd75fd7838c2718b532fbeaf891972'
CONTEXT = '5ebcb098407e6a13f7738a843aa8badf21cf3952011ccb40e30fa5905debe6b0'
PINSET = '6220a1286749e5f4a811c47c883df1014f508119a66d9f77b67385b1850ea3e2'
GENESIS = '0x2d37e254252afbf9badf000b9b4f5cfca547f54fe8e921a288ddc1615d677fdd'
BEGIN = '0xd7aac5a30389f4c18da8fed7ef0f2b22f261b3b84ab2f71bb1365463979992b4'
END = '0x76a358ee9b23dd9403eb29f983eb72475a3b29030e31d89f70a1063e3f9ca217'
CAP = 32_000_000
ADDR = '127.0.0.1'
READS = {'eth_getBlockByNumber', 'eth_chainId', 'eth_getTransactionCount', 'eth_getTransactionReceipt',
         'eth_getCode', 'eth_getBalance', 'eth_call', 'eth_estimateGas', 'debug_traceCall'}
SETUP = {'anvil_impersonateAccount', 'evm_setNextBlockTimestamp', 'evm_mine', 'eth_sendTransaction'}


def number(n):
    return int(n, 16)


def checked(path, expected):
    with path.open('rb') as f:
        need(hashlib.file_digest(f, 'sha256').hexdigest() == expected, 'Fixture/tool digest: ' + path.name)


def load(path, expected):
    data = path.read_bytes()
    need(sha(data) == expected, 'Unreviewed source: ' + path.name)
    return json.loads(data)


def record(path, value):
    with path.open('x', encoding='ascii', newline='\n') as f:
        f.write(json.dumps(value, sort_keys=True, indent=2)+'\n')
        f.flush()
        os.fsync(f.fileno())


def listener(port, pid):
    # IPv4 table, listening sockets only. Refuse an occupied or foreign listener.
    size = ctypes.c_ulong(0)
    get = ctypes.windll.iphlpapi.GetExtendedTcpTable
    need(get(None, ctypes.byref(size), False, 2, 3, 0) == 122 and size.value <= 4 << 20, 'TCP table')
    buf = ctypes.create_string_buffer(size.value)
    if get(buf, ctypes.byref(size), False, 2, 3, 0) != 0:
        return False
    count, = struct.unpack_from('<I', buf)
    for i in range(count):
        _, ip, target, _, _, owner = struct.unpack_from('<6I', buf, 4+i*24)
        if socket.ntohs(target & 65535) == port and ip == 0x0100007f and owner == pid:
            return True
    return False


class RPCError(Exception):
    pass


class Local:
    def __init__(self, binary, snapshot, folder, timestamp, *, reconstruct=False):
        self.binary, self.snapshot, self.folder = binary, snapshot, folder
        self.timestamp = timestamp
        self.reconstruct = reconstruct
        self.calls = 0

    def __enter__(self):
        checked(self.binary, ANVIL)
        self.folder.mkdir(exist_ok=False)
        with socket.socket() as reserve:
            reserve.bind((ADDR, 0))
            self.port = reserve.getsockname()[1]
        args = [str(self.binary), '--load-state', str(self.snapshot), '--timestamp', str(self.timestamp),
                '--host', ADDR, '--port', str(self.port), '--accounts', '0', '--silent', '--gas-limit',
                str(CAP), '--chain-id', '4663', '--hardfork', 'cancun']
        if self.reconstruct:
            args += ['--dump-state', str(self.folder/'private.json'), '--state-interval', '30']
        self.child = subprocess.Popen(args, cwd=self.folder, env=BUILD['execution_environment'](self.binary),
                                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
        self.conn = HTTPConnection(ADDR, self.port, timeout=45)
        try:
            self.deadline = time.monotonic()+660
            until = time.monotonic()+75
            while not listener(self.port, self.child.pid):
                need(self.child.poll() is None and time.monotonic() < until, 'Owned listener did not start')
                time.sleep(.15)
            self.identity()
            return self
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self, *exc):
        self.conn.close()
        if self.child.poll() is None:
            self.child.terminate()
            self.child.wait(timeout=15)

    def call(self, method, *params):
        self.calls += 1
        need(method in READS or (self.reconstruct and method in SETUP), 'Unsupported method')
        need(self.child.poll() is None and time.monotonic() < self.deadline and self.calls <= 13000,
             'Owned process, duration or request bound')
        if self.conn.sock is None:
            need(listener(self.port, self.child.pid), 'Lost listener ownership')
            self.conn.connect()
            need(listener(self.port, self.child.pid), 'Listener changed')
        if method in SETUP:
            need(listener(self.port, self.child.pid), 'Lost isolated process')
        raw = json.dumps(dict(jsonrpc='2.0', id=self.calls, method=method, params=params))
        need(len(raw) < 512*1024, 'Request size')
        self.conn.request('POST', '/', raw, {'Content-Type':'application/json'})
        resp = self.conn.getresponse()
        data = resp.read((8 << 20)+1)
        need(resp.status == 200 and len(data) <= 8 << 20, 'Response bounds')
        obj = json.loads(data)
        need(obj['id'] == self.calls and obj['jsonrpc'] == '2.0', 'Response identity')
        if 'error' in obj:
            raise RPCError(method, obj['error'].get('code'))
        return obj['result']

    def head(self):
        return self.call('eth_getBlockByNumber', 'latest', False)

    def identity(self):
        need(number(self.call('eth_chainId')) == 4663 and
             self.call('eth_getBlockByNumber', '0x0', False)['hash'] == GENESIS and
             number(self.head()['gasLimit']) == CAP, 'Local genesis or limits')


def logs(rows):
    return [(x['address'].lower(), tuple(x['topics']), x['data']) for x in rows]


def verify_code(local, ctx):
    actual = {}
    for key, role in {'core':'pool_manager','positions':'position_manager','state':'state_view',
                      'zzz':'zzz','permit2':'permit2'}.items():
        target = ctx['contracts'][role]
        code = bytes.fromhex(local.call('eth_getCode',target,'latest')[2:])
        digest = '0x'+keccak256(code).hex()
        ref = load(HERE.parents[1]/'evidence/v10-launch-20261212/MARKET_IDENTITY.json',PINSET)['runtimes'][key]
        need(code and digest == ctx['runtime_pins'][role] == ref['runtime_keccak']
             and target == ref['address'], 'External code identity: '+role)
        actual[role] = digest
    return actual


def reconstruct(cache, scratch, anvil):
    path = cache/'reconstruction-001/EXACT_CLI_SNAPSHOT.json'
    checked(path, SNAP)
    plan = load(cache/'RECONSTRUCTION_PLAN_PRIVATE.json', PLAN)
    ctx = load(cache/'population-002/CONTINUATION_CONTEXT.json', CONTEXT)
    actions = plan['actions']
    rows = [a['row'] for a in actions if a['kind']=='transaction']
    senders = sorted(set(r['submitted']['from'] for r in rows))
    need(len(actions)==988 and len(rows)==986 and len(senders)==2, 'Pinned prerequisites')
    for row in rows:
        tx = row['submitted']
        need(tx['to'] and tx['to']==row['transaction']['to'] and tx['data']==row['transaction']['input']
             and tx['gas']==row['transaction']['gas'] and number(tx['gas'])<=CAP
             and tx['nonce']==row['transaction']['nonce'] and number(row['receipt']['status'])==1,
             'Only exact successful non-creation envelopes')
    with Local(anvil, path, scratch, 1796257966, reconstruct=True) as local:
        need(local.head()['hash']==BEGIN, 'Starting fixture identity')
        native = verify_code(local, ctx)
        for sender in senders:
            need(local.call('eth_getCode',sender,'latest')=='0x', 'Fixture account')
            local.call('anvil_impersonateAccount',sender)
        record(scratch/'replay-intent.json',dict(plan_sha256=PLAN, prerequisite_transactions=986,
               never_resend=True, new_local_pid=local.child.pid))
        matched = sent = 0
        with (scratch/'local-receipts.jsonl').open('x') as out:
            for a in actions:
                h = local.head()
                need(number(h['number'])+1==a['number'] and a['timestamp']>=number(h['timestamp']), 'Sequence')
                local.call('evm_setNextBlockTimestamp',a['timestamp'])
                if a['kind']=='empty':
                    local.call('evm_mine')
                    continue
                row = a['row']
                tx = row['submitted']
                need(local.call('eth_getTransactionCount',tx['from'],'latest')==tx['nonce'], 'Nonce')
                out.write(json.dumps(dict(intent=a['number'], plan=PLAN))+'\n')
                out.flush()
                txid = local.call('eth_sendTransaction',tx)
                for _ in range(60):
                    receipt = local.call('eth_getTransactionReceipt',txid)
                    if receipt:
                        break
                    time.sleep(.05)
                need(receipt and receipt['transactionHash']==txid and number(receipt['status'])==1
                     and receipt['gasUsed']==row['receipt']['gasUsed']
                     and logs(receipt['logs'])==logs(row['receipt']['logs']), 'Receipt, gas or log mismatch')
                h = local.head()
                need(number(h['number'])==a['number'] and number(h['timestamp'])==a['timestamp']
                     and h['transactions']==[txid], 'Header')
                before = plan['known_headers'].get(str(a['number']))
                if before:
                    need(h['stateRoot']==before['stateRoot'], 'Intermediate state root')
                    matched += 1
                sent += 1
                out.write(json.dumps(dict(number=a['number'], receipt=txid, state_root=h['stateRoot']))+'\n')
                out.flush()
                if sent % 200 == 0:
                    print('Verified prerequisite receipts',sent,flush=True)
        local.identity()
        end = local.head()
        need(end['stateRoot']==END and end['number']=='0x5e7' and native==verify_code(local,ctx), 'Final state')
        # CLI snapshot only, without widening the RPC response cap.
        print('Reconstructed 999 active, waiting for private CLI snapshot',flush=True)
        start = time.time()
        private = scratch/'private.json'
        while time.time()-start < 65:
            if private.exists() and private.stat().st_mtime > start+1:
                size = private.stat().st_size
                time.sleep(1)
                if private.stat().st_size == size and size > 1_000_000:
                    break
            time.sleep(.5)
        else:
            raise ValueError('New CLI snapshot unavailable')
        checked(path, SNAP)
        need(local.head()==end, 'Changed after capture')
        with private.open('rb') as f:
            digest = hashlib.file_digest(f,'sha256').hexdigest()
        record(scratch/'summary.json',dict(snapshot_sha256=digest, height=number(end['number']),
               timestamp=number(end['timestamp']), state_root=END, original_snapshot_sha256=SNAP,
               prerequisite_plan_sha256=PLAN, checked_intermediate_roots=matched, receipts=sent,
               dependencies=native, public_transactions=0, deployment=False, sealing=False,
               baseline='activation-bitmap-20261202'))
    print('Prerequisites complete, isolated process stopped.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('anvil','cache','scratch'):
        cli.add_argument('--'+key,type=Path,required=True)
    opt = cli.parse_args()
    reconstruct(opt.cache.resolve(),opt.scratch.resolve(),opt.anvil.resolve())
