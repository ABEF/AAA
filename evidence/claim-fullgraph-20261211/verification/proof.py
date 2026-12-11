"""Independent read-only verification of the private isolated mixed claim run."""

import hashlib
import re
from collections import defaultdict
from functools import lru_cache

from zzz_ops.abi import decode_words, keccak256

ZERO = "0x" + "0" * 40
CAP = 12_000_000
LIMIT = 32
STATUSES = {"in_next_batch", "zero", "blocked", "unavailable", "unassessed"}
CLAIM_SELECTOR = "0x" + keccak256(b"claimBatch((uint256,address,bool)[])")[:4].hex()
CLAIMED = "0x" + keccak256(b"Claimed(uint256,address,address,uint256)").hex()
BATCH = "0x" + keccak256(b"BatchClaimed(address,uint256)").hex()
TRANSFER = "0x" + keccak256(b"Transfer(address,address,uint256)").hex()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def address(value):
    require(isinstance(value, str) and re.fullmatch(r"0x[0-9a-fA-F]{40}", value), "Expected an exact address")
    return value.lower()


def decimal(value):
    require(isinstance(value, str) and re.fullmatch(r"0|[1-9][0-9]{0,77}", value), "Expected a decimal uint256 string")
    result = int(value)
    require(result < 1 << 256, "Decimal exceeds uint256")
    return result


def quantity(value):
    require(isinstance(value, str) and re.fullmatch(r"0x(?:0|[1-9a-fA-F][0-9a-fA-F]{0,63})", value),
            "Expected an exact RPC quantity")
    return int(value, 16)


def identity(row):
    require(type(row["royalty"]) is bool, "Expected explicit ledger selection")
    return decimal(row["token_id"]), address(row["asset"]), row["royalty"]


def _encoded_address(n):
    require(0 <= n < 1 << 160, "Noncanonical address padding")
    return f"0x{n:040x}"


def decode_claims(data):
    require(data[:10].lower() == CLAIM_SELECTOR, "Unexpected batch function")
    words = [int(x, 16) for x in decode_words("0x" + data[10:])]
    require(len(words) >= 2 and words[0] == 32 and 1 <= words[1] <= LIMIT, "Unexpected batch layout")
    require(len(words) == 2 + 3 * words[1], "Unexpected batch calldata length")
    operations = []
    for i in range(2, len(words), 3):
        require(words[i + 2] in (0, 1), "Noncanonical ledger flag")
        operations.append((words[i], _encoded_address(words[i + 1]), bool(words[i + 2])))
    require(len(operations) == len(set(operations)), "Duplicate batch operation")
    return operations


def _semantics(row):
    return identity(row), row["status"], row["reason"]


