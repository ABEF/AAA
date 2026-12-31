"""Split one explicit governance payout selection. Prepare at most one unsigned operation."""
from __future__ import annotations

import argparse
import copy
import json
import os
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from frontend_api.service import Projection
from keeper.monitor import rpc_quantity
from zzz_ops import management_exit as ex, management_review as management, operator_review as offline
from zzz_ops.manual_lp_review import digest, validate_catalog_projection, validate_policy, write_exclusive
from zzz_ops.management_base import ManagementBlocked, ManagementReader
from zzz_ops.work_budget import Budget, expire_at, request_scope


def check(ok, code):
    if not ok:
        raise ManagementBlocked(code, 'No unsigned payout plan produced')


def partition(ids, probe):
    """Preserve order. An aggregate success count never identifies individual payees."""
    check(1 <= len(ids) <= ex.MAX_BATCH and len(set(ids)) == len(ids), 'invalid_selection')
    groups, unresolved, trials = [], [], []

    def visit(group):
        raw = probe(group)
        check(isinstance(raw, str) and re.fullmatch('0x[0-9a-fA-F]{64}', raw)
              and int(raw, 16) <= len(group), 'invalid_paid_count')
        count = int(raw, 16)
        trials.append(dict(size=len(group), paid=count))
        if count == len(group):
            groups.append(group)
        elif len(group) == 1:
            unresolved.append(group[0])
        else:
            mid = len(group)//2
            visit(group[:mid])
            visit(group[mid:])

    visit(ids)
    return groups, unresolved, trials


def plan(config, policy, request, catalog, *, rpc=None, clock=time.time):
    original = digest([config,policy,request])
    check(isinstance(catalog, offline.FixedArtworkCatalog), 'expected_fixed_catalogue')
    selection, adapter = management.selection(request)
    check(adapter is ex and selection['action']=='distribute_principal', 'expected_distribution')
    governance, fee = validate_policy(policy,catalog)
    with request_scope(Budget(seconds=management.MAX_SECONDS,calls=management.MAX_CALLS,posts=3072)):
        p = Projection(config,rpc=rpc,clock=clock)
        validate_catalog_projection(p,catalog)
        check((p.accounting_version,p.custody_version,p.fee_intake_version)==(7,5,1) and
              p.identity==policy['projection_sha256'] and p.max_age<=120, 'projection_identity')
        extra = policy['extra_contracts']
        targets = [row.address for row in p.contracts.values()] + [v['address'] for v in extra.values()]
        check(len(targets)==len(set(targets)), 'duplicate_role')
        header, _, block = p._snapshot()
        expires = min(selection['expires_at'],header['timestamp']+p.max_age)
        expire_at(expires,clock)
        check(header['timestamp']<=selection['expires_at']<=header['timestamp']+600,'invalid_expiry')
        reader = ManagementReader(p,extra,block)
        state = ex.observe(reader, selection, governance)
        controls = state['controls']
        entries = controls['payout']['selected_entries']
        eligible = [r['token_id'] for r in entries if r['status']=='eligible']
        skipped = [[r['token_id'],r['status']] for r in entries if r['status']!='eligible']
        raw = p.rpc.call('eth_getBlockByNumber',[hex(header['number']),False])
        check(raw['hash']==header['hash'] and raw['number']==hex(header['number'])
              and rpc_quantity(raw['timestamp'],'timestamp')==header['timestamp'],'inconsistent_header')
        limit = rpc_quantity(raw['gasLimit'],'block cap',minimum=21000)
        check(limit < 1<<64, 'invalid_block_gas')
        gas = min(int(fee['max_gas_limit']),limit)

        def probe(group):
            subset = dict(selection,parameters={'nft_ids':list(map(int,group))})
            # distributePrincipal takes only IDs, never a caller-selected recipient or hash.
            _,_,data = ex.call_spec(subset,state,'0x'+'1'*64)
            tx = {'from':governance,'to':reader.targets['principal_exit'],'value':'0x0',
                  'data':data,'gas':hex(gas)}
            return p.rpc.call('eth_call',[tx,block])

        groups, unresolved, trials = partition(eligible,probe)
        review = None
        if groups:
            chosen = copy.deepcopy(request)
            chosen['parameters']['nft_ids'] = groups[0]
            # Share the original work budget. The normal preparer authenticates both
            # snapshots, the precise calldata, gas, fee caps, sender balance and expiry.
            review = management.prepare(config,policy,chosen,rpc=rpc,clock=clock,catalog=catalog)
            subset = copy.deepcopy(controls)
            subset['payout']['selected_entries'] = [r for r in entries if r['token_id'] in groups[0]]
            subset['payout']['eligible_count'] = len(groups[0])
            check(review['snapshot']['controls']==subset and review['final_snapshot']['controls']==subset,
                  'state_changed_reconcile_again')
            for phase in ('initial','final'):
                sim = review['simulation'][phase]
                check(sim['transaction_gas']==str(gas) and sim['result']['paid_count']==len(groups[0])
                      and not sim['result']['partial'], 'payout_changed_reconcile_again')
            expires = min(expires,review['expires_at'])
        p._finish(header)
        check(clock()<expires and digest([config,policy,request])==original,'changed_inputs_or_expired')
        return dict(schema=1,kind='unsigned_principal_plan',ready_for_submission=False,
                    original_selection=request,policy_sha256=digest(policy),configuration_sha256=p.identity,
                    anchor=header,valid_until=expires,probe_gas=str(gas),count_probes=trials,
                    skipped=skipped,isolated_no_progress=unresolved,next_unsigned_review=review,
                    later_groups_for_fresh_review=groups[1:],
                    instructions='Resolve pending work first. Reconcile again after every receipt. Later groups are only candidates.')


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('fixed-artwork-source','read-config','policy','selection','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    try:
        check(not os.path.lexists(args.output),'existing_output')
        result = plan(offline.load(args.read_config),offline.load(args.policy),offline.load(args.selection),
                      offline.FixedArtworkCatalog(args.fixed_artwork_source,guarded_only=True))
        raw = offline.render(result)
        check(time.time()<result['valid_until'],'expired_snapshot')
        write_exclusive(args.output,raw)
    except Exception as exc:
        code = exc.code if isinstance(exc,ManagementBlocked) else 'invalid_input_or_incomplete_read'
        print(json.dumps(dict(error=code,ready_for_submission=False)),file=sys.stderr)
        return 1
    print(json.dumps(dict(next_review=result['next_unsigned_review'] is not None,ready_for_submission=False)))
    return 0


if __name__=='__main__':
    sys.exit(main())
