"""Curate completed, bounded Q03 evidence offline; never run EVM/RPC."""
import ast
import hashlib
import json
from pathlib import Path

R = Path(__file__).resolve().parents[2]
B = R / 'cache-q03-faults-20261211'
E = R / 'evidence/q03-faults-20261211'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def main():
    final = load(B / 'RESULT.json')
    assert final['pass'] and len(final['cases']) == 5
    stop = load(B / 'reconstruction-001/STOP.json')
    assert stop['owned_node_stopped'] and stop['pending'] is None
    ready = load(B / 'READY.json')
    for name, pin in ready['sources'].items():
        assert sha((B / name).read_bytes()) == pin, name
    assert sha((B / 'run_fault_reconstruction.py').read_bytes()) == ready['adapter_sha256']
    copies = []

    def copy(source, relative):
        raw = source.read_bytes()
        assert len(raw) <= 1048576, (source.name, len(raw))
        target = E / relative
        assert not target.exists(), relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix == '.py':
            ast.parse(raw, filename=str(source))
        elif source.suffix == '.json':
            json.loads(raw)
        with target.open('xb') as handle:
            handle.write(raw)
        assert target.read_bytes() == raw
        copies.append({'original_private_path':source.relative_to(R).as_posix(),
                       'path':relative, 'bytes':len(raw), 'sha256':sha(raw)})

    for name in ('ticket_model.py', 'fault_checks.py', 'fault_cases.py',
                 'run_fault_reconstruction.py'):
        copy(B / name, 'verification/' + name)
    for name in ('READY.json', 'ADAPTER_PLAN.json', 'RESULT.json',
                 'SCENARIO_SUMMARY.json', 'A_MODEL_EVENTS.json',
                 'B_MODEL_EVENTS.json', 'C_MODEL_EVENTS.json'):
        copy(B / name, name)
    for name in ('STATE_EQUIVALENCE.json', 'STOP.json'):
        copy(B / 'reconstruction-001' / name, name)
    copy(B / 'reconstruction-001/node/cleanup.json', 'NODE_CLEANUP.json')
    cases = []
    for name in final['cases']:
        source = B / 'cases' / name
        row = load(source / 'RESULT.json')
        assert row['cap'] == 32000000 and row['padding_bps'] == 2000
        assert row['padded_gas'] == (row['estimated_gas'] * 120 + 99) // 100 <= 32000000
        assert row['admitted']
        assert sha((source / 'FINANCIAL_VERIFICATION.json').read_bytes()) == row['financial_sha256']
        for filename in ('RESULT.json', 'FINANCIAL_VERIFICATION.json'):
            copy(source / filename, 'cases/' + name + '/' + filename)
        cases.append({'case':name, 'estimate':row['estimated_gas'],
                      'full20_percent_padded':row['padded_gas'],
                      'actual_receipt_gas':row['actual_receipt_gas'],
                      'margin_to32M':32000000-row['padded_gas'],
                      'actual_transaction_hash_local_only':row['actual_transaction_hash_local_only']})
    proof_names = ('A-while-faulted','A-final','B-while-faulted','B-final',
                   'C-all64-unavailable','C-partial-recovery','C-final')
    for name in proof_names:
        source = B / name
        summary = load(source / 'SUMMARY.json')
        assert summary['pass']
        for row in summary['royalty_rows']:
            assert sha((source / row['path']).read_bytes()) == row['sha256']
            copy(source / row['path'], 'rights/' + name + '/' + row['path'])
        assert sha((source / 'LP_ROWS.json').read_bytes()) == summary['LP_rows_sha256']
        copy(source / 'LP_ROWS.json', 'rights/' + name + '/LP_ROWS.json')
        copy(source / 'SUMMARY.json', 'rights/' + name + '/SUMMARY.json')
        if name.endswith('-final'):
            assert summary['NFTs'] == 1000 and summary['all_NFTs']
            assert summary['actual_royalty_views'] == 65000 and summary['actual_LP_views'] == 2000
            assert not summary['unavailable_assets']
    worst = max(cases, key=lambda row:row['full20_percent_padded'])
    scope = {'schema':1, 'pass':True, 'cases':cases,
             'baseline':'a61ee707b0fdf8e53169031b1f7db82c94c8f830',
             'normal_build':'activation-bitmap-20261202',
             'new_Entry_profiles':5, 'new_subset_worst_padded':worst['full20_percent_padded'],
             'new_subset_minimum_margin_to32M':worst['margin_to32M'],
             'unchanged_cap':32000000, 'unchanged_padding_bps':2000,
             'prior_healthy_worst_padded_still_retained':27622400,
             'prior_scope':'../q03-fullgraph-20261203/INDEX.json',
             'comparative_optimization_gain_claimed':False,
             'final_recovered_branches':3, 'NFTs_per_branch':1000,
             'royalty_claimable_views_per_final_branch':65000,
             'LP_claimable_views_per_final_branch':2000,
             'same1000_NFTs_repeated_not3000_distinct_NFTs':True,
             'independent_individual_royalty_model':True,
             'LP_individual_entitlement_formula_independently_recomputed':False,
             'actual_royalty_claim_transactions':final['actual_claim_transactions'],
             'actual_NFT_transfers':final['actual_NFT_transfers'],
             'all64_ERC20_books_cross223bit_spill_via_actual_funding':True,
             'simulated_forward_days':final['organic_days'],
             'real_sustained_operation_days_claimed':0,
             'fullgraph_modulo256_wrap_claimed':False,
             'unchanged_suites_or_production_compiler_rerun':False,
             'new_helper_compiles':0,
             'faulted_principal_token_qualified':False,
             'production_contract_or_economic_changes':False,
             'public_transactions':0, 'production_approved':False,
             'raw_states_RPC_traces_runtime_operational_configuration_or_signer_secrets_published':False}
    for name, value in (('GAS_AND_SCOPE.json',scope), ('COPY_PROVENANCE.json',{'schema':1,'copies':copies,'all_byte_exact':True})):
        raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
        assert len(raw) <= 1048576
        with (E / name).open('xb') as handle:
            handle.write(raw)
    print(json.dumps({'new_profiles':5, 'byte_exact_bounded_copies':len(copies),
                      'new_worst_padded':worst['full20_percent_padded'],
                      'original_healthy_worst_retained':27622400}))


if __name__ == '__main__':
    main()
