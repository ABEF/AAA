"""Diagnose RC1 SeaDrop proof drift offline. Only verified identical bytes exit 0.

The original digest must come from the independent private setup record.
No sale artifact is written or repinned. Neither file grants authority.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

HELPER = '1affee5f57d773928dc3fac70de60fc034fd1be1d954128ea6045d27f47b791b'


class Refused(ValueError):
    """Only fixed messages may be displayed."""


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, limit):
    if path.is_symlink() or not path.is_file():
        raise Refused('A regular local file is required.')
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if not 0 < len(raw) <= limit:
        raise Refused('File size outside limits.')
    return raw


def load(capsule):
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise Refused('Run with python -I -B.')
    helper = Path(__file__).with_name('vault_rc_review.py')
    if digest(read(helper, 65536)) != HELPER:
        raise Refused('Unexpected RC1 loader.')
    runpy.run_path(str(helper))['load'](capsule)
    from zzz_ops import opensea_drop as drop
    return drop


def verify(drop, capsule, raw, original=False):
    try:
        artifact = drop.decode(raw, drop.MAX_OUTPUT)
        drop.check(artifact, source_capsule=capsule)
        return artifact
    except Exception as exc:
        raise Refused('Original failed reconstruction.' if original else
                      'Candidate failed reconstruction.') from exc


def compare(drop, capsule, original, original_sha256, candidate):
    if not re.fullmatch('[a-f0-9]{64}', original_sha256) or digest(original) != original_sha256:
        raise Refused('Original file differs from its reviewed SHA-256.')
    first = verify(drop, capsule, original, True)
    second = first if original == candidate else verify(drop, capsule, candidate)
    # Compare canonical bytes, including JSON types. A Merkle root alone does
    # not commit to public timing, upstream payer restrictions or the payout.
    before, after = drop.canonical(first), drop.canonical(second)
    status = 0 if original == candidate else 2 if before == after else 3
    request_changes = sorted(key for key in first['request']
                             if drop.canonical(first['request'][key]) !=
                             drop.canonical(second['request'][key]))
    return status, dict(
        result={0: 'identical', 2: 'serialization_only', 3: 'review_changed'}[status],
        original_sha256=original_sha256, candidate_sha256=digest(candidate),
        same_merkle_root=first['allowlist_root'] == second['allowlist_root'],
        same_review_hash=first['review_hash'] == second['review_hash'],
        changed_request_fields=request_changes, raw_pin_matches=status == 0,
        ready_for_submission=False, production_approved=False)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Refused('Invalid arguments. See --help.')


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    for name in ('source-capsule', 'original', 'candidate'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--original-sha256', required=True)
    try:
        args = parser.parse_args()
        capsule = args.source_capsule.resolve(strict=True)
        drop = load(capsule)
        paths = (args.original, args.candidate)
        before, after = (read(p, drop.MAX_OUTPUT) for p in paths)
        status, result = compare(drop, capsule, before, args.original_sha256, after)
        if read(args.original, drop.MAX_OUTPUT) != before or read(args.candidate, drop.MAX_OUTPUT) != after:
            raise Refused('Files changed during review.')
    except Refused as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit('Review refused. Check the trusted RC1 assembly and both files.')
    print(json.dumps(result, sort_keys=True))
    return status


if __name__ == '__main__':
    sys.exit(main())
