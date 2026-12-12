"""Check literal selector shapes in the new E18 probe against admitted artifacts."""

import ast
import gzip
import json
import re
import sys
from pathlib import Path


COMPILER = Path(sys.argv[1])
PROBES = Path(sys.argv[2])


def signature(record):
    def field(item):
        value = item["type"]
        if value.startswith("tuple"):
            value = "(" + ",".join(map(field, item["components"])) + ")" + value[5:]
        return value

    return record["name"] + "(" + ",".join(map(field, record["inputs"])) + ")"


with gzip.open(COMPILER, "rt", encoding="utf-8") as file:
    compiled = json.load(file)
known = {
    signature(item): len(item.get("outputs", ()))
    for contracts in compiled["contracts"].values()
    for contract in contracts.values()
    for item in contract.get("abi", ())
    if item["type"] in {"function", "error", "event"}
}
used = set()
for path in (PROBES / "handoff_rights.py", PROBES / "handoff_steps.py"):
    for node in ast.walk(ast.parse(path.read_bytes())):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and re.fullmatch(r"\w+\([\w,\[\]]*\)", node.value):
            used.add(node.value)
missing = sorted(used - known.keys())
print(json.dumps({"literal_count": len(used), "missing": missing}, indent=2))
assert not missing
