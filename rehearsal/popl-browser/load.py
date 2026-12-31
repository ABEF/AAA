"""Two independent read clients for the isolated loopback browser rehearsal."""
import json
import threading
import time

from edge import fetch
from portfolio import TIP, USD


class LoadFailure(ValueError):
    """Only locally defined check names and counters may cross the lab boundary."""


def check(ok, label):
    if not ok:
        raise LoadFailure(label)


def anchor(f, row):
    p = row['provenance']
    check(row['chain_id'] == 31337 and row['lifecycle']['state'] == 'operating' and
          p['block_number'] == TIP and p['block_hash'] == f.inner.hash and
          p['block_timestamp'] == f.now and p['configuration_sha256'] == f.gets.identity and
          p['confirmations'] == 12 and p['observed_head'] >= TIP + 11 and
          0 <= time.time() - f.now < 120, 'anchor')


def history(f, row):
    check(row['available'] is True and row['through_block'] == TIP and
          row['block_hash'] == f.inner.hash and row['minted_count'] == 3 and
          row['checkpoint']['sha256'] == f.config['earnings_history']['checkpoint']['sha256'],
          'checkpoint')


def verify(f, token, kind, row):
    # Independent raw units. The first NFT received 16+2 LP and 8 royalty
    # before the day window. The second round split 48 by 30/70, 6 equally,
    # and 9 by rarity weights 2/1. Neither owner has claimed.
    usd, day, lifetime = {
        f.i: (300, (14, 3, 6), (30, 5, 14)),
        f.j: (700, (34, 3, 3), (34, 3, 3)),
        f.k: (0, (0, 0, 0), (0, 0, 0)),
    }[token]
    owner = f.owners[token]
    lp, royalty = sum(lifetime[:2]), lifetime[2]
    anchor(f, row)
    if kind == 'card':
        check(row['owner'] == owner and row['token_id'] == str(token), 'owner')
        pos = row['position']
        check(pos['activated'] is bool(usd) and pos['shares_raw'] == str(usd * USD) and
              pos['current_lp_value']['raw'] == str(usd * USD), 'principal')
        for key, assets, raw in (('lp', f.pair, lp), ('royalties', f.royalties, royalty)):
            balances = row['claimable'][key]
            check(len(balances) == len(assets) and
                  {b['asset']: b['raw'] for b in balances if b['available'] and b['asset_verified']}
                  == {a: str(raw) for a in assets}, 'claimable')
        earned = row['card_earnings']
        check(earned['owner'] == owner and earned['token_id'] == str(token), 'card earnings')
    else:
        ids = [str(n) for n in sorted(f.ids) if f.owners[n] == owner]
        check(row['wallet'] == owner and row['token_ids'] == ids and row['complete'] is True and
              row['count'] == row['verified_count'] == len(ids), 'inventory')
        history(f, row['history'])
        if kind == 'summary':
            check(row['summary']['lp_usd_18'] == str(usd * USD) and
                  row['summary']['claimable_eth_wei'] == str(lp + royalty), 'totals')
            return
        check(row['asset_count'] == 3 and row['next_asset_offset'] is None, 'paging')
        earned = row['earnings']
        check(earned['wallet'] == owner and earned['token_ids'] == ids, 'aggregate')
    anchor(f, earned)
    epochs = earned['provenance']['epochs']
    check(len(epochs) == 1 and epochs[0]['controller'] == f.c['access'], 'epoch')
    history(f, epochs[0]['history'])
    check(earned['available'] is True and earned['window'] == dict(
        after_timestamp_exclusive=f.now - 86400, through_timestamp_inclusive=f.now), 'window')
    for key, (individual, collective, royalties) in (('all_time', lifetime), ('last_24h', day)):
        expected = {f.pair[0]: (individual, collective, royalties),
                    f.pair[1]: (individual, collective, 0),
                    f.royalties[1]: (0, 0, royalties)}
        actual = earned[key]
        check(len(actual) == 3 and
              {b['asset']: (b['lp_individual_raw'], b['lp_collective_raw'], b['royalties_raw'])
               for b in actual} == {a: tuple(map(str, v)) for a, v in expected.items()}, key)


class Load:
    def __init__(self, tls, lab):
        self.tls = tls
        self.f = lab.portfolio
        self.done = threading.Event()
        self.results = {}
        self.threads = []

    def start(self, *, supervised=False):
        check(not self.threads, 'already started')
        self.deadline = time.monotonic() + (66 if supervised else 25)
        for name, peer, token in (('primary', '127.0.0.2', self.f.j),
                                  ('secondary', '127.0.0.3', self.f.i)):
            stats = dict(summary=0, aggregate=0, card=0)
            self.results[name] = stats
            thread = threading.Thread(target=self._client, args=(stats, peer, token), daemon=True)
            thread.start()
            self.threads.append(thread)

    def _client(self, stats, peer, token):
        f = self.f
        prefix = '/v1/wallets/' + f.owners[token]
        paths = [('summary', token, f'{prefix}/summary-all/{TIP}'),
                 ('aggregate', token, f'{prefix}/aggregate/{TIP}/0')]
        for nft in ([token, f.k] if token == f.j else [token]):
            paths.append(('card', nft, f'/v1/nfts/{nft}/card/at/{TIP}/{f.inner.hash}'))
        n = 0
        while not self.done.is_set() and time.monotonic() < self.deadline:
            start = time.monotonic()
            kind, nft, path = paths[n % len(paths)]
            try:
                status, _, body = fetch(self.tls, peer, path, timeout=6)
                check(status == 200, f'HTTP {status}')
                verify(f, nft, kind, json.loads(body))
            except Exception as exc:
                # Never surface raw bodies, paths or external exception contents.
                cause = str(exc) if isinstance(exc, LoadFailure) else type(exc).__name__
                stats['failure'] = (kind, cause)
                self.done.set()
                return
            stats[kind] += 1
            n += 1
            self.done.wait(max(0, start + 1.1 - time.monotonic()))

    def stop(self):
        self.done.set()
        for thread in self.threads:
            thread.join(7)
            check(not thread.is_alive(), 'load timeout')
        check(len(self.results) == 2, 'missing traffic')
        check(all('failure' not in s for s in self.results.values()), f'load failed {self.results}')
        for name, stats in self.results.items():
            check(min(stats.values()) > 0 and stats['card'] >= (2 if name == 'primary' else 1),
                  f'{name} load {stats}')
        return dict(self.results, exact_checks=sum(sum(s.values()) for s in self.results.values()))
