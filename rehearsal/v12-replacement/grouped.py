"""Compare V12 direct and grouped calls offline, using a single confirmed snapshot."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import remaining
from plan import SLOTS, decimal, dimensions, need


EXPORT_ROWS = (64,) * 6
IMPORT_ROWS = (32, 32, 32, 16, 64, 32)
MAX_LEGS = 8
RELAY = Path(__file__).with_name('V12Relay.sol')
RELAY_SHA256 = '179c974e0faa003726cf40781a14e87ff064debac68eb5a05a4481abe7e1d8b0'
# Four-byte selector, then six ABI words. For backing these include
# the array offset and length. Each selected index adds another word.
GROUP_BYTES = 4 + 6 * 32


def verify_inputs():
    remaining.verify_release()
    need(hashlib.sha256(RELAY.read_bytes()).hexdigest() == RELAY_SHA256,
         'Review changed relay ABI, bounds and semantics')


def groups(count, limit):
    return (count + limit - 1) // limit


def grouped(minted, buckets, aliases, royalty_currencies, base_bytes, *,
            progress=None, max_rows=64, max_legs=MAX_LEGS, seconds_per_call=None):
    """Compare serial paths. Only the next group can use the current prefix."""
    need(remaining.uint(max_rows, 64) and max_rows > 0, 'Expected 1..64 rows')
    need(remaining.uint(max_legs, MAX_LEGS) and max_legs > 0, 'Expected 1..8 legs')
    dims = minted, buckets, aliases, royalty_currencies, base_bytes
    direct = remaining.remaining(*dims, progress=progress, seconds_per_call=seconds_per_call)
    spec = dimensions(*dims)
    source = progress['source'] if progress is not None else None
    aborting = 'abort_in_progress' in direct['paths']

    # Keep indices by slot. A count alone cannot identify holes left by other relayers.
    all_legs = {(slot, i) for slot, domain in enumerate(spec) for i in range(domain.legs)}
    funded = set(map(tuple, source['funded'])) if source else set()
    returned = set(map(tuple, source['returned'])) if source else set()

    def batches(legs):
        for slot in range(len(SLOTS)):
            indices = sorted(i for domain, i in legs if domain == slot)
            for start in range(0, len(indices), max_legs):
                yield slot, indices[start:start + max_legs]

    funding = [] if aborting else list(batches(all_legs - funded))
    refunds = list(batches(funded - returned))
    full_returns = None if aborting else len(list(batches(all_legs)))
    paths = {}
    slots = {}

    def compare(branch, count, size):
        original = direct['paths'][branch]
        paths[branch] = dict(direct_calls=original['calls'], grouped_calls=count,
                             calls_saved=original['calls'] - count,
                             direct_calldata_bytes=original['calldata_bytes'], grouped_calldata_bytes=size,
                             direct_seconds=original['scenario_seconds'],
                             grouped_seconds=None if seconds_per_call is None else count * seconds_per_call)

    if aborting:
        compare('abort_in_progress', len(refunds) + 1,
                GROUP_BYTES*len(refunds) + 32*len(funded-returned) + 4)
    else:
        controls = direct['through_funding']
        prefix = controls['freeze'] + controls['settle'] + controls['complete_import']
        size = 4*(controls['freeze'] + controls['complete_import']) + 36*controls['settle']
        for slot, name in enumerate(SLOTS):
            rows = direct['slots'][name]
            e, m = min(max_rows, EXPORT_ROWS[slot]), min(max_rows, IMPORT_ROWS[slot])
            exports = groups(rows['export_rows'], e)
            imports = groups(rows['import_rows'], m)
            slots[name] = dict(export_cap=e, import_cap=m, exports=exports, imports=imports)
            prefix += exports + imports
            size += GROUP_BYTES*(exports + imports)
        prefix += len(funding)
        size += GROUP_BYTES*len(funding) + 32*len(all_legs-funded)
        compare('commit', prefix + 1, size + 4)
        compare('fully_fund_then_abort', prefix + 2 + full_returns,
                size + 8 + GROUP_BYTES*full_returns + 32*len(all_legs))
        if source:
            compare('abort_now', 2 + len(refunds), 8 + GROUP_BYTES*len(refunds) + 32*len(funded))

    def next_candidate():
        # Never suggest an abort, commit or return before its own confirmed boundary.
        if source is None:
            return 'before_freeze', None
        if not aborting:
            if source['settlement_cursor'] < 6:
                return 'settlement_pending', None
            for importing, side, cap in ((False, source, 'export_cap'),
                                         (True, progress['destination'], 'import_cap')):
                for slot, name in enumerate(SLOTS):
                    cursor = side['cursor'][slot]
                    if cursor < spec[slot].rows:
                        stop = min(cursor + slots[name][cap], spec[slot].rows)
                        return 'import' if importing else 'export', dict(
                            method='pages', id=source['handoff_id'], importing=importing, slot=slot,
                            cursor=cursor, stop=stop, expectedPrefix=side['roots'][slot])
            if not progress['destination']['import_complete']:
                return 'complete_import_pending', None
        pending = refunds if aborting else funding
        if not pending:
            return 'finish_abort_pending' if aborting else 'governance_decision', None
        slot, indices = pending[0]
        return 'return' if aborting else 'fund', dict(
            method='backing', id=source['handoff_id'], returning=aborting, slot=slot,
            indices=indices, expectedStateRoot=source['state_root'])

    stage, candidate = next_candidate()
    return dict(production_approved=False, ready_for_submission=False,
                scope='Offline comparison only. Reconcile receipts, verify peers, roots and backing, '
                      'then re-estimate every group. No fees, retry allowance, approval or sending.',
                dimensions=direct['dimensions'], snapshot_sha256=direct.get('snapshot_sha256'),
                seconds_per_call=seconds_per_call, max_rows=max_rows, max_legs=max_legs,
                slots=slots, funding_groups=len(funding), funded_return_groups=len(refunds),
                fully_funded_return_groups=full_returns, paths=paths, stage=stage, next_group=candidate)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ('minted', 'buckets', 'aliases', 'royalty-currencies', 'base-bytes'):
        parser.add_argument('--' + key, type=decimal, required=True)
    parser.add_argument('--max-rows', type=decimal, default=64, help='1..64, subject to tighter import limits')
    parser.add_argument('--max-legs', type=decimal, default=MAX_LEGS, help='1..8 per slot')
    parser.add_argument('--seconds-per-call', type=decimal, help='Illustrative serial confirmation time')
    parser.add_argument('--progress', type=Path, help='Same reviewed private snapshot as remaining.py')
    args = parser.parse_args()
    try:
        verify_inputs()
        if args.progress is not None:
            args.progress = remaining.load_progress(args.progress)
            need(type(args.progress) is dict, 'Invalid progress file')
        result = grouped(**vars(args))
    except (ValueError, TypeError, OSError, KeyError, RecursionError) as exc:
        parser.error('Review V12 pins, dimensions, progress and settings. ' +
                     (str(exc) if type(exc) is ValueError else 'Invalid input.'))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
