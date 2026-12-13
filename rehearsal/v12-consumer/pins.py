"""Independent identity pins for the synthetic original V12 fixture. Never use as a live manifest."""
from pathlib import Path
import hashlib
import json
import sys
import argparse

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT),str(ROOT/"rehearsal/v12-guard-graph")]
from rights import _order
from zzz_ops.abi import keccak256


def export(folder):
    raw=(folder/"private.json").read_bytes()
    fixture=json.loads(raw)
    vault=3
    table={}
    for ordinal,packed in enumerate(_order(),1):
        message=b"".join(v.to_bytes(32,"big") for v in (31337,vault,ordinal))
        token=str(int.from_bytes(keccak256(message),"big"))
        table[token]=dict(ordinal=ordinal,traits=dict(rarity=("Commun","Rare","Legendary")[packed>>11],
                          palette=packed>>5 & 63,pattern=packed>>3 & 3))
    if len(table)!=1000 or set(table)!=set(fixture["expected"]["ids"]):
        raise ValueError("Original namespace mismatch")
    with (folder/"checkpoint.json").open("rb") as f:
        checkpoint=hashlib.file_digest(f,"sha256").hexdigest()
    pin=dict(**fixture["pin"],access=f"0x{1:040x}",vault=f"0x{vault:040x}",artwork=table,
             checkpoint=checkpoint,lpAssets=fixture["expected"]["lpAssets"],royaltyAssets=fixture["expected"]["royaltyAssets"])
    with (folder/"pins.json").open("x", encoding="ascii") as f:
        json.dump(dict(pin=pin, sha256=hashlib.sha256(raw).hexdigest()),f,sort_keys=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    export(cli.parse_args().folder.resolve())