def verify_plan(plan, request):
    """Prove the plan accounts for every requested identity and draft operation."""
    owner = address(request["wallet"])
    claims = [identity(row) for row in request["claims"]]
    require(1 <= len(claims) <= LIMIT and len(claims) == len(set(claims)), "Unexpected requested selection")
    require(plan["kind"] == "unsigned_claim_plan" and plan["schema"] == 2 and address(plan["wallet"]) == owner,
            "Expected unsigned schema-two plan")
    require(plan["automatic_submission"] is False and plan["replan_after_confirmation"] is True,
            "Expected explicit confirmation before replanning")
    require(plan["planning"]["maximum_selection"] == LIMIT and decimal(plan["planning"]["simulation_gas_cap"]) == CAP,
            "Existing selection and gas bounds")
    verify_trials = plan["planning"]
    require(verify_trials["trial_count"] == len(verify_trials["attempts"]) <= verify_trials["maximum_trials"] == 10,
            "Bounded planning trials")
    entries = plan["entries"]
    require([identity(row) for row in entries] == claims, "Selection changed or entry silently dropped")
    require([row["selection_index"] for row in entries] == list(range(len(claims))), "Selection order changed")
    require(all(row["status"] in STATUSES for row in entries), "Unknown terminal planning status")
    for row in entries:
        if row["status"] == "zero":
            require(decimal(row["view_raw"]) == 0, "Zero selection lacks zero read")
        if row["status"] == "unavailable" and row["reason"] in (
            "currency_verification_unavailable", "claim_view_execution_refused_unclassified"
        ):
            require(row["view_raw"] is None, "Unavailable currency was presented as an amount")
        if row["view_raw"] is not None:
            decimal(row["view_raw"])
    remaining = [row for row in entries if row["status"] not in ("in_next_batch", "zero")]
    require([_semantics(row) for row in plan["remaining_claims"]] == [_semantics(row) for row in remaining]
            and [row["selection_index"] for row in plan["remaining_claims"]] == [row["selection_index"] for row in remaining],
            "Continuation lost or reordered a requested right")
    selected = [row for row in entries if row["status"] == "in_next_batch"]
    draft = plan["next_batch"]
    require(bool(selected) == (draft is not None) == plan["planning"]["final_batch_revalidated"],
            "Draft and selected entries disagree")
    if draft is None:
        return []
    submitted = draft["transaction"]
    require(draft["kind"] == "unsigned_transaction_draft" and draft["action"] == "claim" and draft["schema"] == 2
            and address(submitted["from"]) == owner and quantity(submitted["value"]) == 0
            and quantity(submitted["chainId"]) == plan["chain_id"], "Unexpected planned batch envelope")
    require(draft["provenance"]["block_hash"] == plan["provenance"]["block_hash"], "Draft anchor differs from plan")
    require(draft["wallet_revalidation_required"] is True and draft["approvals_required"] is False,
            "Expected wallet revalidation and no claim approval")
    operations = [identity(row) for row in selected]
    require(decode_claims(submitted["data"]) == operations, "Calldata disagrees with selected entries")
    details = draft["claim_operations"]
    require([identity(row) for row in details] == operations, "Operation display disagrees with calldata")
    for row, detail in zip(selected, details):
        require(0 < decimal(row["view_raw"]) == decimal(detail["view_raw"]) == decimal(detail["simulated_raw"]),
                "Confirmed and simulated raw entitlement differ")
    gas = draft["network_gas"]
    estimate = decimal(gas["estimated_units"])
    padded = decimal(gas["suggested_limit"])
    price = decimal(gas["price_wei"])
    require(gas["full_twenty_percent_headroom"] is True and decimal(gas["effective_gas_limit"]) == CAP
            and 21_000 <= estimate and padded == (estimate * 120 + 99) // 100 <= CAP and price > 0,
            "Claim draft lacks full 20% within the 12M cap")
    require(decimal(gas["suggested_limit_cost_wei"]) == price * padded
            and decimal(gas["estimated_fee_wei"]) == price * estimate, "Claim gas does not reconcile separately")
    return operations


def verify_replan(previous_plan, next_request, next_plan):
    requested = [identity(row) for row in next_request["claims"]]
    earlier = [identity(row) for row in previous_plan["remaining_claims"]]
    require(requested == earlier, "Fresh continuation did not preserve the exact remaining selection")
    require(next_plan["provenance"]["block_hash"] != previous_plan["provenance"]["block_hash"]
            and next_plan["provenance"]["block_number"] > previous_plan["provenance"]["block_number"],
            "Continuation has no newer confirmed block")
    return verify_plan(next_plan, next_request)


@lru_cache(maxsize=32)
def _selector(signature):
    return "0x" + keccak256(signature.encode())[:4].hex()


