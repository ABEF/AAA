"""Read-only, one-bucket Entry accounting checks for the guarded V12 graph.

The caller supplies the same pinned fixture handle, the prestate and a projection
of the exact trace diff. No use of post-swap oracle marks for NAV or issuance.
"""
from fixture import need, number
from maintenance import data
from measure import walk, selector, digest

Q96 = 1 << 96
MAX = (1 << 256) - 1
# Q128.128 inverse square-root powers from the pinned v4-core TickMath.
POWERS = (
    0xfffcb933bd6fad37aa2d162d1a594001, 0xfff97272373d413259a46990580e213a,
    0xfff2e50f5f656932ef12357cf3c7fdcc, 0xffe5caca7e10e4e61c3624eaa0941cd0,
    0xffcb9843d60f6159c9db58835c926644, 0xff973b41fa98c081472e6896dfb254c0,
    0xff2ea16466c96a3843ec78b326b52861, 0xfe5dee046a99a2a811c461f1969c3053,
    0xfcbe86c7900a88aedcffc83b479aa3a4, 0xf987a7253ac413176f2b074cf7815e54,
    0xf3392b0822b70005940c7a398e4b70f3, 0xe7159475a2c29b7443b29c7fa6e889d9,
    0xd097f3bdfd2022b8845ad8f792aa5825, 0xa9f746462d870fdf8a65dc1f90e061e5,
    0x70d869a156d2a1b890bb3df62baf32f7, 0x31be135f97d08fd981231505542fcfa6,
    0x9aa508b5b7a84e1c677de54f3e99bc9, 0x5d6af8dedb81196699c329225ee604,
    0x2216e584f5fa1ea926041bedfe98, 0x48a170391f7dc42444e8fa2,
)


def _sqrt(tick):
    need(-887272 <= tick <= 887272, "Tick domain")
    price = 1 << 128
    for bit, factor in enumerate(POWERS):
        if abs(tick) & (1 << bit):
            price = price * factor >> 128
    if tick > 0:
        price = MAX // price
    return (price + (1 << 32) - 1) >> 32


def _amounts(bounds, price, liquidity, up=False):
    """Round principal down per physical position and new debt up per asset."""
    lower, upper = bounds
    middle = max(lower, min(price, upper))
    def divide(n, d):
        return (n + (d - 1 if up else 0)) // d
    return (divide(liquidity * Q96 * (upper - middle), upper * middle),
            divide(liquidity * (middle - lower), Q96))


def _words(raw):
    need(raw.startswith("0x") and len(raw) % 64 == 2, "ABI word shape")
    return [number(raw[k:k+64]) for k in range(2, len(raw), 64)]


