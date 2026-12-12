"""Independent raw-unit and authority checks for the isolated E18 fixture."""

import hashlib
import json
from pathlib import Path

from zzz_ops.abi import calldata, decode_words, keccak256


ETH = "0x" + "0" * 40
DOMAINS = {1: "vault", 3: "rewards", 4: "royalties", 5: "fees"}


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def address(word):
    require(0 <= word < 2**160, "Expected a padded address")
    return f"0x{word:040x}"


def hex_word(word):
    return f"0x{word:064x}"


def record_words(raw, count):
    require(len(raw) == count * 32, "Unexpected width in an authenticated accounting record")
    return [int.from_bytes(raw[offset:offset + 32], "big") for offset in range(0, len(raw), 32)]


def fixture_calldata(signature, *args):
    """Keep the original selector and authorize the fixture's native asset sentinel."""
    types = signature[signature.index("(") + 1:-1].split(",")
    native_indices = {index for index, value in enumerate(args) if types[index] == "address" and value == ETH}
    encoded = calldata(signature, *(address(1) if index in native_indices else value for index, value in enumerate(args)))
    if not native_indices:
        return encoded
    words = decode_words("0x" + encoded[10:])
    return encoded[:10] + "".join("0" * 64 if index in native_indices else word for index, word in enumerate(words))


class Reads:
    def __init__(self, fixture):
        self.rpc = fixture.rpc
        self.header = self.rpc.call("eth_getBlockByNumber", ["latest", False])
        self.block = self.header["number"]

    def call(self, target, signature, *args, count=1, sender=None):
        call = {"to": target, "data": fixture_calldata(signature, *args)}
        if sender is not None:
            call["from"] = sender
        result = [int(word, 16) for word in decode_words(self.rpc.call("eth_call", [call, self.block]))]
        require(len(result) == count, f"Unexpected {signature} ABI result length at {target}")
        return result[0] if count == 1 else result

    def balance(self, account, token):
        if token == ETH:
            return int(self.rpc.call("eth_getBalance", [account, self.block]), 16)
        return self.call(token, "balanceOf(address)", account)

    def final_header(self):
        head = self.rpc.call("eth_getBlockByNumber", ["latest", False])
        require(head["number"] == self.block and head["hash"] == self.header["hash"],
                "The isolated chain changed during a checkpoint")
        return {key: head[key] for key in ("number", "hash", "timestamp")}