class Observation:
    """Read by height and verify the full canonical hash before and after the group."""

    def __init__(self, fixture, head, owner):
        self.f = fixture
        self.head = head
        self.owner = owner

    def finish(self):
        current = self.f.rpc.call("eth_getBlockByNumber", [self.head["number"], False])
        require(current["hash"] == self.head["hash"] and current["stateRoot"] == self.head["stateRoot"],
                "Observed block changed under the verification reads")

    def read(self, target, signature, *args):
        data = _selector(signature) + "".join(f"{int(a, 16) if isinstance(a, str) else a:064x}" for a in args)
        raw = self.f.rpc.call("eth_call", [
            {"to": address(self.f.contracts.get(target, target)), "from": self.owner, "data": data},
            self.head["number"],
        ])
        return [int(word, 16) for word in decode_words(raw)]

    def scalar(self, target, signature, *args):
        words = self.read(target, signature, *args)
        require(len(words) == 1, "Expected a single ABI word")
        return words[0]

    def balance(self, account, asset):
        if asset == ZERO:
            return quantity(self.f.rpc.call("eth_getBalance", [account, self.head["number"]]))
        return self.scalar(asset, "balanceOf(address)", account)

    def right(self, op, fault_assets):
        token, asset, royalty = op
        ledger = "royalties" if royalty else "rewards"
        try:
            amount = self.scalar(ledger, "claimable(uint256,address)", token, asset)
        except Exception as error:
            evidence = getattr(error, "error", None)
            if not (royalty and asset in fault_assets and isinstance(evidence, dict)
                    and evidence.get("code") in (3, -32000)):
                raise
            return {"amount": None, "execution_refusal": True, "rpc_code": evidence["code"]}
        require(not (royalty and asset in fault_assets), "Faulted claim read unexpectedly returned an amount")
        return {"amount": str(amount), "execution_refusal": False}

    def book(self, ledger, asset):
        account = self.f.contracts[ledger]
        fields = {
            "balance": self.balance(account, asset),
            "liabilities": self.scalar(ledger, "liabilities(address)", asset),
            "orphaned": self.scalar(ledger, "orphaned(address)", asset),
        }
        if ledger == "royalties":
            fields["opening"] = self.scalar(ledger, "openingPool(address)", asset)
            fields["accounted"] = self.scalar(ledger, "accounted(address)", asset)
            require(fields["accounted"] == fields["opening"] + fields["liabilities"] + fields["orphaned"],
                    "Royalty book classification differs")
            fields["pending"] = fields["balance"] - fields["accounted"]
            require(fields["pending"] >= 0, "Royalty backing incomplete")
        else:
            fields["direct_liabilities"] = self.scalar(ledger, "directLiabilities(address)", asset)
            require(fields["balance"] >= fields["liabilities"] + fields["orphaned"], "LP backing incomplete")
        return {key: str(value) for key, value in fields.items()}

    def custody(self):
        f = self.f
        group = self.read("vault", "group(uint256)", f.bucket)
        require(len(group) == 8 and group[1] > 0, "Expected actual main position")
        residual = self.scalar("liquidity", "secondaryId(uint256)", group[1])
        require(residual > 0 and residual != group[1], "Expected actual secondary position")
        legs = []
        for token in (group[1], residual):
            owner = _encoded_address(self.scalar("position_manager", "ownerOf(uint256)", token))
            liquidity = self.scalar("position_manager", "getPositionLiquidity(uint256)", token)
            require(owner == address(f.contracts["vault"]) and liquidity > 0, "Expected actual live Vault custody")
            legs.append({"token_id": str(token), "owner": owner, "liquidity": str(liquidity)})
        reserves = {}
        for asset in (ZERO, f.contracts["zzz"]):
            fields = {
                "vault_balance": self.balance(f.contracts["vault"], asset),
                "fee_controller_balance": self.balance(f.contracts["fees"], asset),
                "fee_accounted": self.scalar("fees", "accounted(address)", asset),
                "compound": self.scalar("fees", "compoundBalance(uint256,address)", f.bucket, asset),
                "dust": self.scalar("fees", "dust(uint256,address)", f.bucket, asset),
                "buyback": self.scalar("fees", "buybackBalance(address)", asset),
            }
            reserves[asset] = {key: str(value) for key, value in fields.items()}
        return {
            "group": [str(value) for value in group],
            "bucket_total_shares": str(self.scalar("vault", "bucketTotalShares(uint256)", f.bucket)),
            "positions": legs,
            "reserves": reserves,
        }

    def capture(self, operations, fault_assets):
        assets = sorted({ZERO, *(op[1] for op in operations)})
        owners = {
            str(token): _encoded_address(self.scalar("nft", "ownerOf(uint256)", token))
            for token in dict.fromkeys(op[0] for op in operations)
        }
        books = {}
        for _, asset, royalty in operations:
            ledger = "royalties" if royalty else "rewards"
            key = ledger + "/" + asset
            if key not in books:
                books[key] = self.book(ledger, asset)
        out = {
            "head": self.head,
            "owner": self.owner,
            "wallet_balances": {asset: str(self.balance(self.owner, asset)) for asset in assets},
            "router_balances": {asset: str(self.balance(self.f.contracts["claim_router"], asset)) for asset in assets},
            "ownership": owners,
            "rights": [self.right(op, fault_assets) for op in operations],
            "books": books,
            "custody": self.custody(),
            "nonce": quantity(self.f.rpc.call("eth_getTransactionCount", [self.owner, self.head["number"]])),
        }
        self.finish()
        return out


