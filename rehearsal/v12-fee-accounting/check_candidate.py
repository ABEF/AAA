"""Offline one-source delta against the authenticated V12 input. No profile adoption."""
import argparse
import gzip
import json
from pathlib import Path
import re
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[2]
build = runpy.run_path(str(ROOT / "scripts/build-fixed-artwork.py"))
from zzz_ops.deployment_plan import Artifacts

SOURCE = "src/ZZZLPPositionExecutor.sol"
PATCH = ROOT / "profiles/v12-principal-debt" / SOURCE
PIN = "f9e6340ec21d6ac6bcd928aec57d7349d6b029c37b29e2761ed94a53d34b8d98"
INPUT = "89951eb7eda45bda9f93a348f93157e31b278873761bd35974f3e923b1dc0141"
OUTPUT = "5002836376d7d36fdc650ad409fff5baf3095d9e7085d784c1edd6deceda15f5"
sha, read = build["sha"], build["read_pinned"]


def compile_delta(args):
    baseline = Artifacts(build_profile=build["PROFILE"], source_capsule=args.source_capsule.resolve())
    solc = args.solc.resolve(strict=True)
    read(solc, build["SOLC_WINDOWS_SHA"], 128 << 20)
    old = baseline.input["sources"][SOURCE]["content"]
    new = read(PATCH, PIN).decode("utf-8")
    if old == new:
        raise ValueError("Missing intended delta")
    baseline.input["sources"][SOURCE]["content"] = new
    raw = json.dumps(baseline.input, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    dest = args.output.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    (dest / "input.json.gz").write_bytes(gzip.compress(raw, mtime=0))
    result = subprocess.run([str(solc), "--standard-json"], input=raw, capture_output=True,
                            env=build["execution_environment"](solc), cwd=dest, timeout=600, check=True)
    read(solc, build["SOLC_WINDOWS_SHA"], 128 << 20)
    read(PATCH, PIN)
    (dest / "output.json.gz").write_bytes(gzip.compress(result.stdout, mtime=0))
    return baseline, raw, result.stdout


def layout(obj):
    # Solc renumbers AST nodes even in unrelated files. Keep slots, labels,
    # offsets, type structure and all array lengths intact.
    def normalize(x):
        if isinstance(x, dict):
            clean = {normalize(k): normalize(v) for k, v in x.items() if k != "astId"}
            if len(clean) != len(x) - int("astId" in x):
                raise ValueError("Ambiguous storage type")
            return clean
        if isinstance(x, list):
            return [normalize(v) for v in x]
        if isinstance(x, str) and x.startswith("t_"):
            return re.sub(r"(t_(?:struct|contract|enum|userDefinedValueType)\([^()]*\))\d+", r"\1", x)
        return x
    return normalize(obj["storageLayout"])


def compare(baseline, raw, result):
    if (sha(raw), sha(result)) != (INPUT, OUTPUT):
        raise ValueError("Unreviewed compiler streams")
    current = json.loads(result)
    if set(current["sources"]) != set(baseline.input["sources"]) or any(
            e["severity"] == "error" for e in current.get("errors", ())):
        raise ValueError("Compiler errors or different source inventory")

    def objects(output):
        return {(path, name): obj for path, group in output["contracts"].items()
                for name, obj in group.items()}
    old, new = objects(baseline.output), objects(current)
    if old.keys() != new.keys():
        raise ValueError("Contract set changed")
    changed = {}
    gates = 0
    for (path, name), obj in new.items():
        prior = old[path, name]
        if obj["abi"] != prior["abi"] or layout(obj) != layout(prior):
            raise ValueError("ABI/storage mismatch: " + name)
        code = obj["evm"]["bytecode"]["object"]
        if not path.startswith("src/") or not code:
            continue
        gates += 1
        init = len(bytes.fromhex(code))
        runtime = len(bytes.fromhex(obj["evm"]["deployedBytecode"]["object"]))
        minimum = build["_constructor_bounds"](obj["abi"])["minimum_argument_bytes"]
        if runtime > 24576 or init + minimum > 49152:
            raise ValueError("Size gate failed: " + name)
        if code != prior["evm"]["bytecode"]["object"]:
            changed[name] = dict(runtime=runtime, runtime_margin=24576-runtime, creation=init,
                                 minimum_args=minimum, creation_margin=49152-init-minimum,
                                 runtime_changed=(obj["evm"]["deployedBytecode"]["object"] !=
                                                  prior["evm"]["deployedBytecode"]["object"]))
    if gates != baseline.normal_size_gates or set(changed) != {"ZZZLPPositionExecutor", "ZZZLiquidityManager"}:
        raise ValueError("Unexpected deployment delta")
    return dict(base=baseline.profile, source=SOURCE, delta_sha256=PIN, input_sha256=INPUT,
                output_sha256=OUTPUT, solc_sha256=build["SOLC_WINDOWS_SHA"],
                abi_and_storage_comparisons=len(new), runtime_and_minimum_creation_gates=gates,
                changed=changed, deployment_profile_admitted=False, production_approved=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("--source-capsule", "--solc", "--output"):
        parser.add_argument(key, required=True, type=Path)
    args = parser.parse_args()
    build["save"](args.output / "comparison.json", compare(*compile_delta(args)))
