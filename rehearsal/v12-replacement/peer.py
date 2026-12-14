"""Project an empty synthetic V12 counterpart from the guarded cohort's exact genesis.

Offline fixture only. No constructor, approval, role change, phase transition or
seal. The original controller is already sealed and idle. The returned peer
remains sealed and idle, so this projection does not prove importer preparation.
"""
import copy
import hashlib
import json
from pathlib import Path

from zzz_ops.abi import keccak256
from zzz_ops.guarded_v12 import LABELS, MAP_PIN
from zzz_ops.v12_policy_history import genesis_hash


GRAPH = Path(__file__).resolve().parents[1] / "v12-guard-graph" / "graph.json"
# Semantic pins for the decoded private-genesis and the decoded context roles.
# screen.state() separately checks both exact file digests.
GENESIS = "77385fa1d185cbc61dfabd1f42f7ad0dcf5b66b3e2c79dfa23977ff3305db941"
ROLES = "a1dff5e63dcc7381d363cc03f0921a498357e2db408d589db0e24406683407e3"
CHILDREN = {
    "access": ("royalty_factory", "activation_assets_factory"),
    "activation_assets_factory": ("activation_assets",),
    "balancing_router": ("lp_balance_math",),
    "liquidity": ("lp_position_executor",),
    "lp_converter": ("lp_v4_executor",),
    "migration": ("custody_validation",),
    "nft": ("claim_router",),
    "oracle": ("contribution_pricing",),
    "pools": ("activation_entry",),
    "rewards": ("rewards_canonical",),
    "royalty_factory": ("royalty_data_part0", "royalty_data_part1", "royalty_rewards"),
}
CONSTANTS = {"canonicalChainId", "wrapper", "seaDropCodeHash", "creationCodeLength",
             "part0CodeHash", "part1CodeHash", "royaltyCodeHash"}


def _require(ok, label):
    if not ok:
        raise ValueError("Synthetic V12 peer: " + label)


def _digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def _word(n):
    return f"0x{n:064x}"


def _child(parent, nonce):
    # RLP([parent, nonce]) for the original one-byte CREATE nonces 1..3.
    return "0x" + keccak256(bytes.fromhex("d694"+parent[2:]) + bytes([nonce]))[-20:].hex()


def _addresses(alloc, old, roles):
    children = {name for family in CHILDREN.values() for name in family}
    new = {name: "0x" + keccak256(b"PoPL:V12:synthetic-peer:" + name.encode())[-20:].hex()
           for name in roles if name not in children}
    for parent, family in CHILDREN.items():
        _require(int(alloc[old[parent]]["nonce"], 16) == len(family)+1, "parent nonce")
        for nonce, name in enumerate(family, 1):
            _require(_child(old[parent], nonce) == old[name], "source child address")
            new[name] = _child(new[parent], nonce)
    _require(new.keys() == roles.keys() and len(set(new.values())) == 39 and
             set(new.values()).isdisjoint(set(alloc) | set(old.values())), "peer collision")
    return new


def _runtime(row, spec, old, new):
    body = bytearray.fromhex(row["code"][2:])
    template = body.copy()
    occupied = set()
    for label, offsets in spec["offsets"].items():
        role = LABELS.get(label, label)
        _require(label in CONSTANTS or role in old, "unmapped immutable")
        for pos in offsets:
            span = range(pos, pos+32)
            _require(0 <= pos <= len(body)-32 and not occupied.intersection(span), "offsets")
            occupied.update(span)
            template[pos:pos+32] = bytes(32)
            if label not in CONSTANTS:
                _require(int.from_bytes(body[pos:pos+32], "big") == int(old[role], 16),
                         "immutable role")
                if role in new:
                    body[pos:pos+32] = int(new[role], 16).to_bytes(32, "big")
    if spec["contract"] == "ZZZRoyaltyCodeData":
        _require(not occupied and body.startswith(b"\x5f\x5f\xfd"), "inert payload")
    else:
        _require(hashlib.sha256(template).hexdigest() == spec["template_sha256"], "template")
    row["code"] = "0x" + body.hex()
    return len(occupied)//32


def peer(genesis, ctx):
    """Return only the 39 new account allocations and role addresses."""
    old = ctx["contracts"]
    _require(_digest(genesis) == GENESIS and _digest(old) == ROLES, "wrong empty fixture")
    raw = GRAPH.read_bytes()
    _require(hashlib.sha256(raw).hexdigest() == MAP_PIN, "graph changed")
    roles = json.loads(raw)["instances"]
    source = genesis["alloc"]
    new = _addresses(source, old, roles)
    alloc = {new[name]: copy.deepcopy(source[old[name]]) for name in roles}

    def slots(name):
        return alloc[new[name]]["storage"]

    words = 0
    for name, spec in roles.items():
        row = alloc[new[name]]
        _require(int(row["balance"], 16) == 0, "prefunded peer")
        words += _runtime(row, spec, old, new)
    _require(words == 1166, "incomplete immutable coverage")

    # In this pinned empty fixture all stored module addresses are full words.
    # Only assetsOf is also keyed by a module address (the Pool Registry).
    bindings = {_word(int(old[name], 16)): _word(int(new[name], 16)) for name in new}
    changed = {}
    for name in roles:
        storage = slots(name)
        for key, value in storage.items():
            if value in bindings:
                storage[key] = bindings[value]
                changed[name] = changed.get(name, 0) + 1
    _require(changed == {"access": 17, "activation_assets_factory": 1, "nft": 1,
                         "rewards": 1, "royalty_rewards": 1, "vault_canonical": 1},
             "storage reference coverage")

    def registry_key(addresses):
        return "0x" + keccak256(int(addresses["pools"], 16).to_bytes(32, "big") + bytes(32)).hex()

    factory = slots("activation_assets_factory")
    _require(factory == {registry_key(old): _word(int(new["activation_assets"], 16))},
             "activation assets mapping")
    factory[registry_key(new)] = factory.pop(registry_key(old))
    policy = slots("protocol_policy")
    recipient = "0x" + policy[_word(6)][-40:]
    _require(policy[_word(11)] == genesis_hash(old, recipient), "original Policy2 commitment")
    policy[_word(11)] = genesis_hash(new, recipient)
    _require(slots("access")[_word(5)] == _word(1 << 160)
             and slots("access")[_word(6)] == _word(int(new["protocol_policy"], 16))
             and slots("canonical").get(_word(1), _word(0)) == _word(0), "sealed idle fixture")
    return alloc, new