def capture(f, plan, request, *, fault_assets=()):
    selected = verify_plan(plan, request)
    require(selected, "No approved local batch to verify")
    owner = address(request["wallet"])
    draft = plan["next_batch"]
    planned_tx = draft["transaction"]
    require(address(planned_tx["to"]) == address(f.contracts["claim_router"]), "Batch target differs from the restored router")
    plan_head = f.rpc.call("eth_getBlockByNumber", [hex(plan["provenance"]["block_number"]), False])
    require(plan_head["hash"] == plan["provenance"]["block_hash"], "Plan's confirmed block is no longer canonical")
    before_head = f.head()
    operations = [identity(row) for row in request["claims"]]
    requested_tokens = {op[0] for op in operations}
    candidate = next(token for token in reversed(f.ids[:-1]) if token not in requested_tokens)
    controls = [(candidate, asset, royalty) for asset, royalty in sorted({op[1:] for op in operations})]
    operations += controls
    expected_amounts = [decimal(detail["view_raw"]) for detail in draft["claim_operations"]]
    fault_assets = sorted({address(asset) for asset in fault_assets})
    pre = Observation(f, before_head, owner).capture(operations, fault_assets)
    if plan_head["stateRoot"] == before_head["stateRoot"]:
        for op, row in zip(operations, plan["entries"]):
            if row["view_raw"] is not None:
                require(pre["rights"][operations.index(op)]["amount"] == row["view_raw"],
                        "A same-state plan amount differs from the direct independent read")
            if row["reason"] == "wallet_not_current_owner":
                require(pre["ownership"][str(op[0])] != owner, "Planner blocked the actual current owner")
    for operation, amount in zip(selected, expected_amounts):
        require(pre["ownership"][str(operation[0])] == owner and pre["rights"][operations.index(operation)]["amount"] == str(amount),
                "Reviewed operations changed after the confirmed block")
    gas = decimal(draft["network_gas"]["suggested_limit"])
    exact = {key: planned_tx[key] for key in ("from", "to", "data", "value")}
    exact["gas"] = hex(gas)
    raw = f.rpc.call("eth_call", [exact, before_head["number"]])
    words = [int(word, 16) for word in decode_words(raw)]
    require(words == [32, len(expected_amounts), *expected_amounts], "Latest padded-call returns differ from confirmed plan")
    require(f.head() == before_head, "Head changed before batch execution")
    pre.update(
        selected=[list(op) for op in selected],
        operations=[list(op) for op in operations],
        controls=[list(op) for op in controls],
        fault_assets=fault_assets,
        exact_padded_call_sha256=hashlib.sha256(raw.encode()).hexdigest(),
    )
    return pre


