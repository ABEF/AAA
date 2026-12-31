"""Supervised browser lab. One ephemeral synthetic chain for all three worker pools."""
from contextlib import contextmanager
from types import SimpleNamespace
import urllib.parse

from frontend_api.worker import WorkerPool
from frontend_api.service import ZERO
from tests_python.test_v12_preparation import data
from preview import PreviewRPC
import listeners
import supervised_reads


class CombinedRPC:
    """Select deterministic simulation inputs solely from the public ABI request."""
    def __init__(self, lab):
        f, previews = lab.portfolio, lab.entry
        self.reader = supervised_reads.reader_rpc(f)
        self.book = f
        self.activate = PreviewRPC(f, previews.base)
        self.grow = PreviewRPC(f, previews.cases['increase',ZERO])
        self.zzz = PreviewRPC(f, previews.cases['activate',f.pair[1]])
        self.entry = previews.base.c['entry']
        self.values = previews.base.c['activation_assets']
        self.growth_value = data('value(address,uint256)',ZERO,self.grow.execution.amount)

    def call(self, method, params):
        if method == 'eth_call' and 'to' not in params[0]:
            import entry_proof
            if params[0]['data'].startswith(entry_proof.program('Entry')):
                return entry_proof.simulate(self.activate, params)
        if (method == 'eth_getStorageAt' or
                method == 'eth_call' and 'to' not in params[0] or
                method == 'eth_getCode' and params[0] in self.book.inner.codes):
            return self.reader.call(method,params)
        source = self.activate
        if method in ('eth_call','debug_traceCall'):
            tx = params[0]
            target = tx['to']
            if target == self.book.pair[1]:
                # The only ERC20 contribution in this fixture needs an exact approval.
                source = self.zzz
            elif (target == self.values and tx['data'] == self.growth_value or
                  target == self.entry and 'from' in tx and
                  int(tx['value'],16) == self.grow.execution.amount):
                # The selected trace builder still verifies the full entry tuple.
                source = self.grow
        return source.call(method,params)


@contextmanager
def previews(lab):
    """Run real scalar clients without custom worker hooks or any signing endpoints."""
    events = []
    f, p = lab.portfolio, lab.entry
    with supervised_reads.endpoint(CombinedRPC(lab),events) as url:
        target = urllib.parse.urlsplit(url)
        if target.scheme != 'http' or target.netloc != f'127.0.0.1:{target.port}' or not target.port:
            raise ValueError('Private synthetic RPC required')
        scalar = dict(f.scalar,rpc_urls=[url])
        reader = dict(f.config,rpc_urls=[url])
        if listeners.pair(reader,scalar) != lab.pins['review']['preparation']:
            raise ValueError('Preview pair changed')
        entry = WorkerPool(scalar,activation_config=p.cfg)
        claims = WorkerPool(scalar,transaction_config=p.tx)
        if entry.chain != claims.chain or entry.chain != 31337:
            raise ValueError('Unexpected synthetic chain')
        yield SimpleNamespace(entry=entry,transactions=claims,url=url,events=events)
        for pool in (entry,claims):
            if (pool._available.qsize() != len(pool._clients) or
                    any(c._unreaped is not None or c._lock.locked() for c in pool._clients)):
                raise RuntimeError('Preview lab workers are not clean')

