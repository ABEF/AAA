"""Check one private direct-governance payout draft without a signer or RPC."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops import principal_draft as draft


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--plan-sha256', required=True, help='Independent hex digest of the original plan file')
    parser.add_argument('--draft', type=Path, required=True, help='Unsigned direct wallet transaction JSON')
    parser.add_argument('--expected-nonce', required=True, help='Independently reviewed decimal nonce')
    args = parser.parse_args()
    try:
        report = draft.inspect(args.plan, args.plan_sha256, args.draft, args.expected_nonce)
    except (OSError, KeyError, TypeError, ValueError, OverflowError, RecursionError) as exc:
        reason = str(exc) if isinstance(exc, draft.Refused) else 'invalid_or_unavailable_input'
        print(json.dumps(dict(error=reason, wallet_fields_match=False, ready_for_submission=False)),
              file=sys.stderr)
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