def _validate_receipt(f, before, plan, tx_hash):
    draft = plan["next_batch"]
    expected = draft["transaction"]
    tx = f.rpc.call("eth_getTransactionByHash", [tx_hash])
    receipt = f.rpc.call("eth_getTransactionReceipt", [tx_hash])
    head = f.head()
    gas_limit = decimal(draft["network_gas"]["suggested_limit"])
    require(tx["hash"] == receipt["transactionHash"] == tx_hash
            and tx["blockHash"] == receipt["blockHash"] == head["hash"]
            and tx["blockNumber"] == receipt["blockNumber"] == head["number"]
            and head["parentHash"] == before["head"]["hash"]
            and quantity(head["number"]) == quantity(before["head"]["number"]) + 1,
            "Exact canonical receipt block is not the successor of the pre-submit observation")
    require(head["transactions"] == [tx_hash], "Payout block includes another transaction")
    require(quantity(receipt["status"]) == 1 and address(tx["from"]) == address(expected["from"]) == before["owner"]
            and address(tx["to"]) == address(expected["to"]) and tx["input"].lower() == expected["data"].lower()
            and quantity(tx["gas"]) == gas_limit and quantity(tx["value"]) == quantity(expected["value"]) == 0
            and quantity(tx["nonce"]) == before["nonce"] and quantity(tx["chainId"]) == quantity(expected["chainId"]),
            "Included batch differs from the planned sender, router, calldata, gas or chain")
    used = quantity(receipt["gasUsed"])
    price = quantity(receipt["effectiveGasPrice"])
    require(0 < used <= gas_limit and price > 0 and price <= decimal(draft["network_gas"]["price_wei"]),
            "Actual gas exceeds the locally reviewed fee or gas budget")
    ledgers = {address(f.contracts["rewards"]): False, address(f.contracts["royalties"]): True}
    router = address(f.contracts["claim_router"])
    rows = []
    totals = []
    for log in receipt["logs"]:
        origin = address(log["address"])
        topics = log["topics"]
        if origin in ledgers and topics and topics[0].lower() == CLAIMED:
            require(len(topics) == 4, "Unexpected claim event layout")
            data = decode_words(log["data"])
            require(len(data) == 1, "Unexpected claim event amount layout")
            rows.append((int(topics[1], 16), _encoded_address(int(topics[2], 16)), ledgers[origin],
                         _encoded_address(int(topics[3], 16)), int(data[0], 16)))
        elif origin == router and topics and topics[0].lower() == BATCH:
            require(len(topics) == 2, "Unexpected batch summary layout")
            totals.append((_encoded_address(int(topics[1], 16)), tuple(int(word, 16) for word in decode_words(log["data"]))))
    expected_rows = [
        (*operation, before["owner"], decimal(detail["view_raw"]))
        for operation, detail in zip(decode_claims(expected["data"]), draft["claim_operations"])
    ]
    require(rows == expected_rows and totals == [(before["owner"], (len(rows),))],
            "Included ledger events do not match the ordered independent balances and batch")
    return head, rows, used, price


def verify(f, before, plan, tx_hash):
    """Read confirmed receipt and account deltas. This helper never submits."""
    post_head, rows, used, price = _validate_receipt(f, before, plan, tx_hash)
    operations = [tuple(op) for op in before["operations"]]
    paid = {row[:3]: row[-1] for row in rows}
    assets = defaultdict(int)
    ledgers = defaultdict(int)
    for (_, asset, royalty), amount in paid.items():
        assets[asset] += amount
        ledgers[("royalties" if royalty else "rewards") + "/" + asset] += amount
    after = Observation(f, post_head, before["owner"]).capture(operations, set(before["fault_assets"]))
    require(after["nonce"] == before["nonce"] + 1, "Confirmed batch does not consume exactly one owner nonce")
    require(after["ownership"] == before["ownership"] and after["custody"] == before["custody"]
            and after["router_balances"] == before["router_balances"],
            "Claim altered sampled ownership, principal custody, reserves or router retention")
    for op, pre, post in zip(operations, before["rights"], after["rights"]):
        if op in paid:
            require(pre["amount"] == str(paid[op]) and post["amount"] == "0", "Paid right did not drain exactly")
        else:
            require(pre == post, "Unpaid selected or control right changed")
    fee = used * price
    for asset, balance in before["wallet_balances"].items():
        expected = assets[asset] - (fee if asset == ZERO else 0)
        actual = int(after["wallet_balances"][asset]) - int(balance)
        require(actual == expected, "Payee balance delta differs from exact payouts plus separate gas")
    for key, values in before["books"].items():
        pre = {name: int(value) for name, value in values.items()}
        post = {name: int(value) for name, value in after["books"][key].items()}
        amount = ledgers[key]
        if amount == 0:
            require(post == pre, "Untouched ledger or currency book changed")
            continue
        require(post["balance"] == pre["balance"] - amount and post["orphaned"] == pre["orphaned"],
                "Payout altered raw backing or orphaned reserves incorrectly")
        if key.startswith("royalties/"):
            require(post["opening"] == post["pending"] == 0, "Healthy claimed currency was not settled")
            allocated = pre["opening"] + pre["pending"]
            require(post["liabilities"] == pre["liabilities"] + allocated - amount,
                    "Royalty liability did not reconcile after pending materialization")
        else:
            require(post["liabilities"] == pre["liabilities"] - amount, "LP liability did not decrease by exact payout")
    require(f.head() == post_head, "Head changed during receipt proof")
    return {
        "transaction_hash": tx_hash,
        "pre_block": {"number": before["head"]["number"], "hash": before["head"]["hash"]},
        "receipt_block": {"number": post_head["number"], "hash": post_head["hash"]},
        "receipt_gas_used": used,
        "effective_price_wei": str(price),
        "network_gas_paid_wei": str(fee),
        "paid_operations": [
            {"token_id": str(token), "asset": asset, "royalty": royalty, "owner": owner, "amount_raw": str(amount)}
            for token, asset, royalty, owner, amount in rows
        ],
        "wallet_balances_before": before["wallet_balances"],
        "wallet_balances_after": after["wallet_balances"],
        "books_before": before["books"],
        "books_after": after["books"],
        "unpaid_selected_and_control_checks": len(operations) - len(paid),
        "all_selected_rights_and_custody_checked": True,
        "read_only_proof": True,
    }


