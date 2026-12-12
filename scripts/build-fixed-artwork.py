#!/usr/bin/env python3
"""Compile the isolated fixed-artwork source capsule. No deployment or EVM use."""

import argparse
import gzip
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from zzz_ops.function_reference import _constructor_bounds

BASE = ROOT / "evidence/activation-q03-20261202/build"
REFERENCE_INPUT_SHA = "5937ca7e8b735d983ee70af06676675536ce6be016437af30a7459707a105189"
REFERENCE_GATES_SHA = "a662db79f6bfcb600e3e200dbf216915e5a5709e7ad14b34901178f76cf4ce69"
MANIFEST_SHA = "ab1bcdcf3bb1b1effb1967e6d3e53a2bf4271f70d8b76b25d99951ffda91b5d0"
REVISION = "7b55c8900f657e29416c887f8223673b128081e9"
PROFILE = "fixed-artwork-20261212"
SOLC_WINDOWS_SHA = "537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67"
CONTROLS = ("foundry.toml", "package.json", "package-lock.json", "scripts/install-deps.sh")
FIXED_LIBRARY = "src/libraries/ZZZFixedArtwork.sol"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pinned(path, digest):
    raw = path.read_bytes()
    if sha(raw) != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def execution_environment(solc):
    # Keep launch credentials, provider URLs and chain settings outside the compiler environment.
    allowed = {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT", "TEMP", "TMP", "USERPROFILE",
               "LOCALAPPDATA", "APPDATA", "PROGRAMDATA", "LANG", "LC_ALL"}
    environment = {name: value for name, value in os.environ.items() if name.upper() in allowed}
    environment["PATH"] = str(solc.parent) + os.pathsep + os.defpath
    return environment


def size_evidence(start, input_bytes, output_bytes, prior):
    compiled = json.loads(output_bytes)
    names = set(start["compiler_content_sha256"])
    if set(compiled["sources"]) != names:
        raise ValueError("Compiler returned an unexpected source inventory")
    objects = {(source, name): obj for source, contracts in compiled["contracts"].items()
               if source.startswith("src/") for name, obj in contracts.items()
               if obj["evm"]["bytecode"]["object"]}
    expected = {(row["path"], row["name"]) for row in prior["gates"]}
    if set(objects) != expected | {(FIXED_LIBRARY, "ZZZFixedArtwork")}:
        raise ValueError("Compiled object inventory differs from the fixed artwork build")

    gates = []
    for (source, name), obj in sorted(objects.items()):
        bounds = _constructor_bounds(obj["abi"])
        runtime = len(obj["evm"]["deployedBytecode"]["object"]) // 2
        creation = len(obj["evm"]["bytecode"]["object"]) // 2
        gates.append({
            "path": source, "name": name, "minimum_args": bounds["minimum_argument_bytes"],
            "constructor_types": bounds["types"], "static_argument_bytes": bounds["static_argument_bytes"],
            "dynamic_constructor_exact_argument_qualification_required": bounds["requires_exact_arguments"],
            "runtime": runtime, "creation": creation, "runtime_margin": 24576 - runtime,
            "maximum_total_argument_bytes": 49152 - creation, "runtime_ok": runtime <= 24576,
            "creation_ok": creation + bounds["minimum_argument_bytes"] <= 49152,
        })
    refused = [f"{row['name']} runtime {row['runtime']} creation {row['creation']}" for row in gates
               if not row["runtime_ok"] or not row["creation_ok"]]
    if refused:
        raise ValueError("Normal size gate failed: " + ", ".join(refused))
    project = {name: pin for name, pin in start["compiler_content_sha256"].items() if name.startswith("src/")}
    dependencies = {name: pin for name, pin in start["compiler_content_sha256"].items() if name not in project}
    return {
        "schema": 1, "all_pass": True, "all_49_size_pass": True, "errors": [],
        "settings": start["settings"], "gates": gates,
        "source_sha256": project, "dependency_source_sha256": dependencies,
        "build_input_sha256": start["normal_build_control_sha256"],
        "compiler_content_sha256": start["compiler_content_sha256"],
        "compiler_input_sha256": sha(input_bytes), "compiler_output_sha256": sha(output_bytes),
        "source_count": len(names), "compiled_source_count": len(names),
        "solc_executable_sha256": start["compiler_sha256"], "solc_exit_code": 0,
        "closed_input_inventory": True, "unchanged_before_build": True,
        "unchanged_during_build": True, "solc_executable_unchanged": True,
        "unexpected_implicit_sources": [], "missing_compiled_sources": [],
        "unchanged_tests_rerun": 0, "production_approved": False,
    }


