"""Fork independent read-only scenarios from the reviewed local account projection."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'v12-guard-graph'))
from audit import screen, rights, walk, need, project, data, record, number, accounting
from measure import digest, selector
from seed import hx

GAS = 'f08a833c53bd536027940b44a51eb7c2636712887ac4c9051821d1e53a74b679'
GAS_FILE = HERE.parents[1] / 'evidence/v12-guard-graph-20261213/GAS.json'
WORDS = accounting._words


def hash_rows(rows):
    return hashlib.sha256(screen.canonical(rows)).hexdigest()


def address(n):
    need(0 < n < 2**160, 'Invalid address')
    return f'0x{n:040x}'


class Scenario:
    """Only estimate/call/trace on a PID-checked Anvil child. No submission method."""
    def __init__(self, node, ctx, info, accounts, folder):
        self.node = node
        self.ctx = ctx
        self.a = ctx['contracts']
        self.ids = ctx['ids']
        self.accounts = accounts
        self.folder = folder
        self.gov, self.bucket, _ = screen.verify(node, ctx, info)
        self.head = node.head()
        gas = screen.load(GAS_FILE, GAS)
        need(self.head['hash'] == gas['anchor'] and self.head['stateRoot'] == gas['reloaded_root'],
             'Different graph anchor')
        self.other = ctx['extra']['entrant']
        self.legs = (0, number(self.a['zzz']))
        self.until = number(self.head['timestamp']) + 300
        self.state = {}
        self.costs = []
        self.rejections = []
        self.results = {}
        self.group = self.get('vault', 'group(uint256)', self.bucket)
        self.pool, self.main = self.group[:2]
        self.residual = self.one('liquidity', 'secondaryId(uint256)', self.main)

    def call(self, method, tx):
        return self.node.call(method, tx, 'latest', self.state)

    def get(self, role, sig, *args):
        return WORDS(self.call('eth_call', dict(to=self.a[role], data=data(sig, *args), gas=hex(2_000_000))))

    def one(self, *args):
        val, = self.get(*args)
        return val

    def cash(self, who, asset):
        addr = self.a.get(who, who)
        if asset:
            token = address(asset)
            request = dict(to=token, data=data('balanceOf(address)', number(addr)), gas=hex(100_000))
            # A zero caller matches an empty mock ERC20 failingReader slot.
            # Use the actual royalty ledger for its currency balance checks.
            if asset != self.legs[1]:
                request['from'] = self.a['royalties']
            value, = WORDS(self.call('eth_call', request))
            return value
        if 'balance' in self.state.get(addr, {}):
            return number(self.state[addr]['balance'])
        return number(self.node.call('eth_getBalance', addr, 'latest'))

    def trace(self, tx, diff=False):
        kind, cfg = ('prestateTracer', {'diffMode': True}) if diff else ('callTracer', {'withLog': True})
        return self.node.call('debug_traceCall', tx, 'latest', dict(
            tracer=kind, tracerConfig=cfg, stateOverrides=self.state, timeout='45s'))

    def tx(self, sender, to, sig, *args, gas=24_000_000):
        return dict(to=self.a[to], data=data(sig, *args), gas=hex(gas), **{'from': sender})

    def reject(self, label, tx, *reasons):
        result = self.trace(tx)
        value = result.get('output', '')[:10]
        need(result.get('error') and value in [selector(s+'()') for s in reasons],
             f'{label} unexpected result {value}')
        diff = self.trace(tx, True)
        need(set(diff['post']) <= {tx['from']} and set(diff['pre']) <= {tx['from']}
             and set(diff['post'].get(tx['from'], {})) <= {'nonce'}, label+' persistent mutation')
        self.rejections.append([label, next(s for s in reasons if selector(s+'()') == value)])

    def step(self, label, tx, *, distribution=False, claim=False):
        cap, pct = (12_000_000, 120) if claim else (24_000_000, 125)
        req = dict(tx, gas=hex(cap))
        est = number(self.call('eth_estimateGas', req))
        padded = (est*pct+99)//100
        need(21_000 <= est <= padded <= cap, label+' over budget')
        # Payout may stop early without a revert. Always use its reviewed bounded gas.
        req['gas'] = hex(cap if distribution else padded)
        output = self.call('eth_call', req)
        tr = self.trace(req)
        need(not tr.get('error') and tr.get('output', '0x') == output and
             tr['from'] == tx['from'] and tr['to'] == tx['to'] and tr['input'] == tx['data'],
             'Trace mismatch '+label)
        used = number(tr['gasUsed'])
        need(21_000 <= used <= number(req['gas']) and
             (not distribution or (used*pct+99)//100 <= cap), 'Execution limit '+label)
        self.state = project(self.node, self.state, self.trace(req, True))
        self.costs.append(dict(action=label, estimate=est, padded=padded, trace_gas=used,
                               call_gas=number(req['gas']), cap=cap))
        return WORDS(output), tr

    def events(self, trace, role, signature):
        topic = digest(signature.encode())
        rows = [r for frame in walk(trace) for r in frame.get('logs', [])
                if r['address'] == self.a[role] and r['topics'][0] == topic]
        return [[number(v) for v in r['topics'][1:]] + WORDS(r['data'])
                for r in sorted(rows, key=lambda l: number(l['index']))]

    def done(self):
        need(self.node.head() == self.head and not self.node.reconstruct, 'Anchor or mode drift')
        record(self.folder/'result.json', dict(
            anchor=self.head['hash'], graph_sha256=screen.GRAPH_SHA, costs=self.costs,
            rejected=self.rejections, checks=self.results, deployment=False, public_transactions=0,
            sealing=False, production_approved=False))
        print('Reconciled', len(self.costs), 'actions,', len(self.rejections), 'refusals')


@contextmanager
def run():
    opt = screen.parser().parse_args()
    root = opt.output.resolve()
    root.mkdir(exist_ok=False)
    ctx, info, accounts, node = screen.restart(opt, root)
    with node as local:
        scenario = Scenario(local, ctx, info, accounts, root)
        yield scenario
        scenario.done()
