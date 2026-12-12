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
from zzz_ops.deployment_plan import FIXED_ARTWORK_BUILD_PROFILE as PROFILE, MAX_BUILD, trusted_build
from zzz_ops.function_reference import _constructor_bounds

BASE = ROOT / "evidence/activation-q03-20261202/build"
REFERENCE_INPUT_SHA = "5937ca7e8b735d983ee70af06676675536ce6be016437af30a7459707a105189"
REFERENCE_GATES_SHA = "a662db79f6bfcb600e3e200dbf216915e5a5709e7ad14b34901178f76cf4ce69"
MANIFEST_SHA = "ab1bcdcf3bb1b1effb1967e6d3e53a2bf4271f70d8b76b25d99951ffda91b5d0"
REVISION = "7b55c8900f657e29416c887f8223673b128081e9"
SOLC_WINDOWS_SHA = "537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67"
CONTROLS = ("foundry.toml", "package.json", "package-lock.json", "scripts/install-deps.sh")
FIXED_LIBRARY = "src/libraries/ZZZFixedArtwork.sol"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pinned(path, digest, limit=512 * 1024):
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"Expected regular in-place file: {path.name}")
    size = path.stat().st_size
    if not 0 < size <= limit:
        raise ValueError(f"File outside size bounds: {path.name}")
    with path.open("rb") as stream:
        raw = stream.read(size + 1)
    if len(raw) != size or sha(raw) != digest:
        raise ValueError(f"Hash mismatch: {path.name}")
    return raw


def compiler_sources(capsule, expected_names, reviewed):
    """Recheck the complete compiler source set at both ends of a reproduction."""
    found = {p.relative_to(capsule).as_posix() for directory in ("src", "node_modules")
             for p in (capsule / directory).rglob("*.sol")}
    if found != expected_names:
        raise ValueError("Unexpected compiler source inventory in the capsule")
    sources = {name: read_pinned(capsule / name, reviewed[name]).decode("utf-8")
               for name in sorted(expected_names)}
    for name in CONTROLS:
        read_pinned(capsule / name, reviewed[name])
    return sources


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
    # A same-size object can have different behavior. Reproduction requires the
    # exact reviewed standard JSON streams, independent of gzip library metadata.
    spec = trusted_build(PROFILE)
    gates_file = spec["gates"]
    directory = ROOT / spec["directory"]
    reviewed = json.loads(read_pinned(directory / gates_file, spec["files"][gates_file]))
    if start != json.loads(read_pinned(directory / "START.json", spec["files"]["START.json"])):
        raise ValueError("Build identity differs from reviewed V12")
    input_hash, output_hash = sha(input_bytes), sha(output_bytes)
    if input_hash != reviewed["compiler_input_sha256"] or start["input_sha256"] != input_hash:
        raise ValueError("Compiler input differs from reviewed V12")
    if output_hash != reviewed["compiler_output_sha256"]:
        raise ValueError("Compiler output differs from reviewed V12")
    compiled = json.loads(output_bytes)
    if any(row["severity"] == "error" for row in compiled.get("errors", ())):
        raise ValueError("Compiler reported errors. Keep this output separate for diagnosis.")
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
    result = {
        "schema": 1, "all_pass": True, "all_49_size_pass": True, "errors": [],
        "settings": start["settings"], "gates": gates,
        "source_sha256": project, "dependency_source_sha256": dependencies,
        "build_input_sha256": start["normal_build_control_sha256"],
        "compiler_content_sha256": start["compiler_content_sha256"],
        "compiler_input_sha256": input_hash, "compiler_output_sha256": output_hash,
        "source_count": len(names), "compiled_source_count": len(names),
        "solc_executable_sha256": start["compiler_sha256"], "solc_exit_code": 0,
        "closed_input_inventory": True, "unchanged_before_build": True,
        "unchanged_during_build": True, "solc_executable_unchanged": True,
        "unexpected_implicit_sources": [], "missing_compiled_sources": [],
        "unchanged_tests_rerun": 0, "production_approved": False,
    }
    if result != reviewed:
        raise ValueError("Generated size evidence differs from reviewed V12")
    return result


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
    sources = compiler_sources(capsule, expected_names, reviewed)
    controls = {name: reviewed[name] for name in CONTROLS}
    template["sources"] = {name: {"content": sources[name]} for name in template["sources"]}
    template["sources"][FIXED_LIBRARY] = {"content": sources[FIXED_LIBRARY]}
    read_pinned(solc, SOLC_WINDOWS_SHA, MAX_BUILD)

    output.mkdir(exist_ok=False)
    original_input = json.dumps(template, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    captured = subprocess.run([str(solc), "--standard-json"], input=original_input, capture_output=True,
                              env=execution_environment(solc), cwd=output, timeout=600, check=False)
    (output / "stderr.txt").write_bytes(captured.stderr)
    (output / "compiler-input.json.gz").write_bytes(gzip.compress(original_input, mtime=0))
    (output / "compiler-output.json.gz").write_bytes(gzip.compress(captured.stdout, mtime=0))
    if captured.returncode:
        raise ValueError("Compiler refused. Keep this output separate for diagnosis.")
    start = {
        "schema": 1, "candidate_build_id": PROFILE, "baseline": REVISION,
        "compiler_content_sha256": {name: reviewed[name] for name in sorted(expected_names)},
        "normal_build_control_sha256": controls, "compiler_sha256": SOLC_WINDOWS_SHA,
        "input_sha256": sha(original_input), "settings": template["settings"],
    }
    compiler_sources(capsule, expected_names, reviewed)
    read_pinned(solc, SOLC_WINDOWS_SHA, MAX_BUILD)
    report = size_evidence(start, original_input, captured.stdout, prior)
    save(output / "START.json", start)
    save(output / "normal-size-evidence.json", report)
    print(f"{PROFILE}: exact compiler input/output reproduced, {len(sources)} sources, "
          f"{len(report['gates'])} normal size gates passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capsule", type=Path, required=True)
    parser.add_argument("--solc", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    compile_capsule(args.capsule.resolve(strict=True), args.solc.resolve(strict=True), args.output.resolve())


if __name__ == "__main__":
    main()