def compile_capsule(capsule, solc, output):
    template = json.loads(gzip.decompress(read_pinned(BASE / "compiler-input.json.gz", REFERENCE_INPUT_SHA)))
    prior = json.loads(read_pinned(BASE / "normal-size-evidence.json", REFERENCE_GATES_SHA))
    expected_names = set(template["sources"]) | {FIXED_LIBRARY}
    manifest_path = ROOT / "profiles/fixed-artwork/manifest.json"
    manifest = json.loads(read_pinned(manifest_path, MANIFEST_SHA))
    reviewed = {row["path"]: row["sha256"] for row in manifest["files"]}
    if set(reviewed) - set(CONTROLS) - {"test/FixedArtworkMint.t.sol"} != expected_names:
        raise ValueError("Fixed artwork compiler source closure differs from the frozen build")
    if len(expected_names) != 101 or manifest.get("base_revision") != REVISION:
        raise ValueError("Unexpected fixed artwork source profile")
    sources = {name: read_pinned(capsule / name, reviewed[name]).decode("utf-8")
               for name in sorted(expected_names)}
    if {p.relative_to(capsule).as_posix() for p in (capsule / "src").rglob("*.sol")} != {
            name for name in sources if name.startswith("src/")}:
        raise ValueError("Unexpected project source in the capsule")
    controls = {name: sha(read_pinned(capsule / name, reviewed[name])) for name in CONTROLS}
    template["sources"] = {name: {"content": sources[name]} for name in template["sources"]}
    template["sources"][FIXED_LIBRARY] = {"content": sources[FIXED_LIBRARY]}
    compiler_hash = sha(solc.read_bytes())
    if compiler_hash != SOLC_WINDOWS_SHA:
        raise ValueError("Use the reviewed Windows solc 0.8.26 executable")

    output.mkdir(exist_ok=False)
    original_input = json.dumps(template, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    captured = subprocess.run([str(solc), "--standard-json"], input=original_input, capture_output=True,
                              env=execution_environment(solc), cwd=output, timeout=600, check=False)
    (output / "stderr.txt").write_bytes(captured.stderr)
    (output / "compiler-input.json.gz").write_bytes(gzip.compress(original_input, mtime=0))
    (output / "compiler-output.json.gz").write_bytes(gzip.compress(captured.stdout, mtime=0))
    result = json.loads(captured.stdout)
    errors = [row for row in result.get("errors", ()) if row["severity"] == "error"]
    if captured.returncode or errors:
        raise ValueError("Normal compiler refused:\n" + "\n".join(row["formattedMessage"] for row in errors))
    start = {
        "schema": 1, "candidate_build_id": PROFILE, "baseline": REVISION,
        "compiler_content_sha256": {name: reviewed[name] for name in sorted(expected_names)},
        "normal_build_control_sha256": controls, "compiler_sha256": compiler_hash,
        "input_sha256": sha(original_input), "settings": template["settings"],
    }
    for name in (*expected_names, *CONTROLS):
        read_pinned(capsule / name, reviewed[name])
    read_pinned(solc, compiler_hash)
    report = size_evidence(start, original_input, captured.stdout, prior)
    save(output / "START.json", start)
    save(output / "normal-size-evidence.json", report)
    print(f"{PROFILE}: {len(sources)} sources compiled, {len(report['gates'])} normal size gates passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capsule", type=Path, required=True)
    parser.add_argument("--solc", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    compile_capsule(args.capsule.resolve(strict=True), args.solc.resolve(strict=True), args.output.resolve())


if __name__ == "__main__":
    main()
