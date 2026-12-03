import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "BatchVRF.sol"
COMPILER = Path("C:/Users/Ali/.codex/visualizations/2026/10/14/01a13899-2be7-76f2-a5d0-72e4804c67b9/toolchain-0.8.26/solc.exe")
SOURCE_SHA = "e8b4ab10e4471aa3523f3028c3f88351ef55ec8c05dc48b1c52489006dfe11c2"
COMPILER_SHA = "537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write(path, value):
    with path.open("xb") as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2).encode() + b"\n")

def main():
    raw = SOURCE.read_bytes()
    assert sha(raw) == SOURCE_SHA and b"\r" not in raw
    assert sha(COMPILER.read_bytes()) == COMPILER_SHA
    out = ROOT / "vrf-compile-001"
    out.mkdir()
    settings = {
        "evmVersion": "cancun", "viaIR": True,
        "optimizer": {"enabled": True, "runs": 1, "details": {"yul": False}},
        "outputSelection": {"*": {"*": ["abi", "evm.bytecode.object", "evm.deployedBytecode.object", "metadata"]}},
    }
    write(out / "compiler-input.json", {"language": "Solidity", "sources": {"BatchVRF.sol": {"content": raw.decode()}}, "settings": settings})
    begin = time.monotonic()
    with (out / "compiler-input.json").open("rb") as inp, (out / "compiler-output.json").open("xb") as stdout, (out / "stderr.txt").open("xb") as stderr:
        process = subprocess.Popen([str(COMPILER), "--standard-json"], stdin=inp, stdout=stdout, stderr=stderr)
        write(out / "PID.json", {"pid": process.pid, "observed_UTC": datetime.datetime.now(datetime.timezone.utc).isoformat()})
        try:
            code = process.wait(timeout=45)
        except BaseException:
            process.kill()
            process.wait(timeout=5)
            raise
    parsed = json.loads((out / "compiler-output.json").read_bytes())
    errors = [item for item in parsed.get("errors", []) if item.get("severity") == "error"]
    assert code == 0 and not errors, (code, errors)
    contract = parsed["contracts"]["BatchVRF.sol"]["Q03BatchVRF20261203"]
    creation = contract["evm"]["bytecode"]["object"]
    runtime = contract["evm"]["deployedBytecode"]["object"]
    artifact = {"kind": "private_controlled_batch_vrf", "contract": "Q03BatchVRF20261203", "source_sha256": SOURCE_SHA,
                "compiler_sha256": COMPILER_SHA, "abi": contract["abi"], "creation": "0x" + creation, "runtime": "0x" + runtime,
                "creation_bytes": len(creation)//2, "runtime_bytes": len(runtime)//2}
    write(out / "VRF_ARTIFACT.json", artifact)
    result = {"schema": 1, "kind": "private_interfaces_only_batch_vrf_compile", "pass": True, "source_sha256": SOURCE_SHA,
              "source_unchanged": sha(SOURCE.read_bytes()) == SOURCE_SHA, "compiler_sha256": COMPILER_SHA,
              "compiler_input_sha256": sha((out / "compiler-input.json").read_bytes()),
              "compiler_output_sha256": sha((out / "compiler-output.json").read_bytes()), "artifact_sha256": sha((out / "VRF_ARTIFACT.json").read_bytes()),
              "creation_bytes": len(creation)//2, "runtime_bytes": len(runtime)//2, "elapsed_seconds": time.monotonic()-begin,
              "exit_code": code, "errors": errors, "settings": settings, "observed_UTC": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "production_contracts_compiled": False, "tests_or_EVM_run": False, "production_approved": False}
    write(out / "RESULT.json", result)
    print(json.dumps(result, sort_keys=True))

if __name__ == "__main__":
    main()