def capture_transfer(f, request, token_id, new_owner, *, fault_assets=()):
    """Capture affected funded balances before a planned local ownership change."""
    sender = address(request["wallet"])
    new_owner = address(new_owner)
    require(sender != new_owner, "Expected distinct owners")
    token_id = decimal(token_id) if isinstance(token_id, str) else token_id
    fields = [op for op in map(identity, request["claims"]) if op[0] == token_id]
    require(fields, "Transferred NFT is absent from the requested continuation")
    ops = sorted(set(fields) | {(token_id, ZERO, False), (token_id, f.contracts["zzz"], False)})
    faults = {address(asset) for asset in fault_assets}
    head = f.head()
    before = Observation(f, head, sender).capture(ops, faults)
    require(before["ownership"] == {str(token_id): sender}, "Wrong owner before transfer")
    require(any(row["amount"] is not None and decimal(row["amount"]) > 0 for row in before["rights"]),
            "Expected a funded unsettled right on the transferred NFT")
    before.update(operations=[list(op) for op in ops], token_id=str(token_id), new_owner=new_owner, fault_assets=sorted(faults))
    require(f.head() == head, "Head changed while reviewing the transfer")
    return before


def verify_transfer(f, before, tx_hash):
    head = f.head()
    receipt = f.rpc.call("eth_getTransactionReceipt", [tx_hash])
    require(head["parentHash"] == before["head"]["hash"] and head["transactions"] == [tx_hash]
            and receipt["transactionHash"] == tx_hash and receipt["blockHash"] == head["hash"]
            and quantity(receipt["status"]) == 1, "Transfer was not the sole actual confirmed operation")
    token = decimal(before["token_id"])
    events = [
        tuple(int(value, 16) for value in log["topics"][1:])
        for log in receipt["logs"]
        if address(log["address"]) == address(f.contracts["nft"])
        and log["topics"] and log["topics"][0].lower() == TRANSFER and log["data"] == "0x"
    ]
    require(events == [(int(before["owner"], 16), int(before["new_owner"], 16), token)], "Unexpected NFT transfer event")
    after = Observation(f, head, before["owner"]).capture(
        [tuple(op) for op in before["operations"]], set(before["fault_assets"])
    )
    require(after["ownership"] == {before["token_id"]: before["new_owner"]} and after["nonce"] == before["nonce"] + 1
            and after["rights"] == before["rights"] and after["books"] == before["books"]
            and after["custody"] == before["custody"], "Transfer changed funded rights, accounting or custody")
    require(f.head() == head, "Head changed during transfer verification")
    return {
        "transaction_hash": tx_hash,
        "block_hash": head["hash"],
        "token_id": before["token_id"],
        "previous_owner": before["owner"],
        "current_owner": before["new_owner"],
        "attached_rights": [
            {"asset": op[1], "royalty": op[2], **row}
            for op, row in zip(before["operations"], after["rights"])
        ],
    }
