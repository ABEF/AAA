"""Stage only the pinned CF-DEP-01 test fixtures. No Forge, RPC or signing here.

These use the older local mint/admission harness with matched LP sources.
Keep this output separate from all deployable capsules and operating data.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS = "22a580952603e9c00b433312b6fa7420a18a7ef3157f2c24b976b0a752970b3d"
EXECUTOR = "src/ZZZLPPositionExecutor.sol"
OVERLAY = "profiles/v12-principal-debt/" + EXECUTOR
CASES = "rehearsal/v12-fee-accounting/"
ARITHMETIC = CASES + "FeeDebtBoundary.t.sol"
GUARDED = CASES + "GuardedFeeSettlementBoundary.t.sol"

# The old characterization must never pass as the regression for the correction.
SELECTORS = {
    "historical": ("^FeeSettlementBoundaryTest$", "^testCFDep", 3),
    "guarded": ("^(GuardedFeeSettlementBoundaryTest|FeeSettlementBoundaryTest)$",
                "^test(Guarded|CFDepHarvestBefore|CFDepLateNative)", 4),
    "math": ("^FeeDebtBoundaryTest$", "^testCFDep", 1),
}


def checked(path, expected, limit):
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unreviewed source bytes for {path.name}")
    return raw


def fixture(profile):
    pins = json.loads(checked(HERE / "inputs.json", PINS, 65536))
    hashes = pins["sha256"]
    if profile == "math":
        names = set(pins["math_files"])
    else:
        names = set(hashes) - {OVERLAY, ARITHMETIC}
        if profile == "historical":
            names.remove(GUARDED)
    files = {}
    for name in sorted(names):
        source = OVERLAY if profile == "guarded" and name == EXECUTOR else name
        files[name] = checked(ROOT / source, hashes[source], 512 * 1024)
    return files


def prepare(profile, destination):
    files = fixture(profile)
    if destination is not None:
        # Validate all inputs before reserving a new directory. No in-place repair.
        destination.mkdir(mode=0o700, exist_ok=False)
        for name, raw in files.items():
            path = destination / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(raw)
    contract, method, count = SELECTORS[profile]
    env = {"FOUNDRY_TEST": CASES.rstrip("/"), "FOUNDRY_FFI": "false", "POPL_REFERENCE_EXPORT_PATH": ""}
    if profile == "math":
        env.update(FOUNDRY_SRC="empty-src", FOUNDRY_SCRIPT="empty-script")
    return {"fixture": profile, "files": len(files), "staged": destination is not None,
            "tests_executed": False, "expected_tests": count, "environment": env,
            "forge_arguments": ["test", "--root", ".", "--offline", "--use", "<pinned-solc-0.8.26>",
                                "--match-contract", contract, "--match-test", method, "-vv"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=SELECTORS)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Verify inputs only")
    mode.add_argument("--output", type=Path, help="New test directory under an existing scratch parent")
    args = parser.parse_args()
    try:
        result = prepare(args.profile, args.output)
    except (OSError, ValueError) as error:
        print(f"Fixture refused: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
