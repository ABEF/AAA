"""Offline Q03 evidence admission and independent circular-interval oracle.

No EVM, RPC, signer, third-party library or private fixture is used. This checks
published observations against the finite documented fixture, not provider truth
or universal Solidity behavior. Monetary expectations use interval intersection,
not the producer's per-ticket walk or production round/bitmap implementation.
"""
import hashlib
import json
from pathlib import Path

E = Path(__file__).resolve().parents[1]
H = lambda raw: hashlib.sha256(raw).hexdigest()


def load(relative):
    return json.loads((E / relative).read_bytes())


def check(ok, message):
    if not ok:
        raise ValueError(message)


def weight(ordinal):
    return 1 if ordinal <= 599 or ordinal == 1000 else 2 if ordinal <= 899 else 3


def verify_branch(branch):
    summary = load('rights/' + branch + '-final/SUMMARY.json')
    assets = summary['healthy_assets']
    check(len(assets) == len(set(assets)) == 65 and not summary['unavailable_assets'], 'Final recovered65 currencies')
    order = list(range(999, 0, -1)) + [1000]
    spans = {}
    at = 0
    for ordinal in order:
        spans[ordinal] = (at, at + weight(ordinal))
        at += weight(ordinal)
    check(at == 1500 and spans[1000] == (1499, 1500), 'Known independent fixture ticket order')
    books = {asset:{'earned':[0]*1001, 'paid':[0]*1001, 'received':2996,
                    'opening':2996, 'pending':0, 'cursor':0, 'count':999, 'initial':False}
             for asset in assets}
    active = 999
    claims = 0
    for event in load(branch + '_MODEL_EVENTS.json')['events']:
        op = event['op']
        if op == 'activate':
            check(active == 999 and event['ordinal'] == 1000, 'One genuine late entrant')
            active = 1000
            deferred = set(event['deferred'])
            for asset in assets:
                if asset not in deferred:
                    books[asset]['count'] = 1000
            continue
        asset = event['asset']
        book = books[asset]
        if op == 'receipt':
            amount = int(event['amount'])
            check(amount > 0, 'Actual positive funded receipt')
            book['received'] += amount
            book['pending'] += amount
        elif op == 'sync':
            amount = book['opening'] + book['pending']
            count = 999 if not book['initial'] else book['count']
            units = 1499 if count == 999 else 1500
            cursor = book['cursor']
            check(int(event['amount']) == amount and event['cohort'] == count
                  and event['cursorBefore'] == cursor, 'Independent held/pending/old-cohort input')
            cycles, remainder = divmod(amount, units)
            end = cursor + remainder
            for ordinal in order[:count]:
                first, last = spans[ordinal]
                extra = max(0, min(last, end, units) - max(first, cursor))
                if end > units:
                    extra += max(0, min(last, end-units) - first)
                book['earned'][ordinal] += cycles * weight(ordinal) + extra
            book.update(opening=0, pending=0, initial=True,
                        cursor=end % units, count=active)
            check(event['cursorAfter'] == book['cursor'], 'Independent rotating cursor')
        elif op == 'claim':
            ordinal = event['ordinal']
            amount = book['earned'][ordinal] - book['paid'][ordinal]
            check(int(event['amount']) == amount, 'Independent exact payable after prior claims')
            book['paid'][ordinal] += amount
            claims += 1
        else:
            raise ValueError('Unknown model-history event')
    check(active == 1000, 'All final NFTs activated')
    rows = []
    for part in summary['royalty_rows']:
        path = 'rights/' + branch + '-final/' + part['path']
        check(H((E / path).read_bytes()) == part['sha256'], 'Exact royalty partition hash')
        rows.extend(load(path)['rows'])
    check(len(rows) == 1000 and [row[0] for row in rows] == list(range(1,1001)), 'Exactly1000 ordered unique NFT observations')
    ids = {row[0]:row[1] for row in rows}
    check(len(set(ids.values())) == 1000, 'Distinct on-chain NFT IDs')
    for row in rows:
        ordinal = row[0]
        expected = [books[a]['earned'][ordinal]-books[a]['paid'][ordinal] for a in assets]
        check(row[2:] == expected, 'Every observed NFT royalty unit matches independent circular intervals')
    for observed in summary['actual_books']:
        book = books[observed['asset']]
        paid = sum(book['paid'])
        unpaid = sum(book['earned']) - paid
        check(sum(book['earned']) == book['received'] and book['opening'] == book['pending'] == 0, 'All receipts assigned after recovery')
        check(observed['liabilities'] == observed['accounted'] == observed['actual_raw_balance'] == unpaid == book['received']-paid, 'Exact same-currency liability and backing')
        check(observed['openingPool'] == observed['orphaned'] == 0
              and observed['eligibleCount'] == 1000 and observed['eligibleWeight'] == 1500
              and observed['allocationCursor'] == book['cursor'], 'Recovered cohort and zero unallocated/opening balance')
    lprows = load('rights/' + branch + '-final/LP_ROWS.json')['rows']
    check(len(lprows) == 1000 and [r[0] for r in lprows] == list(range(1,1001)), 'All observed LP rows')
    for row in lprows:
        ordinal = row[0]
        expected_owner = int('b0b1',16) if ordinal == 1000 or branch == 'B' and ordinal in (600,900) else int('a0a0',16)
        check(row[1] == ids[ordinal] and row[5] == 1 and row[6] == weight(ordinal)
              and row[7] == spans[ordinal][0] + 1 and row[4] > 0
              and row[2] == expected_owner, 'Exact IDs, current owners, active membership, weights and ticket starts')
    final_case = {'A':'A-growth-ETH-while-faulted','B':'B-growth-ZZZ-aged-paid-wide',
                  'C':'C-opening-ZZZ-all64-faulted'}[branch]
    physical = load('cases/' + final_case + '/FINANCIAL_VERIFICATION.json')['post_actual_physical']
    check(sum(row[4] for row in lprows) == physical['supply']
          and len({row[3] for row in lprows}) == 1, 'All principal shares exhaust actual final bucket supply')
    for index, observed in enumerate(summary['LP_books']):
        check(sum(row[8+index] for row in lprows) == observed['claimable_sum'] == observed['liabilities'], 'Observed LP claimables reconcile globally')
        check(observed['actual_balance'] == observed['liabilities'] + observed['orphaned'], 'LP backing conserved')
    return {'branch':branch, 'independent_royalty_amounts':65000,
            'observed_LP_amounts_reconciled':2000, 'modeled_claims':claims}


