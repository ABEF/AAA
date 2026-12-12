"""Direct E18 coordinator workflow for the reviewed owned-node harness."""

from collections import defaultdict
from functools import lru_cache
import hashlib

from zzz_ops.abi import calldata, decode_words, keccak256


GAS_CAP = 24_000_000
PADDING_BPS = 2500
DOMAINS = ("nft", "vault", "membership", "rewards", "royalties", "fees")
FUNDED_ROLES = {1: "vault", 3: "rewards", 4: "royalties", 5: "fees"}
ZERO_HASH = b"\x00" * 32


def require(condition, message):
    if not condition:
        raise ValueError(message)


def word(number):
    return number.to_bytes(32, "big")


def unhex(value):
    require(isinstance(value, str) and value.startswith("0x"), "Exact hex result required")
    return bytes.fromhex(value[2:])


def as_address(number):
    require(0 <= number < 1 << 160, "Invalid ABI address padding")
    return f"0x{number:040x}"


def as_hash(number):
    return f"0x{number:064x}"


def scalar(f, target, signature, *args):
    result = f.read(target, signature, *args)
    require(len(result) == 1, f"Unexpected ABI width for {signature}")
    return result[0]


def balance(f, account, token):
    if int(token, 16) == 0:
        return int(f.rpc.call("eth_getBalance", [account, "latest"]), 16)
    return scalar(f, token, "balanceOf(address)", account)


@lru_cache(maxsize=32)
def topic(signature):
    return "0x" + keccak256(signature.encode("ascii")).hex()


def events(receipt, target, signature):
    tag = topic(signature)
    return [log for log in receipt["logs"]
            if log["address"].lower() == target.lower() and log["topics"] and log["topics"][0] == tag]


def one_event(receipt, target, signature, indexed, encoded=()):
    logs = events(receipt, target, signature)
    require(len(logs) == 1, f"Expected one receipt event: {signature}")
    actual = logs[0]
    require([int(item, 16) for item in actual["topics"][1:]] == list(indexed),
            f"Indexed receipt data document wrong {signature}")
    require([int(item, 16) for item in decode_words(actual["data"])] == list(encoded),
            f"Unindexed receipt data document wrong {signature}")


