"""Verify inactive V12 source bytes against an independently supplied SHA-256 pin.

No candidate imports, network, journal or configuration access. This checks only
the named files. Run it from a trusted checkout against a stopped, private tree.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat


EVIDENCE = Path(__file__).resolve().parents[2] / "evidence"
RELEASES = {
    "56a71ced9f97ad821db0c7d67f72ccc42aeb05ee8950c0c141d964fd0eaefc71": "v12-keeper-wakeup-20261231",
    "5214f1719e1cb9a5a566f8d1ecdc2de3cb4401ac3a0adb32ce5834f4fad3fc08": "v12-keeper-maturity-20261231",
    "e56d75b5fe036492986aaf85025b90c5828d2f454ea04bf08590b7ba8eebe437": "v12-keeper-faults-20261214",
    "268eb761bc9e924a57fe1250b9709118b32aa4d84db3cccf07ef40e816f155f7": "v12-keeper-20261213",
    "5ba6e332f54d8b8a6abb2f4e730a81e67fbd4f3955cacd9151d036c7b2fc929c": "v12-continuity-20261214",
}
LIMIT = 16 * 1024 * 1024


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(root, expected):
    # A release is selected by an independent digest, never by directory
    # recency or whatever files were found in the candidate checkout.
    index = EVIDENCE / RELEASES[expected] / "INDEX.json"
    manifest = json.loads(index.read_bytes())["keeper_sources"]
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    if not isinstance(manifest, dict) or len(manifest) != 38 or digest(encoded) != expected:
        raise ValueError("Unreviewed release")
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ValueError("Expected an inactive directory")
    remaining = LIMIT
    for name, pin in manifest.items():
        if not re.fullmatch(r"(keeper|zzz_ops|scripts)/[A-Za-z0-9_-]+\.py", name):
            raise ValueError("Unexpected source path")
        path = root / name
        if not stat.S_ISDIR(path.parent.lstat().st_mode) or not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError("Expected regular release files")
        with path.open("rb") as stream:
            raw = stream.read(remaining + 1)
        remaining -= len(raw)
        if remaining < 0 or digest(raw) != pin:
            raise ValueError("Release content or size differs")
    return {"source_count": len(manifest), "source_set_sha256": expected,
            "approval": False, "scope": "named source files only"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--source-set-sha256", required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.root, args.source_set_sha256), sort_keys=True))
    except (OSError, KeyError, TypeError, ValueError):
        parser.exit(1, "Release verification failed. Preserve the original and inspect offline.\n")
