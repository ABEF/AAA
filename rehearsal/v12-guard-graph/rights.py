"""Verify the synthetic V12 one-bucket cohort directly from complete CLI storage.

Use the 39-contract fixture after its final incumbent activation or the caller's
fully merged Entry projection. The original population context supplies IDs and
the entrant address only. Old mint assignments and shares are never imported.
"""
from functools import lru_cache
import hashlib
from pathlib import Path
import re

from zzz_ops.abi import keccak256

ARTWORK = Path(__file__).resolve().parents[2] / "profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol"
ORDER_HASH = "971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646"
SIZE = 1000
CHAIN = 4663


def _need(condition, reason):
    if not condition:
        raise ValueError(reason)


def _encode(*values):
    return b"".join(v.to_bytes(32, "big") for v in values)


@lru_cache(maxsize=32768)
def _key(*values):
    # Memoize only deterministic Ethereum key derivations, never state reads.
    return int.from_bytes(keccak256(_encode(*values)), "big")


def _get(slots, slot, key=None):
    location = slot if key is None else _key(key, slot)
    raw = slots.get(f"0x{location:064x}")
    if raw is None:
        return 0
    _need(isinstance(raw, str) and re.fullmatch(r"0x[0-9a-fA-F]{64}", raw), "Storage word shape")
    return int(raw, 16)


def _order():
    raw, = re.findall(rb'ORDER = hex"([0-9a-fA-F]+)"', ARTWORK.read_bytes())
    packed = bytes.fromhex(raw.decode("ascii"))
    _need(len(packed) == SIZE * 2 and keccak256(packed).hex() == ORDER_HASH, "V12 artwork order")
    return [int.from_bytes(packed[i:i+2], "big") for i in range(0, len(packed), 2)]


def _weights(rewards, slot, leaves):
    # ExactLPAllocation.Tree.weights is the first mapping in each tree.
    # The 24 unused ordinals must also have zero weight.
    weights = [0] * 1024 + leaves + [0] * (1024 - SIZE)
    for node in range(1023, 0, -1):
        weights[node] = weights[2*node] + weights[2*node+1]
    for node in range(1, 2048):
        _need(_get(rewards, slot, node) == weights[node], "LP allocation weight mismatch")


def check(accounts, ctx, count):
    """Return digest-only rights evidence plus non-identifying cohort totals."""
    identifiers = ctx["ids"]
    _need(type(count) is int and count in (999, SIZE) and len(identifiers) == SIZE and
          len(set(identifiers)) == SIZE, "Population size or duplicate ID")
    roles = ctx["contracts"]
    def slots(role):
        return accounts[roles[role]]["storage"]

    # Storage labels checked against fixed-artwork-20261212 compiler-output,
    # SHA-256 c720e17e9e41619252d04bd187bea06c6c1c35c763bf18af330aad2725ce7fd9.
    nft, vault = slots("nft"), slots("vault")
    membership, rewards, royalty = slots("membership"), slots("rewards"), slots("royalty_rewards")
    origin = int(roles["vault"], 16)
    incumbent = _get(slots("access"), 0)
    entrant = int(ctx["extra"]["entrant"], 16)
    _need(0 < incumbent < 2**160 and 0 < entrant < 2**160 and incumbent != entrant, "Fixture owners")
    _need(_get(nft, 10) == _get(vault, 13) == SIZE and
          _get(nft, 3, incumbent) == 999 and _get(nft, 3, entrant) == 1, "ERC721 count or balances")
    _need(_get(membership, 1) == _get(royalty, 26) == count, "Activation count")
    bucket = _get(vault, _key(9))  # buckets[0]
    position = _key(bucket, 1)
    pool = _get(vault, position)
    _need(_get(vault, 9) == 1 and bucket and pool and bucket == _key(CHAIN, origin, pool)
          and _get(vault, 8, pool) == bucket, "Expected original contribution bucket")

    order = _order()
    # Fixture construction activates the 999 incumbents in descending mint
    # order. A successful activation of the last mint appends it to that order.
    activation = [0] * SIZE
    ticket = [0] * SIZE
    first = [0, 0, 0]
    weight_total = 0
    for ordinal in range(1, count+1):
        index = 999-ordinal if ordinal < SIZE else SIZE-1
        rarity = order[index] >> 11
        _need(rarity <= 2, "Invalid rarity")
        activation[index] = ordinal
        ticket[index] = weight_total + 1
        first[rarity] = first[rarity] or ordinal
        weight_total += rarity + 1
    _need(_get(royalty, 21) == weight_total and [_get(royalty, 9+i) for i in range(3)] == first,
          "Total royalty weight or first activation per tier")

    units, members, tiers = [], [], [0, 0, 0]
    deposited = 0
    full, prior = hashlib.sha256(), hashlib.sha256()
    for i, identifier in enumerate(identifiers):
        ordinal = i + 1
        owner = incumbent if ordinal < SIZE else entrant
        _need(type(identifier) is int and identifier == _key(CHAIN, origin, ordinal) and
              _get(nft, 12, ordinal) == identifier and _get(nft, 11, identifier) == ordinal and
              _get(vault, 2, identifier) == 1, "Mint identity or ordinal")
        _need(_get(nft, 2, identifier) == _get(nft, 13, identifier) == owner and
              _get(nft, 14, identifier) == order[i] + 1, "Fixture owner, recipient or artwork")
        active = int(activation[i] > 0)
        weight = active * ((order[i] >> 11) + 1)
        if active:
            tiers[weight-1] += 1
        shares = _get(vault, 4, identifier)
        contribution = _get(vault, 5, identifier)
        _need((shares > 0) == (contribution > 0) == bool(active) and
              _get(vault, 3, identifier) == _get(rewards, 16, identifier) == active * bucket and
              _get(membership, 0, identifier) == active, "Shares, reward domain or membership")
        _need(_get(royalty, 20, identifier) == weight and _get(royalty, 27, identifier) == activation[i]
              and _get(royalty, 22, identifier) == ticket[i], "Royalty weight, ordinal or ticket")
        units.append(shares)
        members.append(active)
        deposited += contribution
        row = _encode(ordinal, identifier, owner, order[i], active * bucket, shares, contribution,
                      active, weight, activation[i], ticket[i])
        full.update(row)
        if ordinal < SIZE:
            prior.update(row)

    _need(sum(units) == _get(vault, 6, bucket) and deposited == _get(vault, position + 4),
          "Aggregate shares or deposited USD")
    _weights(rewards, _key(bucket, 5), units)
    _weights(rewards, 6, members)
    return dict(minted=SIZE, active=count, active_by_weight_1_2_3=tiers, royalty_weight=weight_total,
                shares=str(sum(units)), deposit_usd=str(deposited), owner_count=2, allocation_nodes=4094,
                incumbent_sha256=prior.hexdigest(), rights_sha256=full.hexdigest())
