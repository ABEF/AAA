"""Fixture-specific V12 opening rights from complete, merged account storage.

The caller authenticates the population, runtimes and timestamp on or after
the cutoff. This fixture has no payouts, later receipts or deferred currencies.
The 999-active view previews opening. The 1,000th activation synchronizes it.
"""
import hashlib
import re

from rights import _get, _key, _need, _order
from zzz_ops.abi import keccak256

INCUMBENTS = 999
RECEIPT = 2996  # smallest units, separately in each currency
SALE_END = 1796862479
TOKEN_RUNTIME = "dca7153a4b6143fc458ceadd9095ba53844dfbc93f6c558660f833212bf733f0"
WORD = re.compile(r"0x[0-9a-f]{64}")


def _nonzero(storage):
    """Include every live word, even if it is outside the expected mappings."""
    seen = {}
    for location, raw in storage.items():
        _need(WORD.fullmatch(location) and WORD.fullmatch(raw), "Malformed royalty storage")
        value = int(raw, 16)
        if value:
            seen[int(location, 16)] = value
    return seen


def _tickets(expected, ctx, activated):
    # This workload activates ordinals 999 down to 1, then 1000 separately.
    # Derive tickets independently from the authenticated public artwork table.
    ids, order = ctx["ids"], _order()
    _need(len(ids) == len(set(ids)) == 1000, "Royalty ID cohort")
    tickets = []
    start = 1
    for ordinal in range(1, 1001):
        i = INCUMBENTS - ordinal if ordinal <= INCUMBENTS else 999
        token = ids[i]
        weight = (order[i] >> 11) + 1
        _need(1 <= weight <= 3, "Royalty weight")
        if ordinal <= INCUMBENTS or activated:
            expected[_key(token, 20)] = weight
            expected[_key(token, 22)] = start
            expected[_key(token, 27)] = ordinal
            expected.setdefault(8 + weight, ordinal)
        tickets.append((token, start, weight))
        start += weight
    _need([expected[i] for i in (9, 10, 11)] == [1, 2, 21] and
          tickets[-1][1:] == (1500, 1), "Unexpected opening order")
    return tickets


def _funding(accounts, ctx, receiver):
    roles = ctx["contracts"]
    _need(int(accounts[receiver]["balance"], 16) == RECEIPT, "Royalty ETH backing")
    addresses = [roles["currency_" + str(i)] for i in range(64)]
    assets = [0] + [int(a, 16) for a in addresses]
    _need(len(set(assets)) == 65 and all(a < 2**160 for a in assets), "Currency identities")
    # One reviewed mock code image. Slot 0 maps balances and slot 2 is supply.
    template = accounts[addresses[0]]["code"]
    _need(template.startswith("0x") and keccak256(bytes.fromhex(template[2:])).hex() == TOKEN_RUNTIME,
          "Unexpected royalty token implementation")
    for address in addresses:
        token = accounts[address]
        slots = token["storage"]
        _need(token["code"] == template and _get(slots, 0, int(receiver, 16)) == RECEIPT and
              _get(slots, 2) == RECEIPT and _get(slots, 5) == 0, "Mock currency backing or fault")
    return assets


def check(accounts, ctx, activated):
    """Require the full 65-asset opening and prove every NFT's whole-unit share."""
    _need(type(activated) is bool and ctx["sale_end"] == SALE_END, "Royalty workload phase")
    roles = ctx["contracts"]
    receiver = roles["royalty_rewards"]
    slots = accounts[receiver]["storage"]
    assets = _funding(accounts, ctx, receiver)
    count = INCUMBENTS + int(activated)
    # ZZZRoyaltyRewards storage layout. Slot 12 carries capacity, mint end,
    # revision one and the opening flag. A growth must preserve this same state.
    expected = {0: 1, 12: 64 | (SALE_END << 8) | (1 << 72) | (int(activated) << 136),
                13: int(roles["access"], 16), 18: len(assets), 26: count}
    tickets = _tickets(expected, ctx, activated)
    opening_weight = tickets[-1][1] - 1
    expected[21] = opening_weight + int(activated)
    if activated:
        expected[14], expected[15] = INCUMBENTS, opening_weight

    # Independent ticket-by-ticket oracle. The first activation is Commun, so
    # every enrollment group uses allocation unit 1, including the late entrant.
    per_ticket = [0] * (opening_weight + 1)
    for unit in range(RECEIPT):
        per_ticket[unit % opening_weight] += 1
    wanted = [sum(per_ticket[start - 1:start - 1 + width]) for _, start, width in tickets]
    _need(sum(wanted) == RECEIPT and wanted[-1] == 0 and min(wanted[:-1]) > 0,
          "Independent ticket allocation")
    turns, cursor = divmod(RECEIPT, opening_weight)
    rights = hashlib.sha256()
    for index, asset in enumerate(assets):
        if asset:
            expected[_key(18) + index] = asset
        expected[_key(asset, 19)] = 1
        status = count | (expected[21] << 16)
        if activated:
            status |= (cursor << 32) | (1 << 48)
        expected[_key(asset, 16)] = status
        expected[_key(asset, 23 if activated else 17)] = RECEIPT
        # ETH enrolled from ordinal 1. All 64 ERC20s were admitted together
        # after eight activations, so the first seven births use boundary 8.
        enrollment = _key(asset, 51)
        ends = (1 << count) - 1
        if asset:
            ends &= ~127
        for word in range(4):
            expected[enrollment + 1 + word] = (ends >> (word * 256)) & ((1 << 256) - 1)
        book = _key(1, _key(asset, 8))
        if activated:
            expected[book] = (turns << 32) | cursor
            expected[_key(count, enrollment)] = turns
        # ExactRoyaltyAllocation.gross: initial cursor is zero and there is no
        # wide round spill or prior debt in this first allocation. The entrant
        # is born *after* the one completed turn and owes it back in full.
        if activated:
            packed = _get(slots, book)
            rounds, stop = packed >> 32, packed & 65535
            birth = _get(slots, enrollment, count)
        else:
            rounds, stop = divmod(_get(slots, 17, asset), opening_weight)
            birth = 0
        actual = []
        for ordinal, (token, first, weight) in enumerate(tickets, 1):
            value = rounds * weight + max(0, min(weight, stop - first + 1))
            if ordinal > INCUMBENTS:
                value = value - birth * weight if activated else 0
            _need(value == wanted[ordinal - 1], "NFT royalty allocation")
            actual.append(value)
            rights.update(asset.to_bytes(20, "big") + token.to_bytes(32, "big") + value.to_bytes(32, "big"))
        _need(sum(actual) == RECEIPT and actual[-1] == 0, "Currency conservation or entrant windfall")

    # Exact equality over the complete image also excludes any hidden accrued
    # credit, paid debt, orphaned units, stale birth round, alternate book or
    # canonical carry. Missing storage is not treated as an RPC success.
    _need(_nonzero(slots) == expected, "Unexpected or missing royalty storage")
    return dict(currencies=len(assets), active=count, opening_finalized=activated,
                cutoff=SALE_END + 3600, opening_count=INCUMBENTS, opening_weight=opening_weight,
                funded_units_each=RECEIPT, liabilities_each=RECEIPT if activated else 0,
                opening_pool_each=0 if activated else RECEIPT, entrant_opening_units_each=0,
                per_nft_currency_checks=len(tickets)*len(assets), allocation_sha256=rights.hexdigest())
