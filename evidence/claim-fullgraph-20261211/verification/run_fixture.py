"""Restore the reviewed 39-contract fixture solely for new mixed claim cases."""

import ast
import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path


BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
PRIOR = ROOT / "cache-q03-fullgraph-20261203" / "run_reconstruction.py"
PRIOR_DIGEST = "ed5651f8ce223629a382b896e75355a2d56ac7253a4d8a3d2e31c055b8b63fed"
ENTRANT = "0x000000000000000000000000000000000000b0b1"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)
        stream.write("\n")


def prepare_claim_population(fixture, native, output):
    require = native.require
    fixture.artifacts.check_sources()
    fixture.assert_prefix(999)
    require(len(fixture.ids) == len(set(fixture.ids)) == 1000, "Exact 1000 fixture NFT IDs")
    require(len(fixture.royalty_tokens) == len(set(fixture.royalty_tokens)) == 64, "Exact 64 fixture royalty tokens")
    require(fixture.node.pending is None, "Refuse any uncertain transaction before setup")
    nft_id = fixture.ids[-1]
    require(fixture.read("nft", "ownerOf(uint256)", nft_id) == [int(ENTRANT, 16)], "Unchanged last NFT owner")
    require(fixture.read("vault", "sharesOf(uint256)", nft_id) == [0], "Unchanged dormant entrant")
    before = fixture.head()
    prior_group = fixture.read("vault", "group(uint256)", fixture.bucket)
    main = prior_group[1]
    residual = fixture.read("liquidity", "secondaryId(uint256)", main)[0]
    require(main != 0 and residual != 0 and residual != main, "Actual primary and secondary LPs")
    allowance = fixture.read("zzz", "allowance(address,address)", ENTRANT, fixture.contracts["activation_entry"])
    bounds = fixture.read("oracle", "priceBounds(address)", native.ZERO)
    digits = fixture.read("oracle", "tokenDecimals(address)", native.ZERO)
    require(digits == [18] and len(bounds) == 3 and 0 < bounds[0] <= bounds[1], "Actual current native-price bounds")
    amount = (110 * native.UNIT * 10**18 + bounds[0] - 1) // bounds[0]
    policy = fixture.read("protocol_policy", "entryFingerprint()")[0]
    signature = "executeReviewed((uint256,bytes32,address,uint256,uint128,uint256,bool),uint16,bytes32)"
    payload = native.encode(signature, nft_id, native.POOL, native.ZERO, amount, 1,
                            int(before["timestamp"], 16) + 600, 0, 300, policy)
    require(fixture.head() == before, "Exact fixture head before last activation")
    row = fixture.send_as(ENTRANT, "fixture setup: last 1000th NFT native activation", "activation_entry",
                          payload, value=amount, cap=32_000_000, padding=2000)
    fixture.assert_prefix(1000)
    require(fixture.read("royalties", "totalWeight()") == [1500], "Expected 1500 total royalty ticket weight")
    require(fixture.read("vault", "sharesOf(uint256)", nft_id)[0] > 0, "Actual nonzero entrant shares")
    require(fixture.read("vault", "group(uint256)", fixture.bucket)[1] == main, "Primary LP preserved")
    require(fixture.read("liquidity", "secondaryId(uint256)", main) == [residual], "Secondary LP preserved")
    require(fixture.read("zzz", "allowance(address,address)", ENTRANT, fixture.contracts["activation_entry"]) == allowance,
            "Native activation preserves historical ZZZ grant")
    for asset in [native.ZERO, *fixture.royalty_tokens]:
        royalty_owner = fixture.contracts["royalties"]
        balance = int(fixture.rpc.call("eth_getBalance", [royalty_owner, "latest"]), 16) if asset == native.ZERO else fixture.read(asset, "balanceOf(address)", royalty_owner)[0]
        require(balance == 2996 and fixture.read("royalties", "liabilities(address)", asset) == [2996], "Exact opening royalties remain funded")
        require(fixture.read("royalties", "eligibleCount(address)", asset) == [1000], "Healthy royalty cohort enrolled")
        require(fixture.read("royalties", "claimable(uint256,address)", nft_id, asset) == [0], "New entrant receives no prior opening receipts")
    head = fixture.head()
    require(head["hash"] == row["receipt"]["blockHash"] and fixture.node.pending is None, "Confirmed final fixture setup")
    fixture.artifacts.check_sources()
    fixture.node.guard()
    native.save(output / "CLAIM_FIXTURE_READY.json", {
        "kind": "fixture_setup_not_claim_qualification",
        "normal_build": fixture.artifacts.profile,
        "runtime_pins_verified": True,
        "owned_node_pid": fixture.node.proc.pid,
        "head_block_number": int(head["number"], 16),
        "head_block_hash": head["hash"],
        "head_account_state_root": head["stateRoot"],
        "minted_nfts": 1000,
        "activated_nfts": 1000,
        "royalty_currencies_including_native": 65,
        "royalty_opening_backed_units_each": 2996,
        "old_opening_ticket_weight": 1499,
        "active_eligibility_ticket_weight": 1500,
        "primary_and_secondary_v4_positions": 2,
        "entry_setup_transactions": 1,
        "entry_setup_transaction": row["receipt"]["transactionHash"],
        "entry_setup_full20_percent_padded_gas": row["padded_gas"],
        "previous_qualification_tests_rerun": 0,
        "public_transactions": 0,
    })
    print(json.dumps({"stage": "verified_real39_1000_active_claim_fixture", "head": head["number"]}), flush=True)
    return head


