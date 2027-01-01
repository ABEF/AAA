"""Compare a direct governance wallet's unsigned payout draft to an independently pinned RC1 plan.

The file digest, reviewed nonce and local clock are trust inputs. No RPC, signature,
receipt, nonce reservation, delegated account support or authority to submit.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import time

from zzz_ops import operator_review as offline
from zzz_ops.abi import address, keccak256

ROOT = Path(__file__).resolve().parents[1]
RC_MANIFEST = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
CATALOG = '15aed7cf2e988f176b247176bcbb1f50956c12c35ee7f3d4662ef4c2ff676d62'
PROFILE = 'guarded-fixed-artwork-vault-rc1/mint3/Policy2/canonicalV12/management1'
SIGNATURE = 'distributePrincipal(uint256[])'
DIRECT = 'direct_empty_code_governance_eoa_only'
MAX_DRAFT = 16 * 1024
GAS_KEYS = ('transaction_gas', 'gas_limit_cap', 'gas_price_wei', 'maximum_network_fee_wei', 'gas_strategy')


class Refused(ValueError):
    """Fixed public diagnostic without private file content."""


def need(ok, reason):
    if not ok:
        raise Refused(reason)


def number(value):
    offline._integer(value)
    return int(value)


def quantity(value):
    need(isinstance(value, str) and re.fullmatch(r'0x(?:0|[1-9a-fA-F][0-9a-fA-F]{0,63})', value),
         'invalid_wallet_quantity')
    return int(value, 16)


def digest(value):
    return hashlib.sha256(offline.canonical(value)).hexdigest()


def read_bounded(path, limit):
    if not path.is_file() or path.is_symlink():
        raise Refused('expected_regular_file')
    with path.open('rb') as f:
        data = f.read(limit + 1)
    need(0 < len(data) <= limit, 'invalid_file_size')
    return data


def source_check(review, manifest):
    raw = read_bounded(ROOT/'release/vault-rc1/popl.json', offline.MAX_DOCUMENT)
    need(hashlib.sha256(raw).hexdigest() == RC_MANIFEST, 'wrong_release')
    rc = offline.decode(raw)
    names = ('management_review', 'management_base', 'management_custody', 'management_exit', 'manual_lp_review')
    pins = {'zzz_ops/'+name+'.py': rc['service_sha256']['zzz_ops/'+name+'.py'] for name in names}
    need(review['preparer_source_sha256'] == pins and manifest['profile'] == PROFILE
         and manifest['reference_sha256'] == CATALOG
         and manifest['source_snapshot_sha256'] == 'fa186738369c55696ca2e16d9354090d8b2f72385caa216d9a075c9a9d01fbe5',
         'wrong_rc1_source')


def simulations(review, gas, count):
    fee = review['original_fee_policy']
    limit = number(fee['max_gas_limit'])
    need(fee['estimate_includes_all_fees'] is True and 21000 <= gas <= limit <= 64_000_000, 'gas_policy')
    initial = review['simulation']['initial']
    final = review['simulation']['final']
    need(review['network_gas'] == {key: final[key] for key in GAS_KEYS}, 'changed_gas_summary')
    for sim, anchor, state in ((initial, 'provenance', 'complete_at_confirmed_snapshot'),
                               (final, 'final_control_head', 'complete_at_canonical_tip')):
        ref = review[anchor]
        need(sim['state'] == state and ref['eip1898_require_canonical'] is True
             and sim['header'] == {key: ref[key] for key in ('number', 'hash', 'timestamp')}, 'wrong_anchor')
        result = sim['result']
        need(result['kind'] == 'distribution_count' and result['partial'] is False
             and type(result['paid_count']) is int and type(result['eligible_count']) is int
             and result['paid_count'] == result['eligible_count'] == count, 'incomplete_distribution')
        # A gasleft() break can succeed with zero payments. The approved budget
        # is set at the confirmed block, even if the latest block has more room.
        cap = min(limit, number(sim['block_gas_limit']))
        estimate = number(sim['estimated_gas'])
        padded = (estimate * 125 + 99) // 100
        need(sim['gas_strategy'] == 'explicit_batch_budget' and number(sim['gas_limit_cap']) == cap
             and (gas == cap if sim is initial else gas <= cap) and number(sim['transaction_gas']) == gas
             and 21000 <= estimate and padded == number(sim['minimum_25_percent_padded_gas']) <= gas,
             'reviewed_budget_changed')
        price = number(sim['gas_price_wei'])
        cost = price * gas
        need(0 < price <= number(fee['max_gas_price_wei'])
             and cost == number(sim['maximum_network_fee_wei']) <= number(fee['max_network_fee_wei'])
             and cost <= number(sim['governance_balance_wei']), 'reviewed_fee_invalid')
    return number(final['gas_price_wei'])


def wallet_terms(wallet, tx, nonce, gas, ceiling):
    fixed = {'chainId', 'from', 'to', 'value', 'data', 'nonce'}
    gas_key = 'gas' if 'gas' in wallet else 'gasLimit'
    dynamic = 'maxFeePerGas' in wallet
    fees = {'maxFeePerGas', 'maxPriorityFeePerGas', 'type'} if dynamic else {'gasPrice'}
    if dynamic and 'accessList' in wallet:
        need(wallet['accessList'] == [], 'unexpected_access_list')
        fees.add('accessList')
    if not dynamic and 'type' in wallet:
        fees.add('type')
    need(set(wallet) == fixed | {gas_key} | fees, 'unexpected_wallet_fields')
    need(quantity(wallet.get('type', '0x0')) == (2 if dynamic else 0), 'wrong_fee_type')
    need(quantity(wallet['chainId']) == quantity(tx['chainId']) == 4663, 'wrong_chain')
    need(address(wallet['from']) == tx['from'] and address(wallet['to']) == tx['to'], 'wrong_wallet_or_target')
    need(quantity(wallet['value']) == 0 and wallet['data'] == tx['data'], 'changed_call')
    need(0 <= nonce < (1 << 64) - 1 and quantity(wallet['nonce']) == nonce, 'nonce_changed')
    need(quantity(wallet[gas_key]) == gas, 'wallet_gas_changed')
    price = quantity(wallet['maxFeePerGas'] if dynamic else wallet['gasPrice'])
    need(0 < price <= ceiling, 'wallet_fee_exceeded')
    if dynamic:
        need(quantity(wallet['maxPriorityFeePerGas']) <= price, 'priority_fee_exceeded')
    return price * gas


def check_batch(plan, review):
    """Match the selected group, including order. Never infer recipients from a count."""
    request = review['original_selection']
    original = plan['original_selection']
    ids = request['parameters']['nft_ids']
    all_ids = original['parameters']['nft_ids']
    need(type(ids) is list and type(all_ids) is list and 1 <= len(ids) <= len(all_ids) <= 32
         and len(set(all_ids)) == len(all_ids) and all(number(i) > 0 for i in all_ids)
         and ids == [i for i in all_ids if i in ids]
         and request == dict(original, parameters={'nft_ids': ids})
         and request['action'] == 'distribute_principal', 'wrong_selection')
    controls = review['snapshot']['controls']
    base, payout = controls['base'], controls['payout']
    need(base['exit_phase'] == 3 and base['governance_code'] == '0x'
         and base['governance_wallet_scope'] == DIRECT and review['governance_wallet_scope'] == DIRECT
         and payout['beneficiary_rule'] == 'current_owner_at_inclusion'
         and payout['all_selected_paid_guaranteed'] is False
         and payout['rewards_and_royalties_not_included'] is True
         and digest(controls) == digest(review['final_snapshot']['controls']), 'changed_controls')
    rows = payout['selected_entries']
    need([r['token_id'] for r in rows] == ids and type(payout['eligible_count']) is int
         and payout['eligible_count'] == len(ids), 'wrong_batch')
    for row in rows:
        principal = row['principal']
        need(address(row['owner']) == row['owner'] and row['status'] == 'eligible'
             and principal['allocated'] is True and principal['paid'] is False
             and number(principal['eth_amount']) + number(principal['zzz_amount']) > 0, 'not_payable')
    artifact = review['review']
    manifest = artifact['manifest']
    source_check(review, manifest)
    chain = manifest['chain']
    pins = review['runtime_pins']
    need(chain['id'] == '4663' and chain['governance'] == base['governance']
         and chain['controller'] == pins['access']['address']
         and chain['target'] == pins['principal_exit']['address']
         and chain['target_runtime_keccak256'] == pins['principal_exit']['code_hash']
         and manifest['contract'] == 'ZZZMigration'
         and manifest['signature'] == review['signature'] == SIGNATURE
         and manifest['arguments'] == review['arguments'] == {'ids': ids}, 'wrong_migration_call')
    header = review['simulation']['initial']['header']
    commitment = digest(dict(snapshot=review['snapshot'], policy_sha256=plan['policy_sha256'],
                             configuration_sha256=plan['configuration_sha256'], selection_sha256=digest(request),
                             preparer_source_sha256=review['preparer_source_sha256'], header=header))
    domain = b'ZZZ_POPL_OPERATOR_FIXED_ARTWORK_V12_REVIEW_V1\n'
    need(manifest['snapshot'] == dict(block_number=str(header['number']), block_hash=header['hash'],
                                      timestamp=str(header['timestamp']))
         and manifest['review_notes_sha256'] == request['review_notes_sha256']
         and manifest['evidence_sha256'] == request['evidence_sha256'] + [commitment]
         and commitment == review['snapshot_commitment_sha256']
         and artifact['review_hash'] == '0x' + hashlib.sha256(domain + offline.canonical(manifest)).hexdigest(),
         'review_binding')
    gas = number(plan['probe_gas'])
    selector = '0x' + keccak256(SIGNATURE.encode()).hex()[:8]
    data = selector + f'{32:064x}{len(ids):064x}' + ''.join(f'{int(i):064x}' for i in ids)
    tx = {'chainId': hex(4663), 'from': chain['governance'], 'to': chain['target'],
          'data': data, 'gas': hex(gas), 'value': '0x0'}
    need(tx == review['transaction'], 'wrong_reviewed_transaction')
    return tx, gas, len(ids)


def compare(plan, wallet, expected_nonce, *, clock=time.time):
    review = plan['next_unsigned_review']
    need(type(plan['schema']) is int and plan['schema'] == 1 and plan['kind'] == 'unsigned_principal_plan'
         and plan['ready_for_submission'] is False and isinstance(review, dict), 'no_reviewed_batch')
    need(type(review['schema']) is int and review['schema'] == 1
         and review['kind'] == 'unsigned_operator_management_preparation'
         and review['action'] == 'distribute_principal' and review['read_only'] is True
         and review['ready_for_submission'] is False and review['production_approved'] is False
         and review['operator_revalidation_required'] is True and review['contract_deadline_enforced'] is False
         and review['policy_sha256'] == plan['policy_sha256']
         and review['configuration_sha256'] == plan['configuration_sha256'], 'wrong_review')
    tx, gas, count = check_batch(plan, review)
    price = simulations(review, gas, count)
    cost = wallet_terms(wallet, tx, number(expected_nonce), gas, price)
    # The probe can precede the inner review. Preserve the earlier expiry.
    anchors = [plan['anchor'], review['provenance'], review['final_control_head'], review['last_head']]
    for tip in anchors:
        offline._hex(tip['hash'], 32, nonzero=True)
        need(type(tip['timestamp']) is int and type(tip['number']) is int and tip['number'] >= 0,
             'invalid_head')
    for a, b in zip(anchors, anchors[1:]):
        need(a['timestamp'] <= b['timestamp'] and a['number'] <= b['number']
             and (a['number'] != b['number'] or (a['hash'], a['timestamp']) == (b['hash'], b['timestamp'])),
             'head_changed')
    deadline = plan['valid_until']
    original = number(review['original_selection']['expires_at'])
    need(type(deadline) is int and type(review['expires_at']) is int
         and original == review['operator_original_expiry'] <= plan['anchor']['timestamp'] + 600
         and review['expires_at'] <= min(original, review['provenance']['timestamp'] + 120)
         and review['last_head']['timestamp'] <= clock() < deadline
         and deadline <= min(review['expires_at'], plan['anchor']['timestamp'] + 120), 'stale_plan')
    return dict(schema=1, kind='unsigned_principal_draft_comparison', wallet_fields_match=True,
                selected_ids=count, transaction_gas=str(gas), maximum_execution_fee_wei=str(cost),
                valid_until=deadline, contract_deadline_enforced=False, ready_for_submission=False,
                production_approved=False, recheck_chain_and_nonce=True, reconcile_each_payment=True)


def inspect(plan_path, plan_sha256, draft_path, expected_nonce, *, clock=time.time):
    # The independent pin is for the original file bytes, not a digest supplied
    # inside a wallet export. Never rewrite, normalize or renew an old plan.
    raw = read_bounded(plan_path, offline.MAX_ARTIFACT)
    need(hashlib.sha256(raw).hexdigest() == plan_sha256, 'plan_digest_mismatch')
    plan = offline.decode(raw, offline.MAX_ARTIFACT)
    draft = read_bounded(draft_path, MAX_DRAFT)
    result = compare(plan, offline.decode(draft, MAX_DRAFT), expected_nonce, clock=clock)
    result.update(plan_sha256=plan_sha256, draft_sha256=hashlib.sha256(draft).hexdigest())
    return result
