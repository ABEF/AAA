"""Count real HTTPS connections for the private Ubuntu entry lab. Synthetic RPC only."""
from collections import Counter, defaultdict
from contextlib import contextmanager
import os
from pathlib import Path
import ssl
import subprocess
import tempfile
import threading
import time

from run import require
import supervised_reads


# Pinax, Robinhood 149777138. Microseconds from the isolated, paced
# controls in ENTRY_ROBINHOOD.json. Use the higher cold observation and
# the largest warm observation per method. Charge partial groups at 16.
# No live responses, operator inputs or credentials reach this fixture.
WIRE_US = {
    'cold': 438441, 'eth_chainId': 109392, 'eth_chainId_batch': 106217,
    'eth_getBlockByNumber': 106459, 'eth_blockNumber': 104547, 'eth_getBlockByHash': 105368,
    'eth_getCode': 108071, 'eth_getCode_batch': 535334,
    'eth_call': 109011, 'eth_call_batch': 112254, 'debug_traceCall': 106597,
    'eth_estimateGas': 107614, 'eth_gasPrice': 104470, 'eth_getBalance': 107342,
}


def wire_cost(names, first):
    require(1 <= len(names) <= 16, 'window')
    if first:
        require(set(names) == {'eth_chainId'}, 'first preflight')
    # Only the companion wallet reader groups deployment + view headers.
    # No public paired-header time was measured. Charge two scalar reads.
    if tuple(names) == ('eth_getBlockByNumber',)*2:
        return 2 * WIRE_US['eth_getBlockByNumber']
    suffix = '_batch' if len(names) > 1 else ''
    warm = max(WIRE_US[name+suffix] for name in names)
    return max(warm,WIRE_US['cold']) if first else warm


# New Ubuntu-only measurements at canonical Robinhood block 149835926.
# Charge at least the previous scalar timing, even on a faster observation.
BINDING_US = {105: 114769, 125: 134040, 71: 107820}


def binding_extra(count):
    return max(0, BINDING_US[count] - WIRE_US['eth_call'])


def binding_rows(rows):
    if len(rows) == 1 and rows[0]['method'] == 'eth_call':
        from entry_proof import decode, program
        tx = rows[0]['params'][0]
        if 'to' not in tx and tx['data'].startswith((program('Binding'), program('Entry'))):
            getters, _ = decode(tx)
            return len(getters)
    return None


def summarize(traffic, events, allowance, timed, proofs=None):
    # The fixture handles each TCP connection in its own thread. The four
    # previews each estimate once. Wallet reads never request an estimate.
    entries = []
    wallet_header_pairs = 0
    for owner, posts in traffic.items():
        counts = Counter(name for names in posts for name in names)
        pairs = sum(p == ('eth_getBlockByNumber',)*2 for p in posts)
        if not counts['eth_estimateGas']:
            wallet_header_pairs += pairs
            continue
        require(not pairs, 'unexpected grouped entry headers')
        require(counts['eth_estimateGas'] == counts['eth_gasPrice'] == counts['eth_getBalance'] == 1
                and counts['debug_traceCall'] in (0, 2), 'connection shared or missing work')
        for i, names in enumerate(posts):
            if names[0] != 'eth_chainId':
                require(i > 0 and posts[i-1] == ('eth_chainId',)*len(names), 'missing chain preflight')
        row = dict(posts=len(posts), methods=sum(counts.values()), traces=counts['debug_traceCall'])
        if timed:
            require(all(len(set(p)) == 1 for p in posts), 'mixed entry group')
            row['delay_us'] = sum(wire_cost(p,i==0) for i,p in enumerate(posts))
            if proofs is not None:
                counts_seen = proofs.get(owner, [])
                require(counts_seen == [105,125,71], 'missing or reordered preview proof')
                row['proof_rows'] = counts_seen
                row['delay_us'] += sum(map(binding_extra, counts_seen))
            row['groups'] = dict(Counter(p[0]+('_batch' if len(p)>1 else '') for p in posts))
            row['code_widths'] = [len(p) for p in posts if p[0]=='eth_getCode']
        entries.append(row)
    require(len(entries) == 4 and sum(map(len, traffic.values())) == len(events), 'session count')
    require(sum(s['traces'] for s in entries) == (8 if allowance else 4), 'trace count')
    # The grouped eligibility and contribution workers require these exact pairs. A reconnect
    # would move part of a preview's requests off its estimating socket.
    expected = [(80, 430), (80, 432)]
    expected += [(80, 432), (80, 434)] if allowance else [(78, 430), (78, 432)]
    require(sorted((v['posts'],v['methods']) for v in entries) == sorted(expected), 'wire counts')
    return dict(preview_connections=len(entries), preview_posts=sum(v['posts'] for v in entries),
                wallet_header_pairs=wallet_header_pairs,
                preview_methods=sum(v['methods'] for v in entries),
                connections_including_reads=len(traffic), entries=sorted(entries,key=lambda r:(r['posts'],r['traces'])))


