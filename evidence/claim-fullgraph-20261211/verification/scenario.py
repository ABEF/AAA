"""Exercise the normal unsigned HTTP planner on the recovered owned fixture."""

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import time

from claim_transport import observe_wire, serve_claims
from frontend_api.service import Projection
from proof import (Observation, capture, capture_transfer, identity, require,
                   verify, verify_plan, verify_replan, verify_transfer)


ROOT = Path(__file__).resolve().parents[1]
CAP = 12_000_000
ENTRANT = "0x000000000000000000000000000000000000b0b1"
RUNTIME_RECORD = "evidence/q03-fullgraph-20261203/RUNTIME_VERIFICATION.json"
NORMAL_HELPER = "reports/full-claim-admission-20261120/tools/normal_admission.py"
REVIEWED = {
    RUNTIME_RECORD: "cc60a79bcb79d0245a3be3b93b2273c11afef0214d96d01f3efda4b578464821",
    NORMAL_HELPER: "18c7a8fc38e8e16b90569d6faf056e787e98a44c19702f5dd2174882f58608b6",
    "reports/full-claim-admission-20261120/tools/native_fixture.py": "734736e6bb8fdb6435c6703d44d3df9cd30476e6980fbd2126ee068d699dba9a",
}
ROLE_ALIASES = {"royalties": "royalty_rewards", "handoff": "canonical",
                "budget": "migration_budget", "principal_exit": "migration"}


def sha256(value):
    return hashlib.sha256(value).hexdigest()


