"""Verify preserved sources and generate a bounded offline qualification bracket."""

import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / "cache-claim-fullgraph"
EXPECTED = "f814465b45ebd6a092dac7209b006e71b31f0fa2"
PROTECTED = {
    "reports/source-checks.json": "049dca6943d06ba63de682dc8cdec2cf3935af1dc2e5479e9f3cf14e1af793c4",
    "scripts/run-fork-checks.py": "875d27fb56963d92e6e7ec25b9f296b5559b830e007ad411afb856f0f0226f1b",
    "tests_python/test_fork_runner.py": "6d50a612ec490ec0f3754d930ac6610173d96d0a684bbc5e4894eaedf4d9abc9",
    "tests_python/test_frontend_history.py": "361f6a56153a4b3041b5b6f7eaaf399fea063bae9f46299da71397a08540c7eb",
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, timeout=30).splitlines()


def load(path):
    return json.loads(path.read_bytes())


def main():
    head = git("rev-parse", "HEAD")[0]
    assert head == EXPECTED and git("branch", "--show-current") == ["main"]
    earlier = load(ROOT / "evidence/q03-faults-20261211/FINAL_SCOPE_AND_PRESERVATION.json")
    sources = earlier["normal_source_pins"]
    controls = earlier["build_control_pins"]
    assert len(sources) == 100 and len(controls) == 4
    assert all(sha(ROOT / name) == pin for name, pin in {**sources, **controls, **PROTECTED}.items())
    code = ["src", "keeper", "frontend_api", "zzz_ops", "scripts", "tests_python", "test", ".github"]
    source_changes = git("diff", "--name-only", EXPECTED, "--", *code)
    assert set(source_changes) <= PROTECTED.keys(), source_changes
    refs = {}
    for folder in ("q03-fullgraph-20261203", "q03-faults-20261211"):
        path = ROOT / "evidence" / folder / "INDEX.json"
        manifest = load(path)
        for row in manifest["artifacts"]:
            artifact = path.parent / row["path"]
            assert artifact.stat().st_size == row["bytes"] and sha(artifact) == row["sha256"], artifact
        refs[folder] = {"index_sha256": sha(path), "artifacts": len(manifest["artifacts"])}
    data = {"schema": 1, "baseline": head, "normal_sources": len(sources), "build_controls": len(controls),
            "normal_source_pins": sources, "build_control_pins": controls,
            "protected_worktree_pins": PROTECTED, "earlier_evidence_byte_exact": refs,
            "offline_only": True, "task_production_source_changes": []}
    path = PRIVATE / "root/PRESERVATION.json"
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({"pass": True, "preservation_sha256": sha(path),
                      "verified_normal_sources": 100, "verified_prior_evidence_packages": 2}))


if __name__ == "__main__":
    main()