def abi_bytes(data):
    raw = unhex(data)
    require(len(raw) >= 64 and len(raw) % 32 == 0 and int.from_bytes(raw[:32], "big") == 32,
            "Expected a standalone dynamic ABI bytes value")
    size = int.from_bytes(raw[32:64], "big")
    require(len(raw) == 64 + ((size + 31) // 32) * 32 and not any(raw[64 + size:]),
            "Invalid bounded dynamic ABI bytes value")
    return raw[64:64 + size]


def import_calldata(slot, records):
    require(0 <= slot < len(DOMAINS) and 1 <= len(records) <= 8,
            "Import page outside the coordinator's declared bound")
    offset = 32 * len(records)
    head = []
    bodies = []
    for record in records:
        head.append(word(offset))
        encoded = word(len(record)) + record + b"\x00" * (-len(record) % 32)
        bodies.append(encoded)
        offset += len(encoded)
    arguments = word(slot) + word(64) + word(len(records)) + b"".join(head + bodies)
    return topic("importRows(uint8,bytes[])")[:10] + arguments.hex()


def send(f, submissions, label, target, payload):
    transaction = f.send(label, target, payload, cap=GAS_CAP, padding=PADDING_BPS)
    estimate = transaction["estimate"]
    padded = transaction["padded_gas"]
    receipt = transaction["receipt"]
    used = int(receipt["gasUsed"], 16)
    require(0 < used <= padded == (estimate * (10_000 + PADDING_BPS) + 9999) // 10_000 <= GAS_CAP,
            "Direct isolated receipt exceeds reviewed transaction allowance")
    require(receipt["status"] == "0x1" and receipt["to"].lower() == target.lower(),
            "Isolated receipt target or status differs")
    submissions.append({
        "label": label,
        "receipt_hash": receipt["transactionHash"],
        "block": int(receipt["blockNumber"], 16),
        "estimated_gas": estimate,
        "padded_gas": padded,
        "gas_used": used,
        "calldata_sha256": hashlib.sha256(unhex(payload)).hexdigest(),
    })
    return receipt


def measured(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["label"].split("/", 1)[0]].append(row)
    labels = {}
    for name, group in groups.items():
        labels[name] = {
            "calls": len(group),
            "estimate_peak": max(row["estimated_gas"] for row in group),
            "padded_peak": max(row["padded_gas"] for row in group),
            "peak": max(row["gas_used"] for row in group),
            "total_used": sum(row["gas_used"] for row in group),
            "padded_over_12m": sum(row["padded_gas"] > 12_000_000 for row in group),
        }
    return {"isolated_receipts": rows, "by_operation": labels, "ephemeral_cap": GAS_CAP,
            "padding_bps": PADDING_BPS, "total_gas_used": sum(row["gas_used"] for row in rows)}


def phase(f, source, dest, expected):
    actual = (
        scalar(f, source["access"], "canonicalState()"), scalar(f, source["handoff"], "phase()"),
        scalar(f, dest["access"], "canonicalState()"), scalar(f, dest["handoff"], "phase()"),
    )
    require(actual == expected, "Canonical lifecycle read does not match the reviewed phase")
    return list(actual)


def announce(f, source, dest):
    """Use an actual zero-value governance transaction before parking source LPs."""
    phase(f, source, dest, (0, 0, 2, 4))
    chain = int(f.rpc.call("eth_chainId"), 16)
    commitment = scalar(f, dest["handoff"], "deploymentCommitment()")
    require(commitment != 0 and scalar(f, dest["handoff"], "incomingSource()") == int(source["access"], 16),
            "Destination has no sealed deployment commitment to this source")
    review = keccak256(b"isolated E18 current V10 economic qualification")
    signature = "startPreparation((uint256,address,bytes32,bytes32))"
    data = topic(signature)[:10] + (word(chain) + word(int(dest["access"], 16)) + word(commitment) + review).hex()
    submissions = []
    send(f, submissions, "startPreparation", source["access"], data)
    require(scalar(f, source["access"], "preparationActive()") == 1
            and scalar(f, source["access"], "preparationReadyDestination()") == 1,
            "Exact source preparation notice was not installed")
    return {"destination_commitment": as_hash(commitment),
            "notice_hash": as_hash(scalar(f, source["access"], "preparationHash()")),
            "gas": measured(submissions)}


def record_dimensions(f, source, coordinator):
    nfts = scalar(f, source["nft"], "mintedCount()")
    buckets = scalar(f, source["vault"], "bucketCount()")
    lp_currencies = scalar(f, source["rewards"], "assetCount()")
    royalty_currencies = scalar(f, source["royalties"], "assetCount()")
    vault_codec = as_address(scalar(f, coordinator, "moduleAt(uint8)", 1))
    header = abi_bytes(f.rpc.call("eth_call", [{"to": vault_codec,
                                              "data": calldata("canonicalExport(uint256)", 0)}, "latest"]))
    require(len(header) == 192, "Unexpected logical Vault header width")
    _, _, nft_rows, group_rows, aliases, vault_currencies = [
        int.from_bytes(header[index:index + 32], "big") for index in range(0, 192, 32)]
    require(nft_rows == nfts and group_rows == buckets and vault_currencies == lp_currencies,
            "Fixture's logical dimensions disagree with the independent source getters")
    require(nfts > 0 and buckets > 0 and lp_currencies == 2 and royalty_currencies >= 2,
            "Require funded minted-holder native-and-token scenario")
    expected_records = [1001 + nfts, 1 + buckets + aliases + nfts + lp_currencies, 1 + nfts,
                        1 + lp_currencies + nfts + 2023,
                        1 + royalty_currencies + nfts * (1 + royalty_currencies),
                        1 + lp_currencies + buckets * lp_currencies]
    expected_assets = [0, lp_currencies, 0, lp_currencies, royalty_currencies, lp_currencies]
    require(expected_records == [scalar(f, coordinator, "recordCount(uint256)", slot) for slot in range(6)]
            and expected_assets == [scalar(f, coordinator, "assetCount(uint256)", slot) for slot in range(6)],
            "Captured canonical row and funding counts do not match exact semantic dimensions")
    return expected_records, expected_assets, {"nfts": nfts, "buckets": buckets, "aliases": aliases,
                                              "lp_currencies": lp_currencies, "royalty_currencies": royalty_currencies}


def prepare(f, source, dest, checkpoint):
    """Freeze, settle and import the complete snapshot without funding the destination."""
    origin, target = source["handoff"], dest["handoff"]
    ctx = {"f": f, "source": source, "dest": dest, "mode": "shared"}
    submissions = []
    phase(f, source, dest, (0, 0, 2, 4))
    require(scalar(f, source["access"], "preparationReadyDestination()") == 1,
            "Missing governance-announced sealed destination")
    checkpoint("before_freeze", ctx)
    freeze_receipt = send(f, submissions, "freeze", origin, calldata("freeze()"))
    handoff_id = scalar(f, origin, "handoffId()")
    require(handoff_id != 0 and handoff_id == scalar(f, target, "handoffId()"), "Both coordinators share a handoff ID")
    one_event(freeze_receipt, origin, "Frozen(bytes32,address)", (handoff_id, int(dest["access"], 16)))
    phase(f, source, dest, (1, 8, 2, 4))
    for slot in range(6):
        receipt = send(f, submissions, f"settle/{DOMAINS[slot]}", origin, calldata("settle(uint8)", slot))
        one_event(receipt, origin, "DomainSettled(bytes32,uint8)", (handoff_id, slot))
        require(scalar(f, origin, "settlementCursor()") == slot + 1, "Settlement cursor did not advance once")
    phase(f, source, dest, (1, 1, 2, 4))
    counts, asset_counts, dimensions = record_dimensions(f, source, origin)
    require(counts == [scalar(f, target, "recordCount(uint256)", i) for i in range(6)]
            and asset_counts == [scalar(f, target, "assetCount(uint256)", i) for i in range(6)],
            "Destination must copy exact captured domain dimensions")
    ctx.update(handoff_id=as_hash(handoff_id), record_counts=counts, asset_counts=asset_counts, dimensions=dimensions)
    checkpoint("after_settle", ctx)
    roots = []
    exported = []
    for slot, count in enumerate(counts):
        records = []
        root = ZERO_HASH
        for offset in range(0, count, 8):
            page_size = min(8, count - offset)
            label = f"exportRows/{DOMAINS[slot]}/{offset}"
            receipt = send(f, submissions, label, origin, calldata("exportRows(uint8,uint256)", slot, page_size))
            logs = events(receipt, origin, "RecordExported(bytes32,uint8,uint256,bytes)")
            require(len(logs) == page_size, "Exact number of committed rows missing from export receipt")
            for row, log in enumerate(logs, offset):
                require([int(value, 16) for value in log["topics"][1:]] == [handoff_id, slot, row],
                        "Export event order, slot or handoff differs")
                record = abi_bytes(log["data"])
                records.append(record)
                root = keccak256(word(handoff_id) + word(slot) + word(row) + root + keccak256(record))
        require(len(records) == scalar(f, origin, "exportCursor(uint256)", slot) == count,
                "Exact domain export cursor incomplete")
        require(int.from_bytes(root, "big") == scalar(f, origin, "exportRoot(uint256)", slot),
                "Receipt-derived export root differs from coordinator")
        roots.append(root)
        exported.append(records)
    root = keccak256(word(handoff_id) + b"".join(word(count) for count in (*counts, *asset_counts)) + b"".join(roots))
    expected_root = int.from_bytes(root, "big")
    require(expected_root != 0 and expected_root == scalar(f, origin, "stateRoot()"),
            "Independently derived overall root disagrees with source")
    one_event(receipt, origin, "SnapshotCommitted(bytes32,bytes32)", (handoff_id,), (expected_root,))
    for slot, records in enumerate(exported):
        for offset in range(0, len(records), 8):
            page = records[offset:offset + 8]
            label = f"importRows/{DOMAINS[slot]}/{offset}"
            receipt = send(f, submissions, label, target, import_calldata(slot, page))
            logs = events(receipt, target, "RecordImported(bytes32,uint8,uint256)")
            require([tuple(int(word, 16) for word in log["topics"][1:]) for log in logs]
                    == [(handoff_id, slot, row) for row in range(offset, offset + len(page))],
                    "Destination import receipt differs from the exact published page")
        require(len(records) == scalar(f, target, "importCursor(uint256)", slot)
                and int.from_bytes(roots[slot], "big") == scalar(f, target, "importRoot(uint256)", slot),
                "Destination import cursor or root incomplete")
    send(f, submissions, "completeImport", target, calldata("completeImport()"))
    require(expected_root == scalar(f, target, "stateRoot()") and scalar(f, target, "importComplete()") == 1,
            "Destination acknowledged a different overall root")
    phase(f, source, dest, (1, 1, 2, 2))
    funding = inspect_funding(f, source, dest, asset_counts)
    ctx.update(state_root=as_hash(expected_root), domain_roots=["0x" + value.hex() for value in roots], funding=funding)
    checkpoint("after_import", {**ctx, "records": exported})
    return {key: value for key, value in ctx.items() if key not in ("f", "source", "dest", "mode")} | {
        "gas": measured(submissions), "record_count": sum(counts), "funding_legs": len(funding),
    }


def inspect_funding(f, source, dest, asset_counts):
    rows = []
    for slot, count in enumerate(asset_counts):
        if not count:
            continue
        role = FUNDED_ROLES[slot]
        origin_module = as_address(scalar(f, source["handoff"], "moduleAt(uint8)", slot))
        dest_module = as_address(scalar(f, dest["handoff"], "moduleAt(uint8)", slot))
        for index in range(count):
            exact = f.read(origin_module, "canonicalBacking(uint256)", index)
            require(len(exact) == 2 and exact == f.read(dest_module, "canonicalBacking(uint256)", index),
                    "Source and destination captured different classified backing")
            token = as_address(exact[0])
            amount = exact[1]
            origin_balance = balance(f, source[role], token)
            dest_balance = balance(f, dest[role], token)
            require(origin_balance >= amount, "Physical source balance does not back the captured leg")
            require(scalar(f, source["handoff"], "funded(uint8,uint256)", slot, index) == 0
                    and scalar(f, dest["handoff"], "incomingFunded(uint8,uint256)", slot, index) == 0,
                    "An imported backing leg is already marked funded")
            rows.append({"slot": slot, "index": index, "role": role, "asset": token, "amount": str(amount),
                         "initial_source": str(origin_balance), "initial_destination": str(dest_balance)})
    require(len({(row["slot"], row["asset"]) for row in rows}) == len(rows), "Duplicate classified funding currency")
    return rows


def assert_backing(f, source, dest, funding, moved):
    observations = []
    for leg in funding:
        key = leg["slot"], leg["index"]
        delta = int(leg["amount"]) if key in moved else 0
        source_balance = balance(f, source[leg["role"]], leg["asset"])
        dest_balance = balance(f, dest[leg["role"]], leg["asset"])
        require(source_balance == int(leg["initial_source"]) - delta
                and dest_balance == int(leg["initial_destination"]) + delta,
                "Change in classified funding leg differs from exact captured units")
        require(scalar(f, dest["handoff"], "incomingFunded(uint8,uint256)", *key) == int(key in moved),
                "Destination receipt flag differs from actual classified movement")
        observations.append({"slot": key[0], "index": key[1], "role": leg["role"], "asset": leg["asset"],
                             "source": str(source_balance), "destination": str(dest_balance)})
    return observations


def reject(f, governor, target, signature, error, *args):
    try:
        f.rpc.call("eth_call", [{"from": governor, "to": target, "data": calldata(signature, *args),
                                 "gas": hex(GAS_CAP)}, "latest"])
    except RuntimeError as exc:
        data = getattr(exc, "error", {}).get("data")
        require(isinstance(data, str) and data == topic(error)[:10], "Expected exact coordinator revert selector")
        return {"function": signature, "error": error, "selector": data}
    raise ValueError(f"Expected coordinator rejection for {signature}")


def branch(f, source, dest, mode, prepared, checkpoint):
    """Fund all legs and commit, or fund a strict nonzero subset and restore it."""
    require(mode in ("commit", "abort"), "Unsupported E18 branch")
    phase(f, source, dest, (1, 1, 2, 2))
    origin, target = source["handoff"], dest["handoff"]
    governor = as_address(scalar(f, source["access"], "governance()"))
    handoff_id = int(prepared["handoff_id"], 16)
    state_root = int(prepared["state_root"], 16)
    funding = prepared["funding"]
    require(state_root == scalar(f, origin, "stateRoot()") == scalar(f, target, "stateRoot()"),
            "Branch must begin from the authenticated inert imported point")
    assert_backing(f, source, dest, funding, set())
    negatives = []
    submissions = []
    ctx = {key: value for key, value in prepared.items() if key != "gas"}
    ctx.update(f=f, source=source, dest=dest, mode=mode)
    if mode == "commit":
        selected = funding
    else:
        # Retain unfunded nonzero obligations so abort exercises a genuinely
        # partial transfer, with nonzero returns in native ETH and an ERC20.
        native = next(leg for leg in funding if leg["slot"] == 1 and int(leg["asset"], 16) == 0 and int(leg["amount"]) > 0)
        token = next(leg for leg in funding if leg["slot"] == 4 and int(leg["asset"], 16) != 0 and int(leg["amount"]) > 0)
        selected = [native, token]
        require(sum(int(leg["amount"]) > 0 for leg in funding) > len(selected), "The abort fixture did not leave nonzero funding unmoved")
    moved = set()
    for leg in selected:
        key = leg["slot"], leg["index"]
        receipt = send(f, submissions, f"fund/{leg['role']}/{key[1]}", origin, calldata("fund(uint8,uint256)", *key))
        one_event(receipt, origin, "BackingTransferred(bytes32,uint8,uint256,address,uint256)",
                  (handoff_id, *key), (int(leg["asset"], 16), int(leg["amount"])))
        require(scalar(f, origin, "funded(uint8,uint256)", *key) == 1, "Funded leg flag was not recorded")
        moved.add(key)
    funded_balances = assert_backing(f, source, dest, funding, moved)
    ctx.update(funded_legs=[list(key) for key in sorted(moved)], funded_balances=funded_balances)
    checkpoint("after_funding", ctx)
    if mode == "commit":
        receipt = send(f, submissions, "commit", origin, calldata("commit()"))
        one_event(receipt, origin, "Retired(bytes32,address,bytes32)", (handoff_id, int(dest["access"], 16)), (state_root,))
        one_event(receipt, target, "Activated(bytes32,address,bytes32)", (handoff_id, int(source["access"], 16)), (state_root,))
        final_phase = phase(f, source, dest, (3, 3, 0, 5))
        final_balances = assert_backing(f, source, dest, funding, moved)
        checkpoint("after_commit", {**ctx, "final_balances": final_balances})
    else:
        negatives.append(reject(f, governor, origin, "commit()", "InvalidBacking()"))
        receipt = send(f, submissions, "abort", origin, calldata("abort()"))
        one_event(receipt, origin, "AbortStarted(bytes32)", (handoff_id,))
        phase(f, source, dest, (1, 6, 4, 7))
        checkpoint("after_abort", ctx)
        negatives.append(reject(f, governor, origin, "finishAbort()", "InvalidBacking()"))
        first_unfunded = next((leg["slot"], leg["index"]) for leg in funding
                              if (leg["slot"], leg["index"]) not in moved and int(leg["amount"]) > 0)
        negatives.append(reject(f, governor, origin, "returnFunds(uint8,uint256)", "InvalidState()", *first_unfunded))
        for leg in selected:
            key = leg["slot"], leg["index"]
            receipt = send(f, submissions, f"returnFunds/{leg['role']}/{key[1]}", origin,
                           calldata("returnFunds(uint8,uint256)", *key))
            one_event(receipt, origin, "BackingReturned(bytes32,uint8,uint256)", (handoff_id, *key))
            require(scalar(f, origin, "returned(uint8,uint256)", *key) == 1, "Returned leg flag was not recorded")
        negatives.append(reject(f, governor, origin, "returnFunds(uint8,uint256)", "InvalidState()", *min(moved)))
        final_balances = assert_backing(f, source, dest, funding, set())
        checkpoint("after_returns", {**ctx, "final_balances": final_balances})
        receipt = send(f, submissions, "finishAbort", origin, calldata("finishAbort()"))
        one_event(receipt, origin, "Aborted(bytes32)", (handoff_id,))
        final_phase = phase(f, source, dest, (0, 0, 4, 7))
        require(scalar(f, source["access"], "preparationActive()") == 0, "Restored source retains preparation lock")
        require(final_balances == assert_backing(f, source, dest, funding, set()), "Finishing abort changed classified backing")
        checkpoint("after_finish_abort", {**ctx, "final_balances": final_balances})
    return {"mode": mode, "phase": final_phase, "funded_legs": ctx["funded_legs"],
            "funded_balances": funded_balances, "final_balances": final_balances, "negative_checks": negatives,
            "gas": measured(submissions)}
