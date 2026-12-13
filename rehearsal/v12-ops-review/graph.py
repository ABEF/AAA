"""Private, read-only V12 keeper checks using the guarded graph's authenticated account trie."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'rehearsal/v12-guard-graph')]
import screen
from keeper import monitor, rebalance_confirmation
from keeper.operation_review import review


ARTIFACT = ROOT / 'evidence/v12-guard-graph-20261213'
POP = 'ab5422c59d33e98b8296a0885a6b040220f84e20cbfa6e2c1da9762cc1fa4033'
GAS = 'f08a833c53bd536027940b44a51eb7c2636712887ac4c9051821d1e53a74b679'


def check(value, reason):
    if not value:
        raise ValueError(reason)


def receipt(name, expected):
    raw = (ARTIFACT / name).read_bytes()
    check(hashlib.sha256(raw).hexdigest() == expected, 'Unexpected graph evidence')
    return json.loads(raw)


def configuration(ctx, info, sender, folder):
    roles = ctx['contracts']
    pins = dict(info['runtime_keccak'], **info['external'])
    contracts = {key: roles[key] for key in pins}
    for key, alias in [('budget', 'migration_budget'), ('principal_exit', 'migration')]:
        check(roles[key] == contracts[alias], 'Unexpected role alias')
        contracts[key] = roles[key]
        pins[key] = pins[alias]
    pins['idle_compounding_budget'] = pins['budget']
    return dict(chain_id=4663, contracts=contracts, sender=sender, code_hashes=pins,
        accounting_version=7, custody_version=5, protocol_policy_version=2,
        mint_artwork_profile=3, canonical_schema=12, fee_intake_version=1,
        royalty_settlement_version=4, lp_routing_version=3, execution_price_version=1,
        maintenance_policy_version=3, rebalance_confirmation_version=3,
        execution_quality_version=1, portfolio_version=2, interval_seconds=240,
        idle_compounding_budget=roles['budget'], reviewed_for_live_use=False,
        confirmations=12, state_path=str(folder/'no-journal'),
        health_path=str(folder/'no-heartbeat'), lock_path=str(folder/'no-lock'),
        maintenance=dict(harvest=True, harvest_interval_seconds=3600, minimum_liquidity=1,
            compound=True, compound_idle=True, compound_interval_seconds=3600,
            compound_thresholds={'0x'+'0'*40:1, roles['zzz']:1}))


class LabRead:
    """No endpoint arguments. Check every non-header read against the one canonical anchor."""
    def __init__(self, lab, anchor):
        self.lab = lab
        self.anchor = anchor
        self.calls = 0

    def call(self, method, params):
        self.calls += 1
        check(self.calls <= 512, 'Review calls exceeded')
        if method == 'eth_chainId':
            check(params == [], 'Chain request')
            return int(self.lab.call(method), 16)
        if method == 'eth_getBlockByNumber':
            check(params in (['latest',False], [self.anchor['number'],False]), 'Unexpected header')
        else:
            check(method in ('eth_call','eth_getCode','eth_getBalance') and len(params) == 2
                  and params[1] == dict(blockHash=self.anchor['hash'], requireCanonical=True),
                  'Unpinned or unexpected method')
        return self.lab.call(method, *params)


def run(args):
    out = args.output.resolve()
    out.mkdir(exist_ok=False)
    ctx, info, _, node = screen.restart(args, out)
    check(info == receipt('POPULATION.json', POP), 'Different population')
    with node as local:
        actor, bucket, _ = screen.verify(local, ctx, info)
        header = local.head()
        check(header['hash'] == receipt('GAS.json', GAS)['anchor'], 'Wrong block')
        cfg = configuration(ctx, info, actor, out)
        rpc = LabRead(local,header)
        stamp = int(header['timestamp'],16)
        # Rehearse the synthetic fixture's time, leaving work deadlines on monotonic time.
        clock = SimpleNamespace(time=lambda:stamp, monotonic=time.monotonic)
        with patch.object(monitor,'time',clock), patch.object(rebalance_confirmation,'time',clock):
            result = review(cfg, [bucket], rpc=rpc, now=clock.time)
        check(result['ok'] and result['scope']=='v12_read_only_no_journal'
              and result['keeper_service_approved'] is False
              and result['journal']==dict(available=False,sha256=None), 'Review boundary')
        rows = {r['operation']: r for r in result['operations']}
        check(set(rows)=={'harvest','rebalance','compound'},'Review action set')
        check(rows['rebalance']['state']=='not_needed' and
              rows['rebalance']['reasons']==['inside_adjustment_threshold_and_no_configuration_change'],
              'Rebalance must be unnecessary here')
        for action in ('compound','harvest'):
            row = rows[action]
            check(row['state']=='unavailable' and row['reasons']==['journal_unavailable'],
                  'No verified scheduler clock')
        legs = rows['harvest']['checks']['physical_custody']['value']['physical_legs']
        check(len(legs)==2 and len({leg['lp_token_id'] for leg in legs})==2 and
              all(leg['owner']==cfg['contracts']['vault'] for leg in legs), 'Both LP legs')
        checks = rows['compound']['checks']
        limits = checks['financial_limits']['value']
        idle = limits['post_deployment_idle_ceiling']
        check(idle['source']=='captured_protocol_policy2' and idle['policy']['version']==2 and
              limits['maintenance_policy']['value']['maintenance_loss_bps']==300 and
              checks['onchain_compound_ready']['value'] is True and
              checks['compound_confirmation_coordination']['value']['allowed'] is True and
              checks['lp_execution']['available'] is True, 'Financial or confirmation gate')
        check(all(r['checks']['authority']['worker_authorization']['value'] is True
                  for r in rows.values()), 'Worker authorization')
        check(rows['harvest']['checks']['authority']['contract_permission']=='permissionless',
              'Public harvest distinction')
        # Legacy paths must still refuse this same profile. No RPC, clock,
        # file or simulation may turn a read-only result into a service pass.
        from keeper import health
        from keeper.operation_review import ReadOnlyKeeper
        class NoIO:
            def call(self, *args):
                raise AssertionError('Unexpected RPC during negative control')
        for fn, expected in [(lambda:monitor.Keeper(cfg,rpc=NoIO()), 'separate read-only'),
                             (lambda:review(cfg,[bucket],rpc=NoIO(),simulate=True), 'cannot simulate'),
                             (lambda:ReadOnlyKeeper({**cfg,'reviewed_for_live_use':True},rpc=NoIO()),
                              'explicit read-only')]:
            try:
                fn()
            except ValueError as exc:
                check(expected in str(exc),'Unexpected failure')
            else:
                raise ValueError('Unsafe admission')
        check(health.execution_reasons({},cfg,now=stamp,max_age=1800)==
              ['execution_health_profile_invalid'],'Legacy health admission')
        summary = dict(source_anchor=header['hash'], population_sha256=POP,
            state_root=header['stateRoot'], role_count=len(info['runtime_keccak']),
            lp_legs=len(legs), keeper_authorized_in_fixture=True, maintenance_loss_bps=300,
            idle_cap_bps=idle['bps'], decision_reads=rpc.calls, work_budget=result['work_budget'],
            reasons={k:v['reasons'] for k,v in rows.items()}, journal_available=False,
            public_harvest=True, keeper_service_approved=False, production_approved=False,
            legacy_writer_refused=True, legacy_health_refused=True, simulation_refused=True,
            reviewed_for_live_use_refused=True, clock='injected synthetic block time')
        check(local.head() == header, 'Anchor drift')
        check(not any((out/s).exists() for s in ['no-journal','no-heartbeat','no-lock']), 'Unexpected write')
    with (out / 'decision.json').open('xb') as f:
        f.write((json.dumps(summary,indent=2,sort_keys=True)+'\n').encode())
    print('Guarded V12 keeper checks passed')


if __name__ == '__main__':
    cli = screen.parser()
    run(cli.parse_args())