def main():
    index = load('INDEX.json')
    files = index['artifacts']
    check(len({row['path'] for row in files}) == len(files), 'Unique manifest entries')
    actual = {p.relative_to(E).as_posix() for p in E.rglob('*') if p.is_file()}
    check(actual == {r['path'] for r in files} | {'INDEX.json'}, 'Exact published artifact closure')
    for row in files:
        path = E / row['path']
        check(path.resolve().is_relative_to(E.resolve()), 'Manifest path containment')
        raw = path.read_bytes()
        check(len(raw) == row['bytes'] <= 1048576 and H(raw) == row['sha256'], 'Bounded source-exact artifact')
    gas = load('GAS_AND_SCOPE.json')
    check(len(gas['cases']) == 5 and gas['unchanged_cap'] == 32000000
          and gas['unchanged_padding_bps'] == 2000, 'Unchanged contribution envelope')
    for row in gas['cases']:
        check(row['full20_percent_padded'] == (row['estimate']*120+99)//100 <= 32000000, 'Full rounded-up20% padding')
        check(row['margin_to32M'] == 32000000-row['full20_percent_padded'], 'Exact remaining gas margin')
    result = [verify_branch(branch) for branch in ('A','B','C')]
    check(sum(row['modeled_claims'] for row in result) == 15, 'Fifteen actual modeled royalty claims')
    print(json.dumps({'pass':True,'kind':'offline_public_evidence_integrity_and_independent_interval_oracle',
                      'artifacts':len(files),'branches':result,'new_EVM_RPC_or_qualification_suites':False}))


if __name__ == '__main__':
    main()