class RightsRecorder:
    def __init__(self, f, source, destination, nft_ids, principal_token, royalty_assets):
        self.f = f
        self.source = source
        self.destination = destination
        self.ids = tuple(nft_ids)
        self.principal_assets = (ETH, principal_token.lower())
        self.royalty_assets = tuple(token.lower() for token in royalty_assets)
        self.records = {}

    def lifecycle(self, reads, peer):
        access, handoff = peer["access"], peer["handoff"]
        return {
            "state": reads.call(access, "canonicalState()"),
            "paused": reads.call(access, "paused()"),
            "phase": reads.call(handoff, "phase()"),
            "successor": [address(value) for value in reads.call(peer["nft"], "canonicalSuccessor()", count=2)],
        }

    def nft_rights(self, reads, peer):
        nft, vault = peer["nft"], peer["vault"]
        rewards, royalties = peer["rewards"], peer["royalties"]
        membership, mint = peer["membership"], peer["seadrop_mint"]
        entries = {}
        minted = reads.call(nft, "mintedCount()")
        require(minted == len(self.ids), "The recorded NFTs do not cover the mint population")
        for token_id in self.ids:
            row = {
                name: reads.call(nft, name + "(uint256)", token_id)
                for name in ("mintOrdinalOf", "mintStageOf", "traitsReady", "rarityOf", "colorOf",
                             "paletteOf", "patternOf", "requestOf", "requestEpochOf")
            }
            row["owner"] = address(reads.call(nft, "ownerOf(uint256)", token_id))
            row["originalRecipient"] = address(reads.call(nft, "originalMintRecipient(uint256)", token_id))
            row["randomness"] = reads.call(nft, "canonicalRandomness(uint256)", token_id, count=5)
            require(row["traitsReady"] == 1 and row["randomness"][0] == token_id and row["randomness"][-2:] == [1, 1],
                    "Fixture NFT has unresolved artwork")
            require(reads.call(nft, "tokenAtOrdinal(uint256)", row["mintOrdinalOf"]) == token_id,
                    "Mint ordinal does not resolve back to the NFT")
            row.update({
                name: reads.call(vault, name + "(uint256)", token_id)
                for name in ("nftBucket", "sharesOf", "contributionUSD")
            })
            row["collectiveEligible"] = reads.call(membership, "eligible(uint256)", token_id)
            row.update({
                name: reads.call(royalties, name + "(uint256)", token_id)
                for name in ("weightOf", "activationOrdinal", "ticketStart")
            })
            require(bool(row["sharesOf"]) == bool(row["nftBucket"]) == bool(row["collectiveEligible"]),
                    "Principal and collective membership disagree")
            require(row["weightOf"] == (row["rarityOf"] + 1 if row["collectiveEligible"] else 0),
                    "Rarity-weighted eligibility differs from activation")
            row["LP"] = {
                asset: reads.call(rewards, "claimableComponents(uint256,address)", token_id, asset, count=2)
                for asset in self.principal_assets
            }
            row["royalties"] = {
                asset: reads.call(royalties, "claimable(uint256,address)", token_id, asset)
                for asset in self.royalty_assets
            }
            if not row["collectiveEligible"]:
                require(not any(sum(value) for value in row["LP"].values()) and not any(row["royalties"].values()),
                        "A dormant NFT has received holder rewards")
            entries[token_id] = row
        return {
            "nfts": entries,
            "artwork": {
                "minted": minted,
                "nextToFinalize": reads.call(nft, "nextToFinalize()"),
                "remaining": reads.call(nft, "remainingToReveal()"),
                "rarityRemaining": [reads.call(nft, "rarityRemaining(uint256)", index) for index in range(3)],
            },
            "mint": {
                "total": reads.call(mint, "totalMinted()"),
                "phases": [reads.call(mint, "phaseMinted(uint8)", index) for index in (1, 2, 3)],
                "recipients": {
                    owner: reads.call(mint, "lifetimeMinted(address)", owner)
                    for owner in sorted({row[key] for row in entries.values() for key in ("owner", "originalRecipient")})
                },
            },
        }

    def financial(self, reads, peer):
        result = self.nft_rights(reads, peer)
        vault, rewards = peer["vault"], peer["rewards"]
        fees, royalties = peer["fees"], peer["royalties"]
        holders = list(result["nfts"].values())
        require(len({row["owner"] for row in holders}) >= 2, "Fixture requires multiple actual NFT owners")
        require(any(row["owner"] != row["originalRecipient"] for row in holders), "Fixture lacks a transferred NFT")
        require(any(not row["sharesOf"] for row in holders), "Fixture lacks a dormant NFT")
        count = reads.call(vault, "bucketCount()")
        require(0 < count <= 4, "Expected at least one parked custody bucket")
        bucket_ids = [reads.call(vault, "bucketAt(uint256)", index) for index in range(count)]
        groups = {}
        trees = {0: reads.call(rewards, "allocationTree(uint256)", 0, count=3)}
        for bucket in bucket_ids:
            group = reads.call(vault, "group(uint256)", bucket, count=8)
            pool = hex_word(group[0])
            shares = reads.call(vault, "bucketTotalShares(uint256)", bucket)
            require(shares == sum(row["sharesOf"] for row in holders if row["nftBucket"] == bucket),
                    "Parked principal share denominator does not match the NFTs")
            require(group[-1] == 4 and group[1] == 0, "Handoff would contain nonparked physical principal")
            require(reads.call(vault, "poolBucket(bytes32)", pool) == bucket, "Contribution pool alias differs")
            groups[bucket] = {
                "position": group,
                "homePool": reads.call(vault, "homePoolId(uint256)", bucket),
                "shares": shares,
            }
            trees[bucket] = reads.call(rewards, "allocationTree(uint256)", bucket, count=3)
            require(trees[bucket][0] == shares, "Individual whole-unit tree differs from principal denominator")
        members = reads.call(peer["membership"], "totalEligible()")
        require(members == sum(row["collectiveEligible"] for row in holders) == trees[0][0],
                "Collective tree weight differs from exact activated membership")
        result.update({
            "groups": groups,
            "trees": trees,
            "membership": members,
            "royaltyMembership": {
                name: reads.call(royalties, name + "()")
                for name in ("mintEnd", "royaltiesOpenAt", "royaltiesOpen", "activationCount", "totalWeight", "assetCapacity")
            },
            "principal": {},
            "LP": {},
            "royalties": {},
            "fees": {},
        })
        require(result["royaltyMembership"]["royaltiesOpen"] == 1, "Royalty cutoff must already have opened")
        require(result["royaltyMembership"]["activationCount"] == members, "Royalty activation count differs")
        require(result["royaltyMembership"]["totalWeight"] == sum(row["weightOf"] for row in holders),
                "Royalty weight sum differs")
        for index, asset in enumerate(self.principal_assets):
            idle = reads.call(vault, "totalIdle(address)", asset)
            raw = reads.balance(vault, asset)
            require(idle == sum(group["position"][2 + index] for group in groups.values()) <= raw,
                    "Physically held principal is below or inconsistent with attributed idle")
            result["principal"][asset] = {"idle": idle, "raw": raw, "surplus": raw - idle}
            lp = {name: reads.call(rewards, name + "(address)", asset)
                  for name in ("liabilities", "orphaned", "directLiabilities")}
            lp["raw"] = reads.balance(rewards, asset)
            lp["treeOutstanding"] = sum(tree[index + 1] for tree in trees.values())
            require(lp["treeOutstanding"] + lp["directLiabilities"] == lp["liabilities"]
                    == sum(sum(row["LP"][asset]) for row in holders), "Exact LP liabilities do not conserve")
            lp["surplus"] = lp["raw"] - lp["liabilities"] - lp["orphaned"]
            require(lp["surplus"] >= 0, "LP liabilities or orphaned reserves are not backed")
            result["LP"][asset] = lp
            fee = {name: reads.call(fees, name + "(address)", asset) for name in ("accounted", "buybackBalance")}
            fee["dust"] = {bucket: reads.call(fees, "dust(uint256,address)", bucket, asset) for bucket in bucket_ids}
            fee["compound"] = {
                bucket: reads.call(fees, "compoundBalance(uint256,address)", bucket, asset) for bucket in bucket_ids
            }
            require(fee["accounted"] == fee["buybackBalance"] + sum(fee["dust"].values()) + sum(fee["compound"].values()),
                    "Fee reserve classifications do not conserve")
            fee["raw"] = reads.balance(fees, asset)
            fee["surplus"] = fee["raw"] - fee["accounted"]
            require(fee["surplus"] >= 0, "Fee reserve is not backed")
            result["fees"][asset] = fee
        royalty_count = reads.call(royalties, "assetCount()")
        require(tuple(address(reads.call(royalties, "assets(uint256)", index)) for index in range(royalty_count))
                == self.royalty_assets, "Royalty asset identity or order changed")
        for asset in self.royalty_assets:
            royalty = {name: reads.call(royalties, name + "(address)", asset)
                       for name in ("accounted", "liabilities", "orphaned", "openingPool", "allocationCursor")}
            royalty["raw"] = reads.balance(royalties, asset)
            require(royalty["accounted"] == royalty["liabilities"] + royalty["orphaned"] + royalty["openingPool"],
                    "Royalty funds are misclassified")
            require(royalty["liabilities"] == sum(row["royalties"][asset] for row in holders)
                    and royalty["raw"] == royalty["accounted"] and royalty["openingPool"] == 0,
                    "Settled original-currency royalties do not conserve")
            result["royalties"][asset] = royalty
        return result

    def funding_ledger(self, reads):
        source_handoff, target_handoff = self.source["handoff"], self.destination["handoff"]
        ledger = {}
        for slot, domain in DOMAINS.items():
            source_companion = address(reads.call(source_handoff, "moduleAt(uint8)", slot))
            target_companion = address(reads.call(target_handoff, "moduleAt(uint8)", slot))
            count = reads.call(source_handoff, "assetCount(uint256)", slot)
            assets = self.royalty_assets if domain == "royalties" else self.principal_assets
            require(count == len(assets), f"Unexpected backing domain width for {domain}")
            ledger[domain] = {}
            for index in range(count):
                asset_word, amount = reads.call(source_companion, "canonicalBacking(uint256)", index, count=2)
                asset = address(asset_word)
                require(asset in assets and asset not in ledger[domain], f"Unexpected duplicate {domain} asset")
                ledger[domain][asset] = {
                    "index": index,
                    "required": amount,
                    "funded": reads.call(source_handoff, "funded(uint8,uint256)", slot, index),
                    "incoming": reads.call(target_handoff, "incomingFunded(uint8,uint256)", slot, index),
                    "returned": reads.call(source_handoff, "returned(uint8,uint256)", slot, index),
                    "source": reads.balance(self.source[domain], asset),
                    "destination": reads.balance(self.destination[domain], asset),
                    "sourceCompanion": reads.balance(source_companion, asset),
                    "destinationCompanion": reads.balance(target_companion, asset),
                }
        return ledger

    def check_funding(self, ledger, stage, mode):
        funded = returned = nonzero = 0
        before = self.records["after_settle"]["funding"]
        for domain, assets in ledger.items():
            for asset, current in assets.items():
                initial = before[domain][asset]
                amount = current["required"]
                require(amount == initial["required"], f"Captured {domain} backing changed")
                moved = current["funded"] and not current["returned"]
                require(current["incoming"] == int(moved), f"Peer funding receipts disagree for {domain}")
                if amount:
                    nonzero += 1
                    funded += current["funded"]
                    returned += current["returned"]
                if stage != "after_finish_abort":
                    require(current["source"] == initial["source"] - (amount if moved else 0)
                            and current["destination"] == initial["destination"] + (amount if moved else 0),
                            f"Actual balances differ from {domain} funding movement")
                else:
                    require(current["source"] == initial["source"]
                            and current["destination"] == initial["destination"],
                            f"Funded abort did not restore exact {domain} backing")
                if domain != "royalties":
                    require(current["sourceCompanion"] == initial["sourceCompanion"]
                            and current["destinationCompanion"] == initial["destinationCompanion"],
                            f"Funds remained in the {domain} transit companion")
        if stage == "after_funding":
            require((funded == nonzero > 0) if mode == "commit" else (0 < funded < nonzero),
                    "Fixture did not exercise the requested funding scope")
        if stage == "after_returns":
            require(funded == returned > 0, "At least one actual moved asset was not returned")

    def logical_records(self, reads, exported):
        require(len(exported) == 6, "All six authenticated record domains are required")
        source = self.source
        settled = self.records["after_settle"]["financial"]
        ids = sorted(settled["nfts"], key=lambda token_id: settled["nfts"][token_id]["mintOrdinalOf"])
        header = record_words(exported[3][0], 8)
        require(header[:4] == [1, len(self.principal_assets), len(settled["groups"]), len(ids)],
                "LP accounting stream shape does not match the live rights")
        require(header[4:4 + len(settled["groups"])] == list(settled["groups"]),
                "LP stream bucket IDs differ from parked principal")
        offset = 1 + len(self.principal_assets)
        require(len(exported[3]) == offset + len(ids) + 2023, "Missing full-width logical LP node stream")
        seeds = []
        lp_companion = address(reads.call(source["handoff"], "moduleAt(uint8)", 3))
        for index, token_id in enumerate(ids, offset):
            words = record_words(exported[3][index], 8)
            row = settled["nfts"][token_id]
            require(words[:4] == [token_id, row["nftBucket"], row["sharesOf"], row["collectiveEligible"]],
                    "LP seed differs from the original principal or membership")
            require(reads.call(source["rewards"], "canonicalSeed(uint256)", token_id, count=8, sender=lp_companion) == words,
                    "Authenticated record does not equal the original direct reward words")
            seeds.append(words)
        for index, asset in enumerate(self.principal_assets):
            asset_row = record_words(exported[3][index + 1], 10)
            lp = settled["LP"][asset]
            require(asset_row[:5] == [int(asset, 16), lp["liabilities"], lp["orphaned"], lp["raw"], lp["directLiabilities"]],
                    "Exact LP backing row differs from the independently read ledgers")
            require(sum(seed[4 + index] + seed[6 + index] for seed in seeds) == lp["directLiabilities"],
                    "Direct and tree-funded liabilities were conflated")
        pending = high = low = maximum_low_width = 0
        digest = hashlib.sha256()
        for node, raw in enumerate(exported[3][offset + len(ids):], 1):
            words = record_words(raw, 31)
            require(words[0] == node and all(value < 2**128 for value in words[11:21]),
                    "Missing logical LP node or carry limb outside its stored width")
            digest.update(raw)
            pending += sum(bool(value) for value in words[1:11])
            high += sum(bool(value) for value in words[11:21])
            low += sum(bool(value) for value in words[21:])
            maximum_low_width = max(maximum_low_width, *(value.bit_length() for value in words[21:]))
            if node == 1 or any(words[1:]):
                require(reads.call(source["rewards"], "canonicalNode(uint256)", node, count=31, sender=lp_companion) == words,
                        "A nonempty LP accounting node differs from its authenticated full-width row")
        for offset, token_id in enumerate(ids):
            start = 1 + len(self.royalty_assets) + offset * (1 + len(self.royalty_assets))
            row = settled["nfts"][token_id]
            require(record_words(exported[4][start], 4) == [token_id, row["weightOf"], row["activationOrdinal"], row["ticketStart"]],
                    "Stamped royalty enrollment differs from actual rights")
            for index, asset in enumerate(self.royalty_assets, 1):
                require(record_words(exported[4][start + index], 3) == [token_id, int(asset, 16), row["royalties"][asset]],
                        "Original royalty currency or exact claimable units changed in its exported row")
        return {
            "sourceDomainDigests": [hashlib.sha256(b"".join(records)).hexdigest() for records in exported],
            "lpNodeDigest": digest.hexdigest(),
            "lpNodes": 2023,
            "lpDirectSeeds": seeds,
            "lpNonzeroPendingWords": pending,
            "lpNonzeroHighLimbs": high,
            "lpNonzeroLowLimbs": low,
            "lpLargestLowLimbBits": maximum_low_width,
            "nftRightsRows": len(ids),
        }

    def verify_materialized_domains(self, reads, peer):
        for slot in range(6):
            module = address(reads.call(peer["handoff"], "moduleAt(uint8)", slot))
            reads.call(module, "canonicalValidate()", count=0)

    def verify_claim_authority(self, reads, active, inactive, financial):
        probes = []
        for token_id, row in financial["nfts"].items():
            for role, amounts in (("rewards", row["LP"]), ("royalties", row["royalties"])):
                for asset, values in amounts.items():
                    amount = sum(values) if role == "rewards" else values
                    if not amount:
                        continue
                    owner = row["owner"]
                    payout = reads.call(active[role], "claim(uint256,address)", token_id, asset, sender=owner)
                    require(payout == amount, f"Owner cannot claim exact {role} units")
                    probes.append({"role": role, "asset": asset, "nft": token_id, "owner": owner, "amount": amount})
                    denied = [(inactive[role], owner, "CanonicalState()")]
                    if owner != row["originalRecipient"]:
                        denied.append((active[role], row["originalRecipient"], "Unauthorized()"))
                    for endpoint, caller, expected in denied:
                        try:
                            reads.call(endpoint, "claim(uint256,address)", token_id, asset, sender=caller)
                        except RuntimeError as error:
                            require(getattr(error, "method", None) == "eth_call"
                                    and getattr(error, "error", {}).get("data") == calldata(expected),
                                    f"Claim denial differs from the expected {expected}")
                        else:
                            raise AssertionError(f"Inactive peer or original owner could claim {role}")
        require({(row["role"], row["asset"]) for row in probes} ==
                ({("rewards", asset) for asset in self.principal_assets} |
                 {("royalties", asset) for asset in self.royalty_assets}),
                "Fixture lacks claimable units in at least one actual payout currency")
        return probes

    def pay_current_holder(self, active, record, mode):
        payouts = []
        chosen = []
        for role, currency in (("rewards", self.principal_assets[1]), ("royalties", ETH)):
            eligible = [
                probe for probe in record["claimSimulations"]
                if probe["role"] == role and probe["asset"] == currency
                and probe["owner"] != record["financial"]["nfts"][probe["nft"]]["originalRecipient"]
            ]
            require(len(eligible) == 1, f"Need one transferred NFT with {role} funds")
            chosen.append(eligible[0])
        claim_event = "0x" + keccak256(b"Claimed(uint256,address,address,uint256)").hex()
        for probe in chosen:
            owner, nft, asset, amount = (probe[name] for name in ("owner", "nft", "asset", "amount"))
            ledger = active[probe["role"]]
            old = Reads(self.f)
            before_holder = old.balance(owner, asset)
            before_ledger = old.balance(ledger, asset)
            before_liabilities = old.call(ledger, "liabilities(address)", asset)
            evidence = self.f.send_as(
                owner, f"E18:{mode}:verified-holder-claim:{probe['role']}", ledger,
                fixture_calldata("claim(uint256,address)", nft, asset), cap=12_000_000, padding=2000,
            )
            after = Reads(self.f)
            receipt = evidence["receipt"]
            gas_used = int(receipt["gasUsed"], 16)
            fee = gas_used * int(receipt["effectiveGasPrice"], 16)
            require(evidence["padded_gas"] == (evidence["estimate"] * 12 + 9) // 10
                    and 0 < gas_used <= evidence["padded_gas"] <= 12_000_000,
                    "Holder claim exceeded unchanged gas policy or lost 20% padding")
            logs = [log for log in receipt["logs"] if log["address"].lower() == ledger.lower()
                    and log["topics"] == [claim_event, hex_word(nft), hex_word(int(asset, 16)), hex_word(int(owner, 16))]]
            require(len(logs) == 1 and logs[0]["data"] == hex_word(amount), "Wrong holder, currency or amount in claim event")
            require(after.balance(owner, asset) == before_holder + amount - (fee if asset == ETH else 0)
                    and after.balance(ledger, asset) == before_ledger - amount
                    and after.call(ledger, "liabilities(address)", asset) == before_liabilities - amount,
                    "Transfer and ledger debit do not match exact holder claim, including separate native gas")
            require(after.call(ledger, "claimable(uint256,address)", nft, asset) == 0,
                    "Paid NFT can still claim the same original units")
            payouts.append({**probe, "estimatedGas": evidence["estimate"], "paddedGas": evidence["padded_gas"],
                            "actualGas": gas_used, "gasFeeWei": fee, "transactionHash": receipt["transactionHash"],
                            "before": old.header["hash"], "after": after.final_header()})
        return payouts

    def checkpoint(self, stage, context):
        reads = Reads(self.f)
        mode = context["mode"]
        if stage == "after_funding":
            # The harness branches from one authenticated local snapshot. Keep
            # archived commit observations out of the subsequently tested abort.
            self.records = {key: self.records[key] for key in ("before_freeze", "after_settle", "after_import")}
        record = {"source": self.lifecycle(reads, self.source), "destination": self.lifecycle(reads, self.destination)}
        self.records[stage] = record
        if stage == "before_freeze":
            record["nftRights"] = self.nft_rights(reads, self.source)
        if stage == "after_settle":
            record["financial"] = self.financial(reads, self.source)
            require(record["source"]["state"] == 1 and record["source"]["paused"] == 1,
                    "Settled source is not paused and frozen")
            for token_id, old in self.records["before_freeze"]["nftRights"]["nfts"].items():
                new = record["financial"]["nfts"][token_id]
                preserve = set(old) - {"LP", "royalties"}
                require(all(old[name] == new[name] for name in preserve),
                        "Cutoff settlement changed an owner's NFT or principal rights")
        if stage in ("after_settle", "after_import", "after_funding", "after_abort", "after_returns",
                     "after_commit", "after_finish_abort"):
            record["funding"] = self.funding_ledger(reads)
            if stage != "after_settle":
                self.check_funding(record["funding"], stage, mode)
        if stage == "after_import":
            record["logicalRecords"] = self.logical_records(reads, context["records"])
        if stage == "after_funding" and mode == "commit":
            self.verify_materialized_domains(reads, self.destination)
            record["validatedFundedDestinationDomains"] = 6
        if stage == "after_returns":
            self.verify_materialized_domains(reads, self.source)
            record["validatedRestoredSourceDomains"] = 6
        if stage in ("after_commit", "after_finish_abort"):
            committed = stage == "after_commit"
            active = self.destination if committed else self.source
            inactive = self.source if committed else self.destination
            expected_states = (3, 0) if committed else (0, 4)
            expected_phases = (3, 5) if committed else (0, 7)
            require((record["source"]["state"], record["destination"]["state"]) == expected_states
                    and (record["source"]["phase"], record["destination"]["phase"]) == expected_phases,
                    "Expected exactly one operating peer")
            expected_successor = [self.destination["access"].lower(), self.destination["nft"].lower()] if committed else [ETH, ETH]
            require(record["source"]["successor"] == expected_successor and record["destination"]["successor"] == [ETH, ETH],
                    "Canonical successor pointer does not match the final state")
            if not committed:
                require(record["source"]["paused"] == 1, "Abort should restore the parked source without silently unpausing")
            record["financial"] = self.financial(reads, active)
            expected = self.records["after_settle"]["financial"]
            for key, value in expected.items():
                require(record["financial"][key] == value, f"Final exact {key} rights/backing changed after settlement")
            record["claimSimulations"] = self.verify_claim_authority(reads, active, inactive, record["financial"])
        record["block"] = reads.final_header()
        if stage in ("after_commit", "after_finish_abort"):
            path = Path(self.f.output) / f"RIGHTS_{mode}.json"
            data = json.dumps(self.records, indent=2, sort_keys=True) + "\n"
            path.write_text(data, encoding="utf-8")
            payouts = self.pay_current_holder(active, record, mode)
            data = json.dumps(payouts, indent=2, sort_keys=True) + "\n"
            (Path(self.f.output) / f"HOLDER_PAYOUTS_{mode}.json").write_text(data, encoding="utf-8")
