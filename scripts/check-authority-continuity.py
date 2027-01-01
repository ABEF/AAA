"""Reconcile two pinned wallet reviews, including privileges spanning their boundary.

Use the same inputs as check-authority-receipts.py plus the separately
retained SHA-256 of the intervening capture. This offline check cannot
prove history completeness, signer control, authorization or finality.
"""
from collections import Counter
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops import authority_receipts as receipts
from zzz_ops import authority_turnover as turnover
from zzz_ops.authority_queue import digest, require
from zzz_ops.operator_review import decode, digest as sha256


def cross_interval(first, earlier, second, later, capture):
    # A header or transaction already observed in the earlier authority
    # history cannot reappear in the subsequent chain of blocks.
    old_hashes = {h.lower() for h in (first['genesis_hash'], first['before']['hash'], first['after']['hash'])}
    require(len(old_hashes) == 3, 'repeated anchor')
    old_events = {event['transaction'] for event in earlier['changes']}
    for header in capture['blocks']:
        require(header['hash'] not in old_hashes and old_events.isdisjoint(header['transactions']),
                'repeated identity')
    counts = Counter(event['transaction'] for event in later['changes'])
    for row in capture['transactions']:
        receipt = row['receipt']
        require(receipt['log_count'] >= counts[receipt['transactionHash']], 'inconsistent receipt count')

    previous = set(turnover.accounts(first['retiring']))
    still_retiring = set(turnover.accounts(second['retiring']))
    omitted = previous - still_retiring
    attention = set()
    if omitted:
        attention.add('retirement_scope_reduced')

    # A former governor or mint recipient can acquire a different
    # privilege without ever appearing in the declared retirement list.
    former = {event['previous'] for event in earlier['changes']
              if event['action'] in turnover.ACCEPTS}
    applications = []
    grants = {}
    acceptances = set()
    for event in earlier['changes']:
        action = event['action']
        if action in ('KeeperChanged', 'GuardianChanged'):
            grants[action, event['account']] = event['enabled']
        if action in turnover.ACCEPTS:
            acceptances.add(action)

    for event in later['changes']:
        action = event['action']
        if action in ('KeeperChanged', 'GuardianChanged'):
            who = event['account']
            if (action, who) in grants and grants[action, who] != event['enabled']:
                attention.add('grant_reversed_across_intervals')
            if not event['enabled']:
                continue
        elif action in turnover.PROPOSALS or action in turnover.ACCEPTS:
            who = event['candidate']
            if action in acceptances:
                attention.add('repeated_acceptance_across_intervals')
        else:
            continue
        if who in previous:
            attention.add('retiring_wallet_reappeared')
        if who in former:
            attention.add('former_principal_reappeared')
        if who in previous or who in former:
            applications.append(dict(wallet=who, action=action, block=event['block'],
                                     log=event['log'], transaction=event['transaction']))
    return attention, sorted(omitted), applications


def compare(before, before_sha256, after, after_sha256, capture, capture_sha256):
    # Reuse the complete nonce, order and receipt checks. Every subsequent
    # read remains bound to the same three independent pins.
    result = receipts.compare(before, before_sha256, after, after_sha256, capture)
    require(result['capture_sha256'] == digest(capture_sha256), 'capture pin')
    raw = receipts._read(capture, receipts.MAX_BYTES)
    require(sha256(raw) == capture_sha256, 'capture changed')
    first, earlier, _, _ = receipts._bundle(before, before_sha256)
    second, later, _, _ = receipts._bundle(after, after_sha256)
    extra, dropped, reentries = cross_interval(first, earlier, second, later,
                                                decode(raw, receipts.MAX_BYTES))
    result.update(kind='authority_continuity', attention=sorted(set(result['attention']) | extra),
                  dropped_retirements=dropped, reentries=reentries)
    return result


def main(argv=None):
    cli = runpy.run_path(str(Path(__file__).with_name('review-authority-queue.py')))
    parser = cli['Parser'](description=__doc__, allow_abbrev=False)
    for name in ('before', 'after', 'capture'):
        parser.add_argument('--'+name, type=Path, required=True)
        parser.add_argument('--'+name+'-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    stage = 'arguments'
    try:
        args = parser.parse_args(argv)
        stage = 'pinned comparisons, capture and cross-interval history'
        result = compare(args.before, args.before_sha256, args.after, args.after_sha256,
                         args.capture, args.capture_sha256)
        stage = 'exclusive output'
        cli['save'](args.output, result)
    except Exception:
        print('Stopped during '+stage+'. Preserve the inputs for private review.', file=sys.stderr)
        return 1
    if result['attention']:
        print('Stop. Reconcile authority changes, retirement history and pending operations.')
        return 2
    print('No conflict identified in the supplied pair. Verify authority history and finality separately.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
