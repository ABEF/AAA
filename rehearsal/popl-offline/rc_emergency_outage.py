"""One second past the ETH primary's age limit. No auto-waiver or stale-price fallback."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rc_emergency import (D, PREVIOUS, ROOT, digest, hash_rows, identity, laboratory, need,
                          number, request, reviewed_swap, run_branch, screen)
from vault_pair import WORDS, effects, normalized, selector, walk
from timing import prices


def refuse(s, name, same, mask):
    getter = ('consolidation' if same else 'emergency')+'CustodyHash(uint256)'
    custody = s.one('migration', getter, s.bucket)
    args = (s.bucket, custody, mask, *s.bounds, *reviewed_swap(s), 1, s.until)
    review = number(digest(screen.canonical([name, args])))
    tx = s.tx(s.gov, 'migration', screen.REQUEST if same else D, *args, review, *((1,) if same else ()))
    price_refusal(s, name, tx, mask)


def price_refusal(s, name, tx, mask):
    proofs = []
    error = selector('InvalidPrice(address)')+'0'*64  # native ETH
    for state, body in ((s.state,s.old), (s.variant(s.state),s.new)):
        tr, diff = s.traces(tx,state)
        need(tr.get('error') and tr.get('output') == error and
             any(f.get('to') == s.a['oracle'] and f.get('output') == error and f.get('error')
                 for f in walk(tr)), 'Expected native ETH price refusal '+name+' '+str(tr.get('output')))
        need(set(diff['post']) <= {s.gov} and set(diff['pre']) <= {s.gov} and
             set(diff['post'].get(s.gov,{})) <= {'nonce'}, 'Failed rollback')
        proofs.append(hash_rows([normalized(tr),effects(diff,s.vault,body)]))
    need(proofs[0] == proofs[1], 'Different refusal '+name)
    s.denials.append(dict(name=name,error='InvalidPrice(address(0))',retained=mask,proof=proofs[0]))


class StaleMain:
    """With a main LP, sampled confirmation itself reads the independent price."""
    def __init__(self, base):
        object.__setattr__(self, 'base', base)

    def __getattr__(self, name):
        return getattr(self.base, name)

    def __setattr__(self, name, value):
        setattr(self.base, name, value)

    def reject_pair(self, name, tx, error):
        if name == 'stale C8 confirmation retained':
            need(WORDS('0x'+tx['data'][10:])[2] == 24, 'Expected operations and confirmation')
            price_refusal(self.base, name, tx, 24)
        else:
            self.base.reject_pair(name, tx, error)


def exercise(s):
    identity(s)
    s.active, s.series = 999, []
    paused = s.captures['consolidation'][1]['before']
    s.state = paused
    need(s.inspect('before') == (s.main,s.residual), 'Missing initial two-leg position')
    s.bounds = s.get('liquidity','ticks(uint256)',s.main)
    s.results['holder_checks'] = s.evidence['before']['holders']
    amounts = s.get('liquidity','portfolioAmounts(uint256)',s.main)
    s.step('materialize parked predecessor', request(s,'park',amounts))
    parked = s.state
    proof = screen.load(ROOT/'cache-popl-release-pub16/vault-lab/manual1/result.json',PREVIOUS)
    need(hash_rows(s.snapshot()) == proof['checks']['park']['backing']
         and s.full_rights() == s.results['holder_checks'], 'Wrong parked predecessor')
    s.results['park_reference'] = PREVIOUS
    policy = s.one('oracle','activePolicy(address)',0)
    config = s.get('oracle','policy(bytes32)',policy)
    need(config[0] == 0 and config[1] == number(s.a['eth_feed_a']), 'ETH primary changed')
    updated = s.get('eth_feed_a','latestRoundData()')[3]
    maximum = config[4]
    need(0 <= s.stamp-updated < maximum <= 86400, 'Initial price freshness')
    elapsed = updated+maximum+1-s.stamp
    s.advance(elapsed, refresh=False)
    need(s.stamp-s.get('eth_feed_a','latestRoundData()')[3] == maximum+1, 'Expected one-second overrun')
    s.results['price_age'] = dict(elapsed=elapsed, limit=maximum, observed=maximum+1)
    # Independent requests with valid deadlines, no renewal of the stale feed.
    for title, prior, same in [('C',paused,True), ('parked D',parked,False)]:
        s.state = prior
        for mask in (14,10,12):
            refuse(s, 'stale '+title+str(mask), same, mask)
    # Distinct governance reviews deliberately omitting BOTH price-dependent bits.
    # Bit 8 (operations) and explicit trade bounds remain. Never an automatic fallback.
    run_branch(StaleMain(s), 'stale C8', paused, 8, same=True)
    run_branch(s, 'stale parked D8', parked, 8, parked=True)
    # A separate branch waits for feed renewal instead. No waiver is inherited.
    s.state = parked
    prices(s,s.spot())
    need(s.get('eth_feed_a','latestRoundData()')[3] == s.stamp, 'Round renewal')
    run_branch(s, 'renewed parked D14', s.state, 14, parked=True)
    s.results['physical'] = s.series


if __name__ == '__main__':
    with laboratory() as pair:
        exercise(pair)
