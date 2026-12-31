"""Private browser lab. Real PoPL HTTP service methods, synthetic chain and simulations."""
from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace
import time
import unittest

from frontend_api.service import Projection, ZERO
from frontend_api.activation import ActivationInputError, ActivationTransactions
from frontend_api.transactions import Transactions
from tests_python.test_frontend_transactions import transaction_config
from tests_python.test_v12_preparation import setup, ClaimRPC, addr, data
from tests_python.v10_website_fixture import source_round, bounds
import listeners
import portfolio


class PreviewRPC:
    """Use one pinned portfolio, adding only synthetic unsigned execution inputs."""
    def __init__(self, book, execution):
        self.book, self.execution = book, execution
        self.inner, self.c = book.inner, book.c

    def call(self, method, params=None):
        params = [] if params is None else params
        if method in ('eth_chainId', 'eth_blockNumber', 'eth_getBlockByNumber', 'eth_getBlockByHash'):
            return self.book.rpc.call(method, params)
        if method == 'eth_getCode' and params[0] in self.inner.codes:
            return self.book.rpc.call(method, params)
        if method == 'eth_call':
            tx = params[0]
            key = tx['to'], tx['data']
            if 'from' in tx:
                if tx['to'] == self.c['claim_router']:
                    return ClaimRPC(self).call(method, params)
            elif key in self.inner.responses or key in getattr(self.inner.responses, 'selected', {}):
                return self.book.rpc.call(method, params)
        if method in ('eth_call','eth_getCode','eth_getBalance','eth_estimateGas','eth_gasPrice','debug_traceCall'):
            return self.execution.call(method, params)
        raise ValueError('Unsupported browser lab RPC')


def execution(case, f, increase, approval):
    g = setup(case, increase=increase, approval=approval, asset=addr(20) if approval else ZERO)
    if g.inner.hash != f.inner.hash or g.c['vault'] != f.c['vault']:
        raise ValueError('Incompatible preview fixture')
    g.inner.nft_id = f.j if increase else f.k
    stamp = f.now - 20
    for row in g.tokens:
        token, record = row['address'], row['price_policy']
        observed = bounds(record, g.c['oracle'], stamp=stamp)
        g.price_bounds[token] = observed
        g.put(g.c['oracle'], 'priceBounds(address)', (token,),
              tuple(observed[k] for k in ('lower','upper','fingerprint')))
        for role in ('primary','secondary'):
            feed = record['policy'][role]['source']
            g.put(feed,'latestRoundData()',values=source_round(10**8,stamp))
    return g


class Reader:
    def __init__(self, f):
        self.f = f
        self.chain = f.gets.chain

    def __getattr__(self, name):
        if name not in ('protocol','nft_at','earnings_at','card_at','wallet_summary_all','wallet_aggregate'):
            raise AttributeError(name)
        return lambda *args: getattr(self.f.fresh(), name)(*args)


class Claims:
    def __init__(self, previews):
        self.previews = previews

    def prepare(self, body):
        return self.previews.claims().prepare(body)

    def plan_claims(self, body):
        return self.previews.claims().plan_claims(body)


class Previews:
    def __init__(self, case, f):
        self.f = f
        self.cases = {(step, asset):execution(case, f, step=='increase', asset!=ZERO)
                      for step, asset in (('activate',ZERO), ('increase',ZERO), ('activate',addr(20)))}
        self.base = self.cases['activate',ZERO]
        self.cfg = deepcopy(self.base.activation_config)
        self.cfg.update(schema=2, projection_sha256=self.view(self.base).identity)
        self.cfg['fee_policy'].update(max_gas_limit='32000000', max_network_fee_wei=str(10**18))
        self.cfg['contracts'].update({role:f.scalar['earnings_history']['deployments'][0][role]
                                      for role in ('fees','membership')})
        self.tx = transaction_config(self.view(self.base))
        self.tx['schema'] = 2
        self.tx['fee_policy']['max_gas_limit'] = '12000000'

    def view(self, g):
        return Projection(self.f.scalar, PreviewRPC(self.f, g))

    def claims(self):
        return Transactions(self.view(self.base),self.tx)

    def prepare(self, body):
        try:
            g = self.cases[body['action'],body['source_asset']]
        except (KeyError, TypeError) as exc:
            raise ActivationInputError('Unsupported browser lab entry') from exc
        return ActivationTransactions(self.view(g),self.cfg).prepare(body)

    def pins(self):
        f, g = self.f, self.base
        c = f.config
        review = dict(preparation=listeners.pair(c,f.scalar),
                      claim=dict(target=f.c['claim_router'],identity=self.claims().config.identity,
                                 fees=self.tx['fee_policy']),
                      entry=dict(target=g.c['entry'],identity=ActivationTransactions(self.view(g),self.cfg).config.identity,
                                 fees=self.cfg['fee_policy']),
                      pool=g.pool,fingerprint=f.inner.responses[f.c['protocol_policy'],data('entryFingerprint()')],
                      lossBps=300)
        return dict(chain=f.gets.chain,configuration=f.gets.identity,confirmations=c['confirmations'],
                    nft=f.c['nft'],access=f.c['access'],vault=f.c['vault'],maxAgeSeconds=c['max_block_age_seconds'],
                    assets=sorted([{k:a[k] for k in ('address','decimals','symbol')} for a in c['assets']],
                                  key=lambda a:a['address']),
                    checkpoint=c['earnings_history']['checkpoint']['sha256'],lpAssets=list(f.pair),
                    royaltyAssets=list(f.royalties),review=review)


@contextmanager
def lab(root):
    case = unittest.TestCase()
    try:
        f = portfolio.fixture(case)
        previews = Previews(case,f)
        actions = [dict(kind='activate',ordinal=3,amount='100'),dict(kind='increase',ordinal=2,amount='5'),
                   dict(kind='claim',ordinal=2,choice=0),dict(kind='all'),dict(kind='approval',ordinal=3,amount='100')]
        yield SimpleNamespace(portfolio=f,reader=Reader(f),transactions=Claims(previews),entry=previews,pins=previews.pins(),
                              owners=[f.owners[f.j], f.owners[f.i]],actions=actions,expected=dict(size=2,block=portfolio.TIP),
                              now=lambda:int(time.time()))
    finally:
        case.doCleanups()

