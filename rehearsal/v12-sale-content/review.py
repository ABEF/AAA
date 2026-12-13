"""Verify the three new V12 sale receipts and export the public, ordinal-only assignment table."""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import content
from content import HERE, ROOT, record, need, bundle
import screen
from fixture import load
from zzz_ops import deployment_plan as d


def verify(args):
    control = ROOT / "evidence/v12-guard-graph-20261213"
    gas = load(control/"GAS.json", "f08a833c53bd536027940b44a51eb7c2636712887ac4c9051821d1e53a74b679")
    src = args.bundle/"CONTENT.json"
    pack = bundle._json(src.read_bytes())
    proof = bundle._json((args.render/"RENDER.json").read_bytes())
    sale = bundle._json((args.sale/"SALE.json").read_bytes())
    catalog = content.catalogue()
    raw = bundle.encoded(catalog)
    need(pack["website_revision"] == content.WEBSITE and pack["website_tree"] == content.TREE
         and pack["source_manifest_sha256"] == content.MANIFEST and pack["artwork_states"] == 2784
         and pack["catalog_sha256"] == bundle.digest(raw) and (args.bundle/"packed-catalog.json").read_bytes() == raw
         and pack["archive_files_verified"] == 5571 and pack["git_blobs"] == 5569
         and not pack["pinned"] and not pack["uploaded"] and pack["root_cid"] is None, "Content receipt")
    with (args.bundle/"content-bundle/popl-artwork-ipfs.tar.gz").open("rb") as f:
        need(hashlib.file_digest(f, "sha256").hexdigest() == pack["archive_sha256"], "Archive bytes")
    need(catalog["artworkOrderHash"] == pack["artwork_order_hash"] == proof["artwork_order_hash"]
         and proof["anchor"] == gas["anchor"] and proof["root"] == gas["reloaded_root"]
         and proof["graph_sha256"] == sale["graph_sha256"] == screen.GRAPH_SHA
         and proof["token_uri_stages"] == dict(activated=999,dormant=1)
         and proof["ordinal_getters"] == proof["preview_exited"] == proof["preview_unavailable"] == 1000
         and proof["preview_evolutions"] == 4000 and proof["distinct_images"] == 2168, "Render coverage")
    need(sale["seadrop_runtime"] == d.SEADROP_HASH and sale["fee_bps"] == 250
         and sale["opening_checked_offsets_s"] == [3599,3600,3601]
         and sale["submitted_calls"] == 0 and not sale["authenticated_checkout"]
         and not sale["deployment"] and not sale["sealing"], "Sale identity")
    need(Counter(row["stage"] for row in sale["positive_branches"]) == {1:2,2:3,3:3}, "Settlement coverage")
    for row in sale["positive_branches"]:
        gross = 0 if row["stage"] == 1 else row["quantity"] * 50_000_000_000_000_000
        need(gross == int(row["gross_wei"]) == int(row["creator_wei"]) + int(row["fee_wei"])
             and gross//40 == int(row["fee_wei"]), "Settlement totals")
    groups = {
        "0x13da22f2": "early-team expired-team early-allow expired-allow early-public expired-public",
        "0x0d35e921": "paid-team allow-price-1 allow-price1 public-price-1 public-price1",
        "0x08c379a0": "creator-rejects fee-rejects",
        "0xedc01273": "second-allow cumulative-limit",
        "0x09bde339": "invalid-proof", "0x64a0ae92": "nonreceiver", "0xbaf3f0f7": "reserved-team",
        "0x1fe7da08": "unapproved-payer", "0xf477d26f": "wrong-recipient"}
    need({k:v for v,labels in groups.items() for k in labels.split()} == sale["rollback_checks"],
         "Changed rejection class")
    out = args.output.resolve()
    out.mkdir(exist_ok=False)
    for name,value in (("SALE",sale),("CONTENT",pack),("RENDER",proof)):
        record(out/(name+".json"), value)
    rows = ["mint_ordinal,rarity,royalty_weight_after_activation,artwork_base"]
    for i,base in enumerate(catalog["ordinalBaseNames"],1):
        rarity = base.rsplit("-",1)[1]
        rows.append(f"{i},{rarity.title()},{bundle.RARITIES.index(rarity)+1},{base}")
    with (out/"ORDER.csv").open("xb") as f:
        f.write(("\n".join(rows)+"\n").encode("ascii"))
    files = [HERE/name for name in ("checkout.py","content.py","render.py","review.py")]
    files += [ROOT/"scripts/prepare_ipfs_bundle.py", ROOT/"profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol",
              ROOT/"zzz_ops/opensea_drop.py", ROOT/"zzz_ops/preseal_plan.py", control/"INDEX.json",
              ROOT/"rehearsal/v12-guard-graph/rights.py", ROOT/"rehearsal/v12-guard-graph/screen.py"]
    record(out/"INDEX.json", dict(
        profile="fixed-artwork-20261212 plus guarded LP pair",
        baseline="5e0d6a7172dae493bc46fa588dc9e07b9349595f",
        files_sha256={p.name:bundle.digest(p.read_bytes()) for p in out.iterdir()},
        source_sha256={p.relative_to(ROOT).as_posix():bundle.digest(p.read_bytes()) for p in files},
        coverage=["CONTENT checks Git-bound asset bytes and a private archive. ORDER.csv is 1-based.",
                  "RENDER has 1000 actual synthetic-state tokenURI reads plus 6000 stateless previews. Network count excludes owned loopback.",
                  "SALE has eight positive branches and twenty rollbacks via direct simulations. Fee and payer are synthetic.",
                  "Twenty team reservations, five hundred allowlist entries. The separate 998/2/0 stress leaves exactly one public rollover slot."],
        missing=["OpenSea publication and authenticated checkout", "Actual fees, addresses, wallets, delivery, CID and external rendering"],
        production_approved=False, public_transactions=0, deployment=False, sealing=False))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle","render","sale","output"):
        cli.add_argument("--"+name,type=Path,required=True)
    verify(cli.parse_args())
