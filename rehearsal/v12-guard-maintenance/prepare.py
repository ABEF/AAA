"""Prepare only the offline CF-DEP-01 guarded maintenance test inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
PINS = "rehearsal/v12-fee-accounting/inputs.json"
PERMIT = "node_modules/@uniswap/v4-periphery/lib/permit2/test/utils/DeployPermit2.sol"
EXECUTOR = "src/ZZZLPPositionExecutor.sol"
OVERLAY = "profiles/v12-principal-debt/" + EXECUTOR
CASES = "rehearsal/v12-guard-maintenance"
TEST = CASES + "/GuardedMaintenance.t.sol"
HARNESS = "test/ReferenceExecutionContext.t.sol"
MOCKS = "test/LiquidityFactualChecks.t.sol"
STAGED_SHA256 = {
    HARNESS: "ac0a9a91ae222196cefb3daceca79cb911b37d1db4bbba3b586486d6a83e5174",
    MOCKS: "86bed7379088afb56c7c6e1f85df7c5c8e518bdf93591c99032b8b85abfbda2e",
}


def read(name, digest):
    with (ROOT / name).open("rb") as stream:
        raw = stream.read(512 * 1024 + 1)
    if len(raw) > 512 * 1024 or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unreviewed source {name}")
    return raw


def fixture():
    pins = json.loads(read(PINS, "22a580952603e9c00b433312b6fa7420a18a7ef3157f2c24b976b0a752970b3d"))["sha256"]
    files = {}
    for name in sorted(pins):
        if name == OVERLAY or name.startswith("rehearsal/"):
            continue
        source = OVERLAY if name == EXECUTOR else name
        files[name] = read(source, pins[source])
    permit = read(PERMIT, "c1a8b89e6c39377490c3c6f7290e9cd40e59c2156333261955feee34a84d4d41")
    runtime, = re.findall(rb'hex"([a-fA-F0-9]+)"', permit)
    # The fixture uses Permit2 through approve and transferFrom only. Install
    # the packaged bytecode before constructing PositionManager and manager.
    base = files[HARNESS].replace(b'permit = new FactualPermit();',
        b'permit = new FactualPermit(); vm.etch(address(permit), hex"' + runtime + b'");')
    # The two original harnesses carry many unrelated tests. This extraction
    # applies only to the exact pinned bytes. Verify both generated hashes.
    for start in reversed(list(re.finditer(rb'(?m)^    function test', base))):
        opening = base.index(b'{', start.start())
        level = 1
        end = opening + 1
        while level:
            level += int(base[end] == 123) - int(base[end] == 125)
            end += 1
        base = base[:start.start()] + base[end:]
    files[HARNESS] = base
    files[MOCKS] = files[MOCKS].split(b'contract FactualPools ')[0]
    for path, digest in STAGED_SHA256.items():
        if hashlib.sha256(files[path]).hexdigest() != digest:
            raise ValueError(f"Unexpected staged bytes for {path}")
    files[TEST] = read(TEST, "bf02d5f2d08ece231ce20c1f9346bd76df3af14b83c1d4906b4b1027c9225192")
    return files


def prepare(destination):
    files = fixture()
    if destination is not None:
        destination.mkdir(mode=0o700, exist_ok=False)
        for name, content in files.items():
            path = destination / name
            path.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
            with path.open("xb") as stream:
                stream.write(content)
    return {
        "files": len(files), "staged": destination is not None, "tests_executed": False, "expected_tests": 2,
        "environment": {"FOUNDRY_TEST": CASES, "FOUNDRY_FFI": "false", "POPL_REFERENCE_EXPORT_PATH": ""},
        "forge_arguments": ["test", "--root", ".", "--offline", "--use", "<pinned-solc-0.8.26>",
                            "--match-contract", "^GuardedMaintenanceTest$", "--match-test", "^testGuardedMaintenance", "-vv"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Verify inputs only")
    mode.add_argument("--output", type=Path, help="New directory under an existing scratch parent")
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(args.output), sort_keys=True))
    except (OSError, ValueError) as error:
        print(f"Fixture refused: {error}", file=sys.stderr)
        sys.exit(1)
