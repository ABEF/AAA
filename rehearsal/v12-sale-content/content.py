"""Pin every selected ordinal and every publishable artwork to the reviewed website tree."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(HERE.parent / "v12-guard-graph")]
import prepare_ipfs_bundle as bundle
import screen
from fixture import need, record
from rights import _order, ORDER_HASH

WEBSITE = "b3c01e2f68be546c64f10be6915f3d13ea77859c"
TREE = "846e2de2b843acc353da1c12e0ebdfb72fe14a15"
CATALOG = "101611eecf8a36d8140b5e7276d1b957114ce11d578a5bbc2bc0c37ddda423fb"
MANIFEST = "fcd95d4d87f7d18eb6d548b9b19432056f982e6e66f3def9dd0ead076af692de"


def catalogue():
    raw = bundle.CATALOG.read_bytes()
    need(bundle.digest(raw) == CATALOG, "Catalogue source")
    c = bundle._json(raw)
    c["description"] = ("V12 fixed public order. Entry 1 is the first mint across all sale stages. "
                        "A rarity weight becomes eligible only on activation. Base looks may repeat.")
    names, codes = [], {key: [] for key in bundle.RARITIES}
    for packed in _order():
        i, p, k, bit = packed >> 11, packed >> 5 & 63, packed >> 3 & 3, packed & 7
        r = bundle.RARITIES[i]
        palette = c["paletteOrder"][p]
        need(palette["mask"] & -palette["mask"] == 1 << bit, "Primary colour")
        codes[r].append(p * 4 + k)
        names.append("-".join((palette["id"], c["patternOrder"][k], r)))
    for r, sequence in codes.items():
        raw = b"".join(code.to_bytes(2, "big") for code in c["codes"][r])
        need(Counter(sequence) == Counter(c["codes"][r]) and raw.hex() == c["hex"][r]
             and bundle.digest(raw) == c["sha256"][r], "Inventory " + r)
    need([len(x) for x in codes.values()] == [600, 300, 100]
         and len(set(names)) == 542 and max(Counter(names).values()) == 4, "Multiplicity")
    c.update(artworkOrderHash="0x" + ORDER_HASH, ordinalBaseNames=names)
    return c


def expected_attributes(base, stage):
    palette, pattern, rarity = base.rsplit("-", 2)
    colors = [color.title() for color in palette.split("-")]
    names = dict(arcs="Flowing arcs", panels="Segmented panels", orbits="Orbital rings",
                 ribs="Twin circuit routes")
    return {"Rarity": rarity.title(), "Palette": " / ".join(colors),
            "Color style": ("Monochrome", "Bicolor", "Tricolor")[len(colors)-1],
            **{"Color " + str(i+1): col for i, col in enumerate(colors)},
            "Circuit pattern": names[pattern], "Evolution": stage.title(),
            "Royalty Weight": bundle.RARITIES.index(rarity)+1}


def traits(obj):
    values = {row["trait_type"]: row["value"] for row in obj["attributes"]}
    need(len(values) == len(obj["attributes"]), "Duplicate metadata trait")
    return values


def check_ref(v, obj, name):
    base, stage = name.rsplit("-", 1)
    palette, pattern, rarity = base.rsplit("-", 2)
    expected = expected_attributes(base, stage)
    weight = expected["Royalty Weight"]
    props = obj["properties"]
    need(obj["image"] == "../" + name + ".svg" and traits(obj) == expected
         and type(traits(obj)["Royalty Weight"]) is int
         and props["palette_id"] == palette and props["color_ids"] == palette.split("-")
         and props["pattern"] == pattern and props["evolution"] == stage
         and type(props["royalty_multiplier"]) is int and props["royalty_multiplier"] == weight
         and props["activation_required"] is True and props["example"] is True, "Reference " + name)
    need(v["src"] == "./assets/nfts/" + name + ".svg"
         and v["metadata"] == "./assets/nfts/metadata/" + name + ".json"
         and v["paletteId"] == palette and v["colors"] == palette.split("-")
         and v["pattern"] == pattern and v["rarity"] == rarity and v["evolution"] == stage
         and type(v["royaltyMultiplier"]) is int and v["royaltyMultiplier"] == weight
         and type(v["royaltyWeight"]) is int and v["royaltyWeight"] == (weight if stage != "dormant" else 0),
         "Website variant " + name)


def git_files(website):
    def git(*args):
        return subprocess.check_output(["git", "-c", "safe.directory=" + website.as_posix(),
                                        "-C", str(website), *args], timeout=30)
    need(git("rev-parse", WEBSITE+":assets/nfts").strip().decode() == TREE, "Website tree")
    entries = git("ls-tree", "-r", "-z", TREE).split(b"\0")
    result = {}
    for entry in entries[:-1]:
        info, path = entry.split(b"\t")
        mode, kind, oid = info.split()
        if mode == b"100644" and kind == b"blob":
            result[path.decode()] = oid.decode()
    return result


def build(website, out):
    src = website / "assets/nfts"
    need(not out.is_relative_to(website) and not website.is_relative_to(out), "Separate output required")
    c = catalogue()
    tree = git_files(website)
    verified = {}

    def member(name):
        data = bundle.source_file(src, name)
        oid = hashlib.sha1(("blob %d\0" % len(data)).encode()+data).hexdigest()
        need(oid == tree[name], "Git blob mismatch " + name)
        verified[name] = dict(sha256=bundle.digest(data), bytes=len(data))
        return data

    manifest = bundle._json(member("manifest.json"))
    need(verified["manifest.json"]["sha256"] == MANIFEST, "Website manifest")
    variants = {v["id"]: v for v in manifest["variants"]}
    ids = bundle.expected_ids(c)
    need(len(variants) == len(manifest["variants"]) == 2784 and sorted(variants) == ids, "Renderer domain")
    for name in ids:
        svg = name + ".svg"
        member(svg)
        need(verified[svg]["sha256"] == variants[name]["image_sha256"], "Image " + name)
        check_ref(variants[name], bundle._json(member("metadata/" + name + ".json")), name)
    out.mkdir(exist_ok=False)
    packed = out / "packed-catalog.json"
    packed.write_bytes(bundle.encoded(c))
    status = bundle.prepare(src, out/"content-bundle", packed)
    manifest = bundle._json((out/"content-bundle/SHA256-manifest.json").read_bytes())
    need(manifest["files"] == verified and manifest["catalog_sha256"] == bundle.digest(bundle.encoded(c))
         and status["archive_files_verified"] == 5571, "Archive differs from Git-verified data")
    status.update(website_revision=WEBSITE, website_tree=TREE, source_catalog_sha256=CATALOG,
                  artwork_order_hash=c["artworkOrderHash"], git_blobs=len(verified), ordinal_count=1000,
                  weight_counts=[600, 300, 100], release_approved=False)
    record(out/"CONTENT.json", status)
    print("Verified", len(verified), "blobs and", status["archive_files_verified"], "archive entries")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--website", type=Path, required=True)
    cli.add_argument("--output", type=Path, required=True)
    opts = cli.parse_args()
    build(opts.website.resolve(strict=True), opts.output.resolve())