def run_scenario(fixture, native, output, collector):
    head = prepare_claim_population(fixture, native, output)
    ready = output.parent / "READY.json"
    expiry = min(time.monotonic() + 1200, fixture.node.deadline)
    while not ready.is_file():
        native.require(time.monotonic() < expiry, "New scenario source gate did not arrive within its bounded wait")
        native.require(fixture.node.pending is None and fixture.node.proc.poll() is None, "Owned fixture remains idle and alive")
        time.sleep(1)
    plan = json.loads(ready.read_bytes())
    native.require(set(plan) == {"schema", "sources"} and plan["schema"] == 1, "Pinned claim scenario source gate")
    sources = plan["sources"]
    native.require(isinstance(sources, dict) and "scenario.py" in sources, "Explicitly reviewed scenario module and dependencies")
    for name, digest in sources.items():
        target = (BASE / name).resolve()
        native.require(target.is_relative_to(BASE.resolve()) and sha256(target) == digest, "Reviewed exact scenario source bytes")
    native.require(fixture.head() == head and fixture.node.pending is None, "Root before first claim scenario is unchanged")
    spec = importlib.util.spec_from_file_location("real39_claim_scenario", BASE / "scenario.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    sys.path.insert(0, str(BASE))
    spec.loader.exec_module(module)
    result = module.run(fixture, native, output)
    native.require(fixture.node.pending is None, "All isolated claim submissions settled before cleanup")
    fixture.artifacts.check_sources()
    fixture.node.guard()
    native.save(output / "RESULT.json", {
        "kind": "new_real39_claim_scenario",
        "old_profile_reruns": 0,
        "equivalence_evidence_sha256": sha256(output / "STATE_EQUIVALENCE.json"),
        "scenario_source_gate_sha256": sha256(ready),
        "scenario": result,
        "guard": collector.summary(),
        "public_transactions": 0,
    })


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempt", required=True, choices=("attempt-01", "attempt-02", "attempt-03"))
    args = parser.parse_args()
    output = BASE / args.attempt
    if output.exists() or sha256(PRIOR) != PRIOR_DIGEST:
        raise ValueError("Exclusive new attempt or pinned prior reconstruction prerequisite failed")
    original = PRIOR.read_text(encoding="utf-8")
    needle = "out=B/'reconstruction-001';f=C.Fixture(out)"
    if original.count(needle) != 1:
        raise ValueError("Unexpected original replay output hook")
    revised = original.replace(needle, "N.WORK=NEWBASE;out=NEW_OUTPUT;f=C.Fixture(out)")
    start = revised.index("  # NEW helper/source gate and smoke happen only after exact reconstruction.")
    end = revised.index(" except BaseException as e:", start)
    revised = revised[:start] + "  NEW_CALLBACK(f,N,out,collector)\n" + revised[end:]
    revised = revised.replace("if __name__=='__main__':main()", "")
    ast.parse(revised)
    namespace = {"__file__": str(PRIOR), "__name__": "new_claim_fixture_adapter",
                 "NEWBASE": BASE, "NEW_OUTPUT": output, "NEW_CALLBACK": run_scenario}
    exec(compile(revised, "<claim_fixture_replay_adapter>", "exec"), namespace)
    write_json(BASE / (args.attempt + "-plan.json"), {
        "original_reconstruction_source_sha256": PRIOR_DIGEST,
        "adapter_source_sha256": sha256(Path(__file__)),
        "adapted_body_sha256": hashlib.sha256(revised.encode()).hexdigest(),
        "source_equivalent_known_included_setup_replays": 986,
        "previous_case_and_smoke_section_replaced": True,
        "exclusive_new_loopback_node": True,
        "no_unreviewed_mutation_modes": True,
    })
    namespace["main"]()


if __name__ == "__main__":
    main()