@contextmanager
def endpoint(rpc, events, *, timed=False):
    require(os.geteuid() != 0 and set(os.listdir('/sys/class/net')) == {'lo'}, 'private lab only')
    with _loopback(rpc, events, timed, '/usr/bin/openssl', bindings=timed) as url:
        yield url


@contextmanager
def _loopback(rpc, events, timed, openssl, *, bindings=False):
    traffic = defaultdict(list)
    proofs = defaultdict(list) if bindings else None

    class Ledger(supervised_reads._Fixture):
        def answer(self, payload):
            data = super().answer(payload)
            rows = payload if type(payload) is list else [payload]
            names = tuple(r['method'] for r in rows)
            count = binding_rows(rows) if bindings else None
            owner = threading.current_thread()
            with self.lock:
                if count is not None:
                    proofs[owner].append(count)
                posts = traffic[owner]
                first = not posts
                posts.append(names)
            # Wait outside the shared ledger lock. Local setup, actual TLS
            # and worker execution count in addition to the modelled delay.
            delay_us = (wire_cost(names,first) if timed else
                        468000 if len(names)==16 and names[0]=='eth_getCode' else 102000)
            if count is not None:
                delay_us += binding_extra(count)
            before = time.perf_counter_ns()
            time.sleep(delay_us / 1_000_000)
            require(time.perf_counter_ns()-before >= delay_us*1000, 'short delay')
            return data

    with tempfile.TemporaryDirectory() as tmp:
        cert, key = Path(tmp)/'cert.pem', Path(tmp)/'tls.pem'
        # Ephemeral test certificate only. No system trust-store change.
        subprocess.run([openssl,'req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
                        '-nodes','-days','1','-subj','/CN=localhost','-addext','subjectAltName=IP:127.0.0.1',
                        '-keyout',str(key),'-out',str(cert)], stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5,check=True)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(cert, key)
        key.unlink()
        ledger = Ledger(rpc, events)
        with supervised_reads._wire._Server(('127.0.0.1',0),supervised_reads._Handler) as server:
            server.lab = ledger
            server.socket = context.wrap_socket(server.socket,server_side=True)
            thread = threading.Thread(target=server.serve_forever,args=(0.05,))
            thread.start()
            old = os.environ.get('SSL_CERT_FILE')
            try:
                os.environ['SSL_CERT_FILE'] = str(cert)
                yield f'https://127.0.0.1:{server.server_port}'
            finally:
                if old is None:
                    os.environ.pop('SSL_CERT_FILE',None)
                else:
                    os.environ['SSL_CERT_FILE'] = old
                server.shutdown()
                thread.join()
        require(not ledger.failed.is_set(), 'HTTPS fixture error')
        rpc.tls_report = summarize(traffic, events, rpc.amount, timed, proofs)
