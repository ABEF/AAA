"""Independently reconcile a completed E18 run before curating evidence."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


def load(folder, name):
    return json.loads((folder / f"{name}.json").read_bytes())


def gas_rows(data):
    rows = data["gas"]["isolated_receipts"]
    assert rows and len({row["receipt_hash"] for row in rows}) == len(rows)
    assert all(
        0 < row["gas_used"] <= row["padded_gas"] <= 24_000_000
        and row["padded_gas"] == (5 * row["estimated_gas"] + 3) // 4
        for row in rows
    )
    assert [row["block"] for row in rows] == sorted({row["block"] for row in rows})
    assert data["gas"]["total_gas_used"] == sum(row["gas_used"] for row in rows)
    return rows


def describe(rows):
    ordered = sorted(rows, key=lambda row: row["gas_used"], reverse=True)
    return {
        "receipts": len(rows),
        "gas_used_total": sum(row["gas_used"] for row in rows),
        "gas_used_largest_call": ordered[0]["gas_used"],
        "gas_used_largest_call_label": ordered[0]["label"],
        "estimated_gas_peak": max(row["estimated_gas"] for row in rows),
        "padded_gas_peak": max(row["padded_gas"] for row in rows),
        "padded_over_12m": sum(row["padded_gas"] > 12_000_000 for row in rows),
    }


def verify_backing(rows, occupied, moved):
    assert len(rows) == len(occupied)
    for row in rows:
        key = row["slot"], row["index"]
        asset = occupied[key]
        amount = int(asset["amount"]) if key in moved else 0
        assert row["asset"] == asset["asset"] and row["role"] == asset["role"]
        assert int(asset["initial_source"]) == int(row["source"]) + amount
        assert int(asset["initial_destination"]) == int(row["destination"]) - amount


def check(folder):
    result = load(folder, "RESULT")
    assert result["status"] == "PASS" and result["public_transactions"] == 0
    assert result["source_graph_instances"] == result["target_graph_instances"] == 39
    shared = load(folder, "HANDOFF_SHARED")
    commit_info = load(folder, "HANDOFF_COMMIT")
    abort_info = load(folder, "HANDOFF_ABORT")
    branch_origin = load(folder, "BRANCH_ORIGIN")
    commit, abort = commit_info["branch"], abort_info["branch"]
    assert commit["phase"] == [3, 3, 0, 5] and abort["phase"] == [0, 0, 4, 7]
    assert branch_origin["commit_archived_before_revert"] == commit_info["head"]
    assert branch_origin["no_outstanding_intent"] is True
    assert result["head"] == abort_info["head"]

    domain_names = ("nft", "vault", "membership", "rewards", "royalties", "fees")
    assert len(shared["record_counts"]) == len(shared["domain_roots"]) == len(domain_names)
    assert sum(shared["record_counts"]) == shared["record_count"]
    prefix, success, restore = map(gas_rows, (shared, commit, abort))
    notice = gas_rows(load(folder, "HANDOFF_ANNOUNCE"))
    assert len(notice) == 1 and notice[0]["label"] == "startPreparation"
    parked = load(folder, "SOURCE_PARKED")
    assert 0 < parked["gas_used"] <= parked["padded"] == (5 * parked["estimate"] + 3) // 4 <= 24_000_000
    assert parked["pre_group"]["main"] > 0 and parked["parked_group"]["main"] == 0
    assert parked["pre_group"]["status"] == 1 and parked["parked_group"]["status"] == 4
    prefix_counts = Counter(row["label"] for row in prefix)
    prefix_expected = Counter({"freeze": 1, "completeImport": 1})
    for domain, count in zip(domain_names, shared["record_counts"], strict=True):
        prefix_expected[f"settle/{domain}"] += 1
        for offset in range(0, count, 8):
            prefix_expected[f"exportRows/{domain}/{offset}"] += 1
            prefix_expected[f"importRows/{domain}/{offset}"] += 1
    assert prefix_counts == prefix_expected
    assert prefix[-1]["block"] == int(branch_origin["same_exact_restored_head"]["number"], 16)
    assert min(success[0]["block"], restore[0]["block"]) == prefix[-1]["block"] + 1

    assets = shared["funding"]
    occupied = {(row["slot"], row["index"]): row for row in assets}
    positive = {key for key, row in occupied.items() if int(row["amount"]) > 0}
    moved = {tuple(key) for key in abort["funded_legs"]}
    assert shared["funding_legs"] == len(occupied) == len(assets) == sum(shared["asset_counts"])
    assert {tuple(key) for key in commit["funded_legs"]} == set(occupied)
    assert len(moved) == 2 and moved < positive
    verify_backing(commit["funded_balances"], occupied, set(occupied))
    verify_backing(commit["final_balances"], occupied, set(occupied))
    verify_backing(abort["funded_balances"], occupied, moved)
    verify_backing(abort["final_balances"], occupied, set())
    assert [row["function"] for row in abort["negative_checks"]] == [
        "commit()", "finishAbort()", "returnFunds(uint8,uint256)", "returnFunds(uint8,uint256)"
    ]

    rights_commit = load(folder, "RIGHTS_commit")
    rights_abort = load(folder, "RIGHTS_abort")
    frozen = rights_commit["after_settle"]["financial"]
    assert frozen == rights_commit["after_commit"]["financial"]
    assert frozen == rights_abort["after_settle"]["financial"]
    assert frozen == rights_abort["after_finish_abort"]["financial"]
    nfts = list(frozen["nfts"].values())
    assert len(nfts) == shared["dimensions"]["nfts"]
    assert any(row["owner"] != row["originalRecipient"] for row in nfts)
    assert len({row["owner"] for row in nfts}) > 1 and len({row["weightOf"] for row in nfts}) > 2
    assert rights_abort["after_finish_abort"]["source"]["paused"] == 1
    successful_probes = rights_commit["after_commit"]["claimSimulations"]
    assert successful_probes == rights_abort["after_finish_abort"]["claimSimulations"]
    payout_counts = {}
    for mode, branch in (("commit", success), ("abort", restore)):
        paid = load(folder, f"HOLDER_PAYOUTS_{mode}")
        assert len(paid) == 2 and {row["role"] for row in paid} == {"rewards", "royalties"}
        for row in paid:
            assert {key: row[key] for key in ("role", "asset", "nft", "owner", "amount")} in successful_probes
            assert 0 < row["actualGas"] <= row["paddedGas"] <= 12_000_000
            assert row["paddedGas"] == (6 * row["estimatedGas"] + 4) // 5
            assert row["gasFeeWei"] >= 0 and int(row["after"]["number"], 16) > branch[-1]["block"]
        payout_counts[mode] = {
            "receipts": len(paid),
            "gas_used_total": sum(row["actualGas"] for row in paid),
            "padded_gas_peak": max(row["paddedGas"] for row in paid),
        }
    canonical = json.dumps(frozen, sort_keys=True, separators=(",", ":")).encode()
    return {
        "offline_check_passed": True,
        "record_counts": dict(zip(domain_names, shared["record_counts"], strict=True)),
        "asset_counts": dict(zip(domain_names, shared["asset_counts"], strict=True)),
        "total_record_count": shared["record_count"],
        "nft_count": len(nfts),
        "holding_addresses": len({row["owner"] for row in nfts}),
        "active_count": sum(bool(row["collectiveEligible"]) for row in nfts),
        "claim_probes_per_branch": len(successful_probes),
        "actual_claims": payout_counts,
        "captured_nonzero_funding_legs": len(positive),
        "abort_returned_nonzero_legs": len(moved),
        "restored_and_migrated_rights_sha256": hashlib.sha256(canonical).hexdigest(),
        "state_root": shared["state_root"],
        "notice": describe(notice),
        "park": {name: parked[name] for name in ("gas_used", "estimate", "padded")},
        "shared": describe(prefix),
        "commit_tail": describe(success),
        "abort_tail": describe(restore),
        "complete_success": describe(prefix + success),
        "complete_abort": describe(prefix + restore),
    }


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2, sort_keys=True))
