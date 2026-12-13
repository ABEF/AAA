"""Read all 1000 guarded V12 tokenURIs and check each ordinal's four stateless previews."""
import base64
from collections import Counter
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content
from content import screen, need, record, bundle
from fixture import number
from maintenance import data

PREVIEW = "render((uint256,uint8,uint8,uint8,uint8,bool,bool,uint256,uint8,string))"
PREFIX = "data:application/json;base64,"


def string(raw):
    buf = bytes.fromhex(raw[2:])
    size = int.from_bytes(buf[32:64], "big")
    need(raw.startswith("0x") and int.from_bytes(buf[:32], "big") == 32 and 0 < size < 32768
         and len(buf) == 64 + (size + 31) // 32 * 32 and not any(buf[64+size:]), "String ABI")
    return buf[64:64+size].decode("ascii")


def metadata(raw):
    uri = string(raw)
    need(uri.startswith(PREFIX), "Inline metadata")
    return bundle._json(base64.b64decode(uri[len(PREFIX):], validate=True))


def check(obj, root, token, base, stage, active, available, value, lifecycle=None):
    stage_name = ("dormant", "activated", "enhanced", "singularity", "activated")[stage]
    attrs = content.expected_attributes(base, stage_name)
    attrs["NFT-sale royalty weight"] = attrs.pop("Royalty Weight")
    if lifecycle:
        attrs["Lifecycle"] = lifecycle
    if not available or stage == 4:
        attrs["Evolution"] = "Valuation unavailable" if not available else "LP exited"
    actual = content.traits(obj)
    need(obj["name"] == "PoPL #" + str(token) and obj["image"] == root + base + "-" + stage_name + ".svg"
         and actual == attrs and type(actual["NFT-sale royalty weight"]) is int
         and obj["royalty_activated"] is active and obj["valuation_available"] is available
         and obj["lp_exited"] is (stage == 4)
         and obj["lp_value_usd_18"] == (str(value) if available else None), "Image, traits or LP flags")


def verify(args):
    out = args.output.resolve()
    out.mkdir(exist_ok=False)
    ctx, info, _, node = screen.restart(args, out)
    c = content.catalogue()
    stream = hashlib.sha256()
    previews = hashlib.sha256()
    labels = Counter()
    paths = set()
    with node as local:
        screen.verify(local, ctx, info)
        head = local.head()
        def view(role, payload):
            return local.call("eth_call", dict(to=ctx["contracts"][role], gas=hex(4_000_000),
                                              data=payload), "latest")
        need(view("nft", data("artworkOrderHash()")) == c["artworkOrderHash"], "Order hash")
        root = string(view("nft", data("artworkBaseURI()")))
        need(root.endswith("/") and root.startswith(("ipfs://","ar://")), "Synthetic content URI")
        suffix = root.encode().hex()
        suffix += "0" * (-len(suffix) % 64)
        price = [0, 100*10**18, 1000*10**18, 10000*10**18, 0]
        need(view("protocol_policy",data("metadataPolicy()")) == data("x()",*price[2:4],1).replace(
             data("x()"),"0x",1), "Metadata policy")
        for ordinal, (token, base) in enumerate(zip(ctx["ids"], c["ordinalBaseNames"], strict=True), 1):
            raw = view("nft", data("artworkAtOrdinal(uint256)", ordinal))
            need(len(raw) == 258, "Ordinal ABI")
            i,p,k,color = (number(raw[n:n+64]) for n in range(2, 258, 64))
            pal = c["paletteOrder"][p]
            need(base == "-".join((pal["id"], c["patternOrder"][k], bundle.RARITIES[i]))
                 and pal["mask"] & -pal["mask"] == 1 << color, "Ordinal mismatch")
            actual = view("nft", data("tokenURI(uint256)", token))
            obj = metadata(actual)
            active = ordinal < 1000
            value = int(obj["lp_value_usd_18"])
            need((value > 0) is active and obj["metadata_schema"] == 2 and obj["canonical_state"] == 0
                 and obj["metadata_snapshot_timestamp"] == number(head["timestamp"])
                 and obj["metadata_snapshot_block"] == number(head["number"])
                 and obj["activation_closed"] is False and obj["collection_lp_exit_started"] is False
                 and obj["principal_return_status"] == ("not_started" if active else "not_applicable")
                 and obj["principal_paid"] is False and obj["principal_allocated"] is False, "Lifecycle")
            tier = 3 if value >= price[3] else 2 if value >= price[2] else int(active)
            check(obj, root, token, base, tier, active, True, value,
                  "Operating" if active else "Awaiting activation")
            labels[bundle.STAGES[tier]] += 1
            stream.update(hashlib.sha256(bytes.fromhex(actual[2:])).digest())
            # Test all scheduled visual states without changing the Vault. Also cover price-loss
            # fallback and irreversible exit on every ordinal. The latter must not read Dormant.
            for stage,available in [(0,1),(1,1),(2,1),(3,1),(4,1),(1,0)]:
                payload = data(PREVIEW, 32, token, i,p,k,stage,1,available,price[stage] if available else 0,
                               i+1 if stage else 0,320,len(root)) + suffix
                result = view("metadata_renderer",payload)
                preview = metadata(result)
                check(preview,root,token,base,stage,stage != 0,bool(available),price[stage])
                paths.add(preview["image"])
                previews.update(hashlib.sha256(bytes.fromhex(result[2:])).digest())
            if ordinal % 250 == 0:
                print("Verified",ordinal,"ordinals",flush=True)
        need(len(paths)==2168 and sum(labels.values())==1000 and local.head()==head, "Coverage drift")
        record(out/"RENDER.json",dict(graph_sha256=screen.GRAPH_SHA, root=head["stateRoot"],
               anchor=head["hash"], artwork_order_hash=c["artworkOrderHash"],
               ordinal_getters=1000, token_uri_count=1000, token_uri_stages=dict(labels),
               token_uri_outputs_sha256=stream.hexdigest(), preview_outputs_sha256=previews.hexdigest(),
               preview_evolutions=4000, preview_unavailable=1000, preview_exited=1000,
               distinct_images=len(paths), network_calls=0, public_transactions=0,
               synthetic_base_uri=True, real_checkout=False, production_approved=False))


if __name__ == "__main__":
    verify(screen.parser().parse_args())