def audit_entry(local, ctx, before, after, tx, trace, incumbent_id, *, expected_legs=2):
    """Audit an increase of a funded main, preserving the expected physical portfolio."""
    need(type(expected_legs) is int and expected_legs in (1, 2), "Expected main or main plus residual")
    a = ctx["contracts"]
    ids = {k: number(v) for k, v in a.items()}
    head = local.head()
    need(tx["to"] == a["activation_entry"] and tx["data"][:10] == "0x6169e438" and
         not trace.get("error") and trace.get("input") == tx["data"] and
         trace.get("to") == tx["to"] and trace.get("from") == tx["from"], "Entry trace mismatch")
    nft, pool, source, amount, minimum, deadline, grow, cap, policy = _words("0x" + tx["data"][10:])
    assets = (0, ids["zzz"])
    owner = number(tx["from"])
    inputs = [amount if token == source else 0 for token in assets]
    need(source in assets and grow in (0, 1) and amount > 0 and minimum > 0 and policy and
         cap <= 1000 and number(tx.get("value", "0x0")) == inputs[0] and nft != incumbent_id, "Entry request")

    def view(ov, role, sig, *args):
        call = dict(to=a[role], gas=hex(1_000_000), data=data(sig, *args))
        return _words(local.call("eth_call", call, "latest", ov))

    def val(*args):
        answer, = view(*args)
        return answer

    def both(*args):
        return [val(ov, *args) for ov in (before, after)]

    def balance(ov, asset, addr):
        if asset:
            return val(ov, "zzz", "balanceOf(address)", number(addr))
        if "balance" in ov.get(addr, {}):
            return number(ov[addr]["balance"])
        return number(local.call("eth_getBalance", addr, "latest"))

    frames = list(walk(trace))
    logs = sorted((log for f in frames for log in f.get("logs", [])), key=lambda log: number(log["index"]))
    def events(role, sig, indexed):
        topic = digest(sig.encode())
        rows = [log for log in logs if log["address"] == a[role] and log["topics"][0] == topic]
        need(all([number(t) for t in log["topics"][1:]] == indexed for log in rows), "Event domain")
        return [_words(log["data"]) for log in rows]

    def manager_output(role, caller, signature, args):
        frame, = [f for f in frames if f.get("to") == a[role] and f["input"][:10] == selector(signature)]
        need(frame["from"] == a[caller] and frame["input"] == data(signature, *args)
             and not frame.get("error"), "Placement call")
        result = _words(frame["output"])
        need(len(result) == 2, "Placement result")
        return result

    need(both("vault", "bucketCount()") == [1, 1], "Single-bucket scope")
    bucket = val(before, "vault", "bucketAt(uint256)", 0)
    need(bucket and both("vault", "bucketAt(uint256)", 0) == [bucket] * 2 and
         both("pools", "contributionPool()") == [pool] * 2, "Contribution pool or bucket drift")
    config = view(before, "pools", "accounting(bytes32)", pool)
    need(len(config) == 14 and config[5:7] == [1, 1] and config[10] <= 1000 and
         config == view(after, "pools", "accounting(bytes32)", pool), "Deposit or venue controls")
    terms = view(before, "protocol_policy", "entryPolicy()")
    need(len(terms) == 4 and terms[2] <= 4000 and terms == view(after, "protocol_policy", "entryPolicy()")
         and both("protocol_policy", "entryFingerprint()") == [policy] * 2, "Entry policy")
    governed, final_cap = both("migration_budget", "contributionLossBps()")
    need(governed == final_cap <= cap, "Governed loss exceeds caller review or changed")
    old, new = [view(ov, "vault", "group(uint256)", bucket) for ov in (before, after)]
    main = old[1]
    residual, other = both("liquidity", "secondaryId(uint256)", main)
    need(old[0] == pool and old[:2] == new[:2] and len(old) == 8 and old[5:] == new[5:] and old[7] == 1
         and main and bool(residual) == (expected_legs == 2) and residual != main and other == residual
         and both("liquidity", "activeSecondaryCount()") == [expected_legs - 1] * 2, "Portfolio identity")
    # The executor checks both directions of the association internally.
    # Its stable fingerprint deliberately excludes the changing main L.
    identity, final_identity = both("liquidity", "portfolioFingerprint(uint256)", main)
    need(identity and identity == final_identity, "Portfolio association")
    spot = view(after, "state_view", "getSlot0(bytes32)", pool)[0]

    def leg(token_id):
        pre, post = [view(ov, "position_manager", "getPoolAndPositionInfo(uint256)", token_id)
                     for ov in (before, after)]
        key = b"".join(w.to_bytes(32, "big") for w in pre[:5])
        need(len(pre) == 6 and pre == post and pre[:5] == config[:5] and number(digest(key)) == pool and
             tuple(pre[:2]) == assets and pre[4] == 0 and
             both("position_manager", "ownerOf(uint256)", token_id) == [ids["vault"]] * 2 and
             both("position_manager", "subscriber(uint256)", token_id) == [0, 0], "Physical LP custody")
        def unpack(shift):
            raw = (pre[5] >> shift) & 0xffffff
            return _sqrt(raw - 2**24 if raw >= 2**23 else raw)
        bounds = unpack(8), unpack(32)
        l0, l1 = both("position_manager", "getPositionLiquidity(uint256)", token_id)
        need(bounds[0] < bounds[1] and l0 > 0, "Empty position")
        return bounds, l0, l1

    bounds, prior, final = leg(main)
    aux, l0, l1 = leg(residual) if residual else (None, 0, 0)
    delta = final - prior
    need(l0 == l1 and delta >= minimum, "Unexpected residual or main liquidity")
    debt = _amounts(bounds, spot, delta, True)
    balanced = manager_output("liquidity", "vault", "balance(bytes32,uint256,uint256,uint256,uint256)",
                              [pool, main, *inputs, deadline])
    spent = manager_output("lp_position_executor", "liquidity",
                           "increase(bytes32,uint256,uint256,uint256,uint128,uint256)",
                           [pool, main, *balanced, minimum, deadline])
    need(tuple(spent) == debt, "Real gross amounts vs settlement")
    harvests = events("vault", "FeesCollected(uint256,uint256,uint256)", [bucket])
    need(len(harvests) == 2 and all(len(row) == 2 for row in harvests), "Fee checkpoints")
    # Each nonzero harvest gets its own basket calculation. Existing dust
    # settles before the first receipt and each new remainder settles before
    # the next weight change. Compare the actual per-asset event sequence.
    allocated = digest(b"FeesAllocated(uint256,address,uint256,uint256)")
    settled = digest(b"MembershipDustSettled(uint256,address,uint256)")
    fee_events = {asset: [] for asset in assets}
    for row in logs:
        topic, *indexed = row["topics"]
        if row["address"] == a["fees"] and topic in (allocated, settled):
            need(len(indexed) == 2 and number(indexed[0]) == bucket and number(indexed[1]) in assets,
                 "Fee event domain")
            fee_events[number(indexed[1])].append((topic, _words(row["data"])))
    releases = [[], []]
    prices = []
    def tree(book):
        return [view(ov, "rewards", "allocationTree(uint256)", book) for ov in (before, after)]
    personal, collective = tree(bucket), tree(0)
    for i, asset in enumerate(assets):
        low, high, _ = view(before, "oracle", "priceBounds(address)", asset)
        decimals = val(before, "oracle", "tokenDecimals(address)", asset)
        need(0 < low <= high and decimals <= 77, "Price or decimal domain")
        prices.append((low, high, 10**decimals))
        liability = both("rewards", "liabilities(address)", asset)
        compound = both("fees", "compoundBalance(uint256,address)", bucket, asset)
        burn = both("fees", "buybackBalance(address)", asset)
        dust = both("fees", "dust(uint256,address)", bucket, asset)
        # Membership settles earlier dust before the two independent fee flushes.
        first, later = [divmod(row[i], 20) for row in harvests]
        expected = [(settled, [dust[0]])] if dust[0] else []
        for baskets, remainder in (first, later):
            if baskets or remainder:
                expected.append((allocated, [20 * baskets, remainder]))
            if remainder:
                expected.append((settled, [remainder]))
        need(fee_events[asset] == expected, "Incumbent dust or harvest checkpoint sequence")
        units = first[0] + later[0]
        releases[0].append(compound[0] + first[0])
        releases[1].append(later[0])
        indivisible = dust[0] + first[1] + later[1]
        need(0 <= dust[0] < 20 and dust[1] == compound[1] == 0 and burn[1] - burn[0] == units and
             liability[1] - liability[0] == 18 * units + indivisible and
             personal[1][1+i] - personal[0][1+i] == 16 * units + indivisible and
             collective[1][1+i] - collective[0][1+i] == 2 * units, "Fee allocation")
        need(balanced[i] >= debt[i] and new[2+i] == old[2+i] + compound[0] + units + balanced[i] - debt[i],
             "Incumbent idle or entrant principal")
        totals = []
        for j, ov in enumerate((before, after)):
            def funds(role):
                return balance(ov, asset, a[role])
            fee_cash, vault_cash, reward_cash = funds("fees"), funds("vault"), funds("rewards")
            need(fee_cash == val(ov, "fees", "accounted(address)", asset) == burn[j] + compound[j] + dust[j]
                 and vault_cash == (old, new)[j][2+i] and reward_cash == liability[j], "Backing")
            need(all(funds(k) == 0 for k in ("activation_entry", "liquidity", "lp_position_executor")),
                 "Transient balance")
            totals.append(fee_cash + reward_cash + vault_cash + funds("pool_manager") + funds("position_manager"))
        need(totals[1] - totals[0] == inputs[i] == balance(before, asset, tx["from"]) - balance(after, asset, tx["from"]),
             "Wallet or system balance")

    allowance, remaining = both("zzz", "allowance(address,address)", owner, ids["activation_entry"])
    need(remaining == (MAX if allowance == MAX else allowance - inputs[1]), "Wallet allowance")
    for left, right in (("activation_entry", "vault"), ("vault", "liquidity"), ("vault", "lp_position_executor"),
                        ("vault", "fees"), ("fees", "rewards"), ("lp_position_executor", "permit2")):
        need(val(after, "zzz", "allowance(address,address)", ids[left], ids[right]) == 0, "Approval cleanup")
    need(view(after, "permit2", "allowance(address,address,address)", ids["lp_position_executor"],
              ids["zzz"], ids["position_manager"])[0] == 0, "Permit2 residue")

    def usd(raw, upper=False):
        return sum((n * (hi if upper else lo) + (scale - 1 if upper else 0)) // scale
                   for n, (lo, hi, scale) in zip(raw, prices, strict=True))

    def lp_value(liquidity):
        main_raw = _amounts(bounds, spot, liquidity)
        aux_raw = _amounts(aux, spot, l0) if aux else (0, 0)
        return usd([x + y for x, y in zip(main_raw, aux_raw, strict=True)])

    # The existing portfolio is repriced at placement spot, with pre-swap USD marks.
    # Preserve separate rounding for first idle and post-swap compound release.
    initial_idle = [old[2+i] + releases[0][i] for i in range(2)]
    prior_lp, final_lp = lp_value(prior), lp_value(final)
    incumbent = prior_lp + usd(initial_idle) + usd(releases[1])
    marginal = final_lp - prior_lp
    net = final_lp + usd(new[2:4]) - incumbent
    gross, upper = usd(inputs), usd(inputs, True)
    # The caller ceiling admits or rejects the governed cap. It never replaces
    # the stricter cap, or the independent venue, idle and per-NFT constraints.
    required = upper - upper * governed // 10_000
    venue_floor = upper * (10_000 - config[10]) // 10_000
    paid, updated = both("vault", "contributionUSD(uint256)", nft)
    idle_usd = usd(new[2:4])
    need(new[4] - old[4] == updated - paid == gross >= max(terms[grow], config[12]) and
         updated <= config[13] and min(net, marginal) >= required > 0 and net >= venue_floor and
         idle_usd <= (final_lp + idle_usd) * terms[2] // 10_000 and incumbent > 0,
         "Deposit, per-NFT, marginal, venue or idle floor")
    verified, = events("contribution_pricing",
                       "ContributionVerified(uint256,uint256,uint256,uint256,uint256,uint256,uint160,bytes32)",
                       [nft, bucket])
    need(len(verified) == 6 and verified[:5] == [gross, upper, marginal, net, spot] and verified[5] and
         events("activation_entry",
                "SourceContributed(address,uint256,bytes32,address,uint256,uint256,address,uint256,bool)",
                [owner, nft, pool]) == [[source, amount, gross, source, amount, grow]], "Contribution receipt")
    supply, updated_supply = both("vault", "bucketTotalShares(uint256)", bucket)
    issued = supply * net // incumbent
    old_shares, new_shares = both("vault", "sharesOf(uint256)", nft)
    need(bool(old_shares) == bool(grow) and updated_supply - supply == new_shares - old_shares == issued > 0
         and events("vault", "SharesAdded(uint256,uint256,uint256,uint256)", [nft, bucket]) == [[issued, net]],
         "Exact NAV or share issuance")
    other_shares = both("vault", "sharesOf(uint256)", incumbent_id)
    need(other_shares[0] == other_shares[1] > 0 and both("vault", "nftBucket(uint256)", incumbent_id) == [bucket] * 2
         and both("vault", "nftBucket(uint256)", nft) == [bucket * grow, bucket] and
         both("nft", "ownerOf(uint256)", nft) == [owner] * 2, "Ownership or incumbent shares")
    eligible = both("membership", "totalEligible()")
    need([row[0] for row in personal] == [supply, updated_supply] and
         [row[0] for row in collective] == eligible, "Allocation tree weight")
    weight = val(before, "nft", "rarityOf(uint256)", nft) + 1
    need(eligible[1] - eligible[0] == 1 - grow and both("membership", "eligible(uint256)", nft) == [grow, 1]
         and 1 <= weight <= 3 and both("royalties", "weightOf(uint256)", nft) == [grow * weight, weight],
         "Membership or royalty weight")
    need(local.head() == head, "Read anchor drift")
    return dict(added_liquidity=str(delta), residual_liquidity=str(l0), gross_principal=list(map(str, debt)),
                fee_checkpoints=harvests, compound_released=releases, net_usd=str(net), issued_shares=str(issued),
                incumbent_nav=str(incumbent), marginal_lp_usd=str(marginal), backed_both_assets=True,
                unchanged_incumbent=True, approvals_reconciled=True, royalty_weight=weight)