def save(path, value):
    raw = json.dumps(value, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n"
    require(len(raw) <= 1024 * 1024, "Private JSON qualification record bound")
    with path.open("xb") as stream:
        stream.write(raw)
    return sha256(raw)


def prepare_config(fixture, native, rpc_port, folder):
    for path, digest in REVIEWED.items():
        require(sha256((ROOT / path).read_bytes()) == digest, "Retained prerequisite source or proof changed")
    spec = importlib.util.spec_from_file_location("retained_normal_claim_configuration", ROOT / NORMAL_HELPER)
    normal = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(normal)
    proof = json.loads((ROOT / RUNTIME_RECORD).read_bytes())
    require(proof["complete"] is True and proof["instance_count"] == 39
            and proof["build_profile"] == fixture.artifacts.profile, "Pinned actual 39-contract bitmap construction")
    runtime = {row["role"]: row["actual_runtime_keccak256"] for row in proof["proof"]["verified_instances"]}
    require(len(runtime) == 39, "Independent runtime roles must be unique")
    external = {**native.NATIVE_HASHES, "seadrop": native.P.SEADROP_HASH}
    expected = {}
    for role in normal.ROLES:
        expected[role] = (external[role] if role in external else runtime[ROLE_ALIASES.get(role, role)])
        require(fixture.runtime_pins[role] == expected[role], "Restored role pin diverges from reviewed creation proof")
        if role in external:
            address = native.P.SEADROP if role == "seadrop" else native.P.NATIVE[role]
            require(fixture.contracts[role] == address, "Pinned external fixture address differs")
    require(fixture.contracts["zzz"] == native.P.NATIVE["zzz"]
            and fixture.runtime_pins["zzz"] == external["zzz"], "Pinned fixed ZZZ fixture identity")
    assets = [{"address": native.ZERO, "decimals": 18, "symbol": "ETH", "code_hash": None},
              {"address": fixture.contracts["zzz"], "decimals": 18,
               "symbol": "ZZZ", "code_hash": external["zzz"]}]
    for i, target in enumerate(fixture.royalty_tokens):
        role = f"currency_{i}"
        require(target == fixture.contracts[role], "Reviewed fixture currency address differs")
        assets.append({"address": target, "decimals": 6, "symbol": f"R{i}",
                       "code_hash": fixture.runtime_pins[role]})
    require(len(assets) == 66, "Complete ETH, ZZZ and 64 royalty token descriptors")
    path = ROOT / "cache-q03-fullgraph-20261203/preflight-002/construction/01-create-access.json"
    capture = path.read_bytes()
    pin = proof["proof"]["trace_and_receipt_pins"]["01-create-access-trace.json.gz"]["receipt_sha256"]
    require(sha256(capture) == pin, "First Access CREATE receipt is byte-exact")
    receipt = json.loads(capture)["receipt"]
    first = fixture.rpc.call("eth_getBlockByNumber", [receipt["blockNumber"], False])
    require(first["hash"] == receipt["blockHash"] and receipt["status"] == "0x1"
            and receipt["contractAddress"].lower() == fixture.contracts["access"],
            "Restored chain contains the exact successful first deployment anchor")
    config = normal.build_configuration(fixture.contracts, assets, chain_id=4663,
        deployment_block=int(first["number"], 16), deployment_block_hash=first["hash"],
        expected_runtime_pins=expected, rpc_urls=[f"http://127.0.0.1:{rpc_port}"])
    projection = Projection(config)
    policy = normal.transaction_configuration(projection)
    return config, policy, {"normal_graph_roles": len(expected), "descriptor_count": len(assets),
        "deployment_block": int(first["number"], 16), "deployment_block_hash": first["hash"],
        "projection_sha256": projection.identity, "private_configuration_sha256": save(folder / "CONFIG_PRIVATE.json", config),
        "private_fee_policy_sha256": save(folder / "FEE_POLICY_PRIVATE.json", policy),
        "full_runtime_and_binding_gate": "frontend_api.service.Projection._verify_deployment",
        "claim_policy": {"cap": CAP, "padding_percent": 20, "confirmations": config["confirmations"],
                         "max_block_age_seconds": config["max_block_age_seconds"]}}


def as_selection(rows):
    return [{key: row[key] for key in ("token_id", "asset", "royalty")} for row in rows]


def request(owner, claims):
    return {"action": "claim", "wallet": owner, "claims": as_selection(claims)}


def build_selection(fixture, owner, zero):
    header = fixture.head()
    observer = Observation(fixture, header, owner)
    rows = []
    expected_amounts = []
    for i, token in enumerate(fixture.ids[:24]):
        claims = [(zero, False)]
        if i % 3 == 2:
            # Mix distinct royalty assets while keeping all LP claims in native ETH.
            claims.append((fixture.royalty_tokens[0] if i % 2 == 1 else zero, True))
        for asset, royalty in claims:
            row = {"token_id": str(token), "asset": asset, "royalty": royalty}
            ledger = "royalties" if royalty else "rewards"
            amount = observer.scalar(ledger, "claimable(uint256,address)", token, asset)
            require(amount > 0, "The 32-entry foreground selection must be funded")
            rows.append(row)
            expected_amounts.append(str(amount))
    observer.finish()
    require(len(rows) == 32 and len({identity(row) for row in rows}) == 32,
            "Exactly 32 distinct funded LP/royalty selections")
    return request(owner, rows), expected_amounts


def execute(fixture, native, folder, label, plan, payload, fault_assets=()):
    before = capture(fixture, plan, payload, fault_assets=fault_assets)
    raw = plan["next_batch"]["transaction"]
    require(set(raw) == {"from", "to", "data", "value", "chainId"}
            and raw["to"] == fixture.contracts["claim_router"]
            and raw["from"] in (native.SENDER, ENTRANT)
            and raw["value"] == "0x0" and int(raw["chainId"], 16) == 4663,
            "Exact disposable sender and sealed local claim router")
    gas = plan["next_batch"]["network_gas"]
    padded = int(gas["suggested_limit"])
    user_tx = {key: raw[key] for key in ("from", "to", "data", "value")}
    trial = {**user_tx, "gas": hex(CAP)}
    estimate = int(fixture.rpc.call("eth_estimateGas", [trial, "latest"]), 16)
    price = int(fixture.rpc.call("eth_gasPrice", []), 16)
    require(21_000 <= estimate and (estimate * 120 + 99) // 100 <= padded <= CAP
            and price == int(gas["price_wei"]), "Fresh execution still fits the exact reviewed padded gas and fee")
    nonce = fixture.rpc.call("eth_getTransactionCount", [raw["from"], "latest"])
    require(nonce == fixture.rpc.call("eth_getTransactionCount", [raw["from"], "pending"]),
            "No pending sender transaction")
    tx = {**user_tx, "gas": hex(padded), "nonce": nonce, "gasPrice": hex(price)}
    fixture.node.guard()
    require(fixture.head()["hash"] == plan["provenance"]["block_hash"]
            and time.time() < plan["next_batch"]["expires_at"] and fixture.node.pending is None,
            "Confirmed plan still current immediately before intentional local fixture send")
    save(folder / f"{label}-PRESTATE_PRIVATE.json", before)
    intent_sha = save(folder / f"{label}-INTENT_PRIVATE.json", {"transaction": tx,
        "source_plan_block_hash": plan["provenance"]["block_hash"], "fresh_estimate": estimate,
        "reviewed_padded_gas": padded})
    fixture.node.reviewed = copy.deepcopy(tx)
    fixture.node.pending = "submission_uncertain_do_not_resend"
    tx_hash = fixture.node.mutate("eth_sendTransaction", [tx])
    fixture.node.pending = tx_hash
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        receipt = fixture.rpc.call("eth_getTransactionReceipt", [tx_hash])
        if receipt is not None:
            break
        time.sleep(.05)
    else:
        raise ValueError("Isolated claim receipt unresolved")
    require(receipt["status"] == "0x1", "Included local claim did not succeed")
    included = fixture.rpc.call("eth_getTransactionByHash", [tx_hash])
    require(included["input"] == tx["data"] and included["to"].lower() == tx["to"]
            and included["from"].lower() == tx["from"] and included["nonce"] == tx["nonce"]
            and included["gas"] == tx["gas"] and included["gasPrice"] == tx["gasPrice"]
            and included["value"] == tx["value"], "Exact included reviewed envelope differs")
    fixture.node.pending = None
    save(folder / f"{label}-SUBMISSION_PRIVATE.json", {"receipt": receipt, "transaction": included})
    result = verify(fixture, before, plan, tx_hash)
    result["intent_sha256"] = intent_sha
    result["fresh_execution_estimate"] = estimate
    save(folder / f"{label}-PROOF.json", result)
    return result


def funded_controls(fixture, owner, zero):
    # Used only if the first 32 all fit. Keep controls on other funded rights.
    return [{"token_id": str(fixture.ids[24]), "asset": zero, "royalty": False},
            {"token_id": str(fixture.ids[25]), "asset": fixture.royalty_tokens[0], "royalty": True},
            {"token_id": str(fixture.ids[26]), "asset": zero, "royalty": True}]


def fault_entitlement(fixture, owner, row):
    read = Observation(fixture, fixture.head(), owner)
    amount = read.scalar("royalties", "claimable(uint256,address)", int(row["token_id"]), row["asset"])
    read.finish()
    require(amount > 0, "Fault control starts with a funded right")
    return str(amount)


def freshen_fixture_clock(fixture):
    wall = int(time.time())
    head = fixture.head()
    stamp = int(head["timestamp"], 16)
    if wall - stamp > 55:
        fixture.advance(wall)
        return {"previous_timestamp": stamp, "local_forward_timestamp": wall,
                "reason": "Match the real service clock for the isolated historical fixture"}
    require(stamp <= wall + 30, "Isolated head is too far ahead of real service clock")
    return None


def run(fixture, native, output):
    folder = output / "mixed-claims"
    folder.mkdir()
    owner = native.SENDER
    fixture.artifacts.check_sources()
    fixture.node.guard()
    require(fixture.read("royalties", "activationCount()") == [1000]
            and len(fixture.ids) == 1000 and len(fixture.royalty_tokens) == 64,
            "Full active bitmap population and admitted royalty fixture required")
    clock = freshen_fixture_clock(fixture)
    full, expected = build_selection(fixture, owner, native.ZERO)
    plans, executions = {}, []
    with observe_wire(fixture, folder / "RPC_WIRE_PRIVATE.jsonl") as (port, wire):
        config, policy, setup = prepare_config(fixture, native, port, folder)
        save(folder / "SETUP.json", {**setup, "initial_clock": clock, "initial_selection_funded_units": expected})
        with serve_claims(config, policy, wire) as api:
            def plan(label, payload, *, accept_global_refusal=False):
                freshen_fixture_clock(fixture)
                head = fixture.head()
                initial = fixture.rpc.call("eth_getTransactionCount", [payload["wallet"], "latest"])
                attempt = api.plan(payload)
                save(folder / f"{label}-PLAN.json", {"request": payload, **attempt})
                require(fixture.head() == head and initial == fixture.rpc.call("eth_getTransactionCount", [payload["wallet"], "latest"]),
                        "Unsigned planning made no mutation")
                require(attempt["rpc"]["physical_rpc_posts"] <= 2048, "Existing production post limit")
                if attempt["status"] != 200:
                    require(accept_global_refusal and attempt["status"] == 503
                            and attempt["result"] == {"error": "claim_planning_unavailable"},
                            f"Normal HTTP claim plan did not succeed: {label}")
                    plans[label] = {"status": attempt["status"], "unavailable": True,
                                    "seconds": attempt["elapsed_seconds"], "rpc": attempt["rpc"]}
                    return None
                response = attempt["result"]
                ops = verify_plan(response, payload)
                require(response["provenance"]["block_hash"] == head["hash"], "Verified local single-confirmation snapshot")
                plans[label] = {"status": 200, "selection": len(payload["claims"]), "next": len(ops),
                                "remaining": len(response["remaining_claims"]),
                                "seconds": attempt["elapsed_seconds"], "rpc": attempt["rpc"],
                                "draft_gas": response["next_batch"]["network_gas"] if ops else None,
                                "trial_outcomes": [item["outcome"] for item in response["planning"]["attempts"]]}
                print(json.dumps({"claim_rehearsal_stage": label, "selection": len(payload["claims"]),
                                  "next": len(ops), "seconds": attempt["elapsed_seconds"],
                                  "physical_rpc_posts": attempt["rpc"]["physical_rpc_posts"]}), flush=True)
                return response

            initial = plan("01-initial-32", full)
            require(initial["next_batch"] is not None, "Healthy populated 32-entry selection produced no draft")
            chosen = verify_plan(initial, full)
            require({operation[2] for operation in chosen} == {True, False}, "First draft must exercise both claim ledgers")
            require([row["view_raw"] for row in initial["entries"]] == expected,
                    "API funded amounts differ from independent snapshot")
            executions.append(execute(fixture, native, folder, "01-mixed", initial, full))

            remainder = request(owner, initial["remaining_claims"]) if initial["remaining_claims"] else full
            continued = plan("02-confirmed-replan", remainder)
            if initial["remaining_claims"]:
                verify_replan(initial, remainder, continued)
                controls = remainder
            else:
                require(all(row["status"] == "zero" for row in continued["entries"]),
                        "Replan after complete confirmation left prior paid claims")
                controls = request(owner, funded_controls(fixture, owner, native.ZERO))

            # Keep the new owner case distinct from the controlled currency fault.
            moved = int(controls["claims"][0]["token_id"])
            fault_row = next(row for row in reversed(controls["claims"]) if row["royalty"]
                             and row["asset"] != native.ZERO and int(row["token_id"]) != moved)
            fault_asset = fault_row["asset"]
            expected_fault_right = fault_entitlement(fixture, owner, fault_row)
            prior_transfer = capture_transfer(fixture, controls, moved, ENTRANT)
            save(folder / "TRANSFER_PRESTATE_PRIVATE.json", prior_transfer)
            transfer_data = native.encode("transferFrom(address,address,uint256)", owner, ENTRANT, moved)
            transfer = fixture.send_as(owner, "claim scenario NFT ownership change", "nft", transfer_data,
                                       cap=24_000_000, padding=2500)
            transfer_proof = verify_transfer(fixture, prior_transfer, transfer["receipt"]["transactionHash"])
            save(folder / "TRANSFER_PROOF.json", transfer_proof)

            fixture.configure(fault_asset, "failFor(address)", fixture.contracts["royalties"])
            isolated = plan("03-fault-and-owner", controls, accept_global_refusal=True)
            if isolated is not None:
                moved_rows = [entry for entry in isolated["entries"] if int(entry["token_id"]) == moved]
                require(moved_rows and all(row["status"] == "blocked" and row["reason"] == "wallet_not_current_owner"
                                          for row in moved_rows), "Transferred former-owner selection must remain visibly blocked")
                unavailable = [row for row in isolated["entries"] if row["royalty"] and row["asset"] == fault_asset]
                require(unavailable and all(row["status"] == "unavailable" and row["view_raw"] is None
                                            for row in unavailable), "Affected royalty entries must remain explicitly unavailable")
                require(isolated["next_batch"] is not None, "Healthy existing rights still produce a fresh draft")
                executions.append(execute(fixture, native, folder, "03-healthy-during-fault", isolated, controls, (fault_asset,)))
            fixture.configure(fault_asset, "failFor(address)", native.ZERO)
            after_fault = controls if isolated is None else request(owner, isolated["remaining_claims"])
            recovered = plan("04-recovered-original-owner", after_fault)
            require(any(row["status"] == "blocked" and row["reason"] == "wallet_not_current_owner"
                        for row in recovered["entries"] if int(row["token_id"]) == moved),
                    "Former owner remains blocked after currency recovery")
            fault_right = next(row for row in recovered["entries"] if identity(row) == identity(fault_row))
            require(fault_right["view_raw"] == expected_fault_right,
                    "Recovered claim preserves the exact funded amount observed before the fault")
            new_request = request(ENTRANT, [row for row in controls["claims"] if int(row["token_id"]) == moved])
            new_owner = plan("05-current-owner", new_request)
            require(new_owner["next_batch"] is not None and len(verify_plan(new_owner, new_request)) == len(new_request["claims"]),
                    "Actual current owner receives reviewed unpaid rights")
            attached = {(row["asset"], row["royalty"]): row["amount"] for row in transfer_proof["attached_rights"]}
            require(all(attached[(row["asset"], row["royalty"])] == row["view_raw"] for row in new_owner["entries"]),
                    "New owner draft keeps exact previously attached rights")
            executions.append(execute(fixture, native, folder, "05-current-owner", new_owner, new_request))

    fixture.artifacts.check_sources()
    result = {"schema": 1, "normal_unsigned_http_worker": True, "read_only_rpc_forwarder": True,
              "setup": setup, "plans": plans, "executions": executions, "transfer": transfer_proof,
              "initial_selection_count": 32, "full_healthy_in_first_draft": len(chosen) == 32,
              "faulted_plan_globally_refused": isolated is None,
              "recovered_faulted_right": {**fault_row, "retained_raw_units": expected_fault_right},
              "selected_current_owner_and_funding_checks_passed": True,
              "unchanged_contract_and_gas_guards": True, "production_approved": False}
    save(folder / "RESULT.json", result)
    return result
