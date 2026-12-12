"""Prepare a fresh isolated V12 handoff test tree. Never invokes Forge or any network."""

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ASSISTING_FILES = (
    "test/fixtures/VerifiedSeaDropV1.sol",
    "test/mocks/Mocks.sol",
    "test/helpers/AccountingExecutionFixture.sol",
    "test/helpers/CanonicalFixture.sol",
    "test/helpers/CanonicalNativeVenue.sol",
    "test/helpers/DualOracleFixture.sol",
    "test/helpers/PortfolioFixture.sol",
    "node_modules/@openzeppelin/contracts/token/ERC20/ERC20.sol",
)
# The additional files are test-only. Normalize line endings for their pin,
# never for the 106 exact-source capsule files supplied by the assembler.
ASSISTING_SHA256 = "7a09193898a42d5fdfe6a4b7c51c8f02bdaa83abe6613c0ffc3a4fc2f23dc869"
TEST = "FixedArtworkHandoff.t.sol"


def prepare(output):
    support = [ROOT / path for path in ASSISTING_FILES]
    support.extend((ROOT / "lib/forge-std/src").rglob("*.sol"))
    if len(support) != 36:
        raise ValueError("Missing or unexpected fixture support")
    files = {}
    pins = []
    for path in support:
        if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size > 512 * 1024:
            raise ValueError("Unexpected fixture input")
        name = path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        files[name] = data
        pins.append(name + ":" + hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest())
    if hashlib.sha256("\n".join(sorted(pins)).encode()).hexdigest() != ASSISTING_SHA256:
        raise ValueError("V12 fixture support changed. Review dependencies before adopting a new pin.")
    files["test/" + TEST] = (HERE / TEST).read_bytes()
    # The stock assembler exclusively reserves the new root and verifies
    # the complete frozen source before these additional test imports.
    subprocess.run([sys.executable, str(ROOT / "scripts/prepare-fixed-artwork-source.py"),
                    "--output", str(output)], check=True, timeout=60)
    for name, data in files.items():
        target = output / name
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open("xb") as stream:
            stream.write(data)
    print("V12 handoff fixture ready. Test SHA-256:", hashlib.sha256(files["test/" + TEST]).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Fresh disposable test directory")
    prepare(parser.parse_args().output)
