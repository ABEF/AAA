"""Negative grouped Entry checks. Run with python -I -B and no live configuration.

The private HTTP fixture returns one well-formed but wrong on-chain value.
Require the specific consumer to reject it before any unsigned simulation.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNTIME = 'Runtime code differs from deployment pin'
PRICE = 'Dual-price policy or confirmed observation differs'
CUSTODY = 'Accounting6 portfolio identity or aggregate principal is inconsistent'
CASES = {
    'nft_runtime': ('activate', RUNTIME, None),
    'entry_runtime': ('increase', RUNTIME, None),
    'stale_eth': ('activate', PRICE, 'Stale or future dual-price source round'),
    'zzz_disagreement': ('approval', PRICE, 'Dual-price sources disagree'),
    'round_changed': ('increase', PRICE, 'Dual-price bounds or fingerprint differ'),
    'lp_owner': ('increase', CUSTODY, 'Compound policy physical LP custody differs'),
    'lp_principal': ('activate', CUSTODY, 'Compound portfolio amounts omit or duplicate a physical leg'),
}


def require(condition, label):
    if not condition:
        raise ValueError(label)


class Altered:
    def __init__(self, lab, case):
        import supervised
        from zzz_ops.abi import calldata
        self.lab, self.case = lab, case
        self.source = supervised.CombinedRPC(lab)
        self.events = []
        self.seen = Counter()
        self.widths = []
        f = lab.portfolio
        self.anchor = dict(blockHash=f.inner.hash, requireCanonical=True)
        if case in ('nft_runtime', 'entry_runtime'):
            self.target = (f.c['nft'] if case == 'nft_runtime' else lab.entry.base.c['entry'])
            self.data = None
        elif case in ('lp_owner', 'lp_principal'):
            self.target = f.c['position_manager' if case == 'lp_owner' else 'liquidity']
            method = 'ownerOf(uint256)' if case == 'lp_owner' else 'portfolioAmounts(uint256)'
            self.data = calldata(method, 123)
        else:
            asset = f.pair[int(case == 'zzz_disagreement')]
            token = next(t for t in lab.entry.cfg['tokens'] if t['address'] == asset)
            feed = token['price_policy']['policy']['secondary']
            self.target = feed['source']
            self.max_age = feed['maxAge']
            self.data = calldata('latestRoundData()')

    def call(self, method, params):
        self.seen[method] += 1
        original = self.source.call(method, params)
        if method not in ('eth_getCode', 'eth_call'):
            return original
        require(params[1] == self.anchor, 'Noncanonical read')
        tx = params[0]
        if method == 'eth_call' and 'from' in tx:
            self.seen['simulation'] += 1
        if ((method == 'eth_getCode' and self.data is None and tx == self.target)
                or (method == 'eth_call' and tx == dict(to=self.target, data=self.data))):
            self.widths.append(len(self.events[-1][1]))
            if self.data is None:
                # Preserve the byte length and return a syntactically valid runtime.
                return original[:-2] + f'{int(original[-2:],16)^1:02x}'
            words = [int(original[i:i+64],16) for i in range(2,len(original),64)]
            f = self.lab.portfolio
            if self.case == 'lp_owner':
                require(words == [int(f.c['vault'],16)], 'Expected Vault-owned LP')
                words[0] = int(f.owners[f.j],16)
            elif self.case == 'lp_principal':
                require(len(words) == 2, 'Expected two asset amounts')
                words[0] += 1
            else:
                require(words == [2,10**8,f.now-30,f.now-20,2], 'Unexpected original round')
                if self.case == 'stale_eth':
                    words[3] = f.now - self.max_age - 1
                    words[2] = words[3] - 10
                elif self.case == 'zzz_disagreement':
                    words[1] = 103_000_001  # Exactly one feed unit above 3%.
                else:
                    words[0] = words[4] = 3  # Same price, different round commitment.
            return '0x' + ''.join(f'{word:064x}' for word in words)
        return original


def check(lab, case):
    import supervised_reads
    from frontend_api.activation import ActivationTransactions
    from frontend_api.service import Projection, ProjectionError
    from zzz_ops.work_budget import request_scope

    scenario, expected, cause = CASES[case]
    f = lab.portfolio
    grow = scenario == 'increase'
    body = dict(action='increase' if grow else 'activate', wallet=f.owners[f.j],
                token_id=str(f.j if grow else f.k), pool_id=lab.pins['review']['pool'],
                source_asset=f.pair[int(scenario == 'approval')],
                amount_in=str((5 if grow else 100)*10**18), slippage_bps=100)
    rpc = Altered(lab, case)
    with supervised_reads.endpoint(rpc, rpc.events) as url:
        port = urlsplit(url).port
        require(port and url == f'http://127.0.0.1:{port}', 'Loopback fixture only')
        p = Projection(dict(f.scalar, rpc_urls=[url]))
        require(p.chain == 31337 and p.mint_integration_version == 3, 'Unexpected deployment')
        entry = ActivationTransactions(p, dict(lab.entry.cfg, entry_rpc_batch=1))
        require(entry.config.entry_rpc_batch is True, 'Grouping missing')
        with request_scope() as budget:
            try:
                entry.prepare(body)
            except ProjectionError as exc:
                require(str(exc) == expected, case + ': wrong verifier')
                if cause:
                    require(type(exc.__cause__) is ValueError and str(exc.__cause__) == cause,
                            case + ': wrong rejection')
            else:
                raise ValueError(case + ': returned a draft')
            require(2048-budget.posts == len(rpc.events), 'Uncharged HTTP requests')
    require(len(rpc.widths) == 1 and 1 < rpc.widths[0] <= 16, case + ': expected one grouped change')
    require(not any(rpc.seen[k] for k in ('debug_traceCall','eth_estimateGas','eth_gasPrice',
                                         'eth_getBalance','simulation')), 'Reached execution or fee stage')
    previous = ()
    for _, names in rpc.events:
        if names[0] != 'eth_chainId':
            require(previous == ('eth_chainId',)*len(names), 'Missing per-row chain preflight')
        previous = names
    return dict(case=case, action=scenario, changed_group=rpc.widths[0], posts=len(rpc.events))


def main():
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize, 'Use -I -B')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='+', choices=CASES)
    args = parser.parse_args()
    sys.path[:0] = [str(HERE), str(HERE.parent/'popl-ingress'), str(ROOT)]
    import preview
    with preview.lab(None) as lab:
        for case in args.only or CASES:
            print(json.dumps(check(lab, case), sort_keys=True), flush=True)


if __name__ == '__main__':
    main()
