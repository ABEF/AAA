"""Generate private synthetic RC1 configuration and independently check the ABI with Cast."""
from copy import deepcopy
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc_preseal as gate

REQUEST = '92aef23f09dffeb4bffb55e250dcbe1c48209453038dbe8a87605b15b029f476'


def address(n):
    return '0x'+format(500000+n, '040x')


def digest(n):
    return '0x'+format(n, '064x')


def make_sale(D, roles, inputs, capsule, out):
    from zzz_ops import opensea_drop as drop
    request = dict(schema=1, chain_id='4663', nft_contract=roles['nft'], seadrop=D.SEADROP,
        seadrop_runtime_keccak256=D.SEADROP_HASH, creator_payout_address=inputs['mint_recipient'],
        fee_bps='250', fee_recipient=address(1), mint_price_wei=str(5*10**16), max_batch='4',
        public_wallet_limit='4', allowed_payers=[address(2),address(3)],
        team=[dict(address=address(4),quantity='20')], allowlist=[address(5),address(6)],
        team_allocation='20', allowlist_allocation='500', release_unused_team_to_public=False,
        team_window=dict(start='100',end='199'), allowlist_window=dict(start='200',end='299'),
        public_window=dict(start='300',end='399'), review_notes_sha256='3'*64,
        source_sha256=drop.source_identity(source_capsule=capsule))
    sale = drop.prepare(request, source_capsule=capsule)
    with (out/'sale.json').open('xb') as f:
        f.write(drop.render(sale))
    return sale


def make_review(D, capsule, raw, out, *, empty=False):
    from zzz_ops import preseal_plan as P
    c = deepcopy(raw['constructor_input'])
    c['qualification_evidence']['metadata'] = '8'*64
    inputs = c['inputs']
    uri = inputs['base_uri']
    if empty:
        inputs['base_uri'] = ''
    roles = {**c['planned_addresses'], **raw['children'], **D.NATIVE, 'seadrop':D.SEADROP}
    sale = make_sale(D, roles, inputs, capsule, out)
    source = P.example(profile=D.FIXED_ARTWORK_PROFILE)
    source.update(constructor_input=c, bootstrap=raw['bootstrap'],
                  child_addresses={k:roles[k] for k in P.CHILDREN})
    pins = {k:v[1] for k,v in P.NATIVE_DEPENDENCIES.items()}

    def pool(fee, tick, main):
        key = dict(currency0=D.ZERO, currency1=roles['zzz'], hooks=D.ZERO, fee=fee, tickSpacing=tick)
        return dict(orientation='1', config=dict(key=key, depositsEnabled=main, operationsEnabled=True,
            rangeBps='5000', triggerBps='100', maxSpotDeviationBps='300', maxSlippageBps='200',
            minRebalanceInterval='43200', minDepositUSD=str(100*10**18), maxPositionUSD=str(10**24)))

    def feed(n, decimals):
        return dict(source=address(n), expectedCodeHash=digest(n), independenceId=digest(n+20),
                    maxAge='3600', feedDecimals=decimals)

    pools = [pool('10020','200',True),pool('3000','60',False)]
    key = pools[1]['config']['key']
    packed = (0,int(roles['zzz'],16),3000,60,0)
    venue = '0x'+D.keccak256(b''.join(n.to_bytes(32,'big') for n in packed)).hex()
    route = dict(source=roles['zzz'], output=D.ZERO, key=key, poolManager=roles['pool_manager'],
        stateView=roles['state_view'], sourceCodeHash=pins['zzz'], outputCodeHash=P.NATIVE_HASH,
        poolManagerCodeHash=pins['pool_manager'], stateViewCodeHash=pins['state_view'], reviewHash=digest(54))
    settings = source['settings']
    settings.update(
        dual_usd={asset:dict(primary=feed(n,dec), secondary=feed(n+1,dec), maxDeviationBps='300',
                             reviewHash=digest(100+n)) for asset,n,dec in [('eth',10,'8'),('zzz',12,'18')]},
        fixed_zzz=dict(expectedCodeHash=pins['zzz'], reviewHash=digest(50)),
        lp_asset=dict(add_fixed_zzz=True),
        migration_zzz=dict(codeHash=pins['zzz'], reviewHash=digest(51)),
        execution_sources=dict(sources=[dict(source=address(12), expectedCodeHash=digest(12),
                                              reviewHash=digest(52))]),
        native_pools=dict(pools=pools),
        routes=dict(execution_pool_ids=[venue], execution_review_hash=digest(53),
                    conversion_routes=[route], conversion_enabled=True),
        confirmation=dict(secondsRequired='600', maximumGap='300', reviewed=digest(55),
                          requireReferenceExit=True, referenceReview=digest(56)),
        artwork=dict(content_uri=uri, order_hash=D.FIXED_ARTWORK_ORDER_HASH),
        seadrop_terms=dict(artifact_path=str(out/'sale.json'),artifact_sha256=D.sha((out/'sale.json').read_bytes())),
        seadrop_upstream=dict(publicKeyURIs=[],allowListURI='ipfs://synthetic-allowlist/',
            dropURI='ipfs://synthetic-drop/',existingFeeRecipients=[],existingPayers=[],
            existingSigners=[],existingTokenGated=[]),
        mint_end=dict(end='399'))
    if empty:
        source['royalty_balance_policy'] = dict(balanceGas='60000',reviewHash=digest(57))
    with (out/'input.json').open('xb') as f:
        f.write(D.render(source))
    cmd = [sys.executable,'-I','-B',str(capsule/'scripts/prepare-preseal.py'),
           '--source-capsule',str(capsule),'--input',str(out/'input.json'),'--output',str(out/'plan.json')]
    proc = subprocess.run(cmd, capture_output=True, timeout=100)
    if proc.returncode:
        raise ValueError('Setup generator failed: '+str(proc.returncode)+' '+proc.stderr.decode('ascii')[:300])
    plan = D.decode((out/'plan.json').read_bytes(),D.MAX_OUTPUT)
    return roles, source, plan, sale


def bindings(D, obs, capsule, source, sale, roles, out):
    from zzz_ops import preseal_plan as P, v12_policy_history as policy, guarded_v12
    inputs = source['constructor_input']['inputs']
    build = D.Artifacts(build_profile=gate.BUILD, source_capsule=capsule)
    pins = guarded_v12.project(build,roles)
    pins.update({k:v[1] for k,v in P.NATIVE_DEPENDENCIES.items()})
    settings = source['settings']
    base = obs['template'](with_policy=True)
    identity = policy.genesis_hash(roles,inputs['mint_recipient'])
    extra = source.get('royalty_balance_policy')
    if extra:
        value = D.keccak256(int(extra['balanceGas']).to_bytes(32,'big')+bytes.fromhex(extra['reviewHash'][2:]))
        identity = '0x'+D.keccak256(bytes.fromhex(identity[2:])+b'ROYALTY_BALANCE'.ljust(32,b'\0')
                                    +(1).to_bytes(32,'big')+value).hex()
    base.update(build=gate.BUILD, genesis_hash=digest(1001),minimum_confirmations=12,
        observed_block=dict(number=50,hash=digest(1002),timestamp=50),bootstrap=source['bootstrap'],
        governance=inputs['governance'],mint_paused=True,protocol_paused=True,
        sale_revision=1,helper_revision=8,mint_end_revision=1,
        content_uri=settings['artwork']['content_uri'],manifest_review_hash=sale['review_hash'],
        lp_rewards=dict(keeper=inputs['keeper'], converter_enabled=True,conversion_loss_bps='100',zzz_decimals='18'),
        policy2=dict(configuration_hash=identity,configuration_revision='1' if extra else '0',
            royalty_balance_gas=extra['balanceGas'] if extra else '50000',
            entry=dict(minimum_activation_usd_18=str(100*10**18), minimum_growth_usd_18=str(5*10**18),
                       maximum_idle_bps='500',revision='1'),
            maintenance=dict(maximum_idle_bps='500',revision='1'),
            gas=dict(payout_gas='180000',source_call_gas='500000',royalty_sync_gas='1000000',
                     revision='2' if extra else '1'),
            metadata=dict(enhanced_usd_18=str(1000*10**18),singularity_usd_18=str(10000*10**18),revision='1')))
    graph = obs['bindings_template']()
    graph.update(policy_plan=base, guardian=inputs['guardian'],sequencer=dict(address=D.ZERO, runtime_keccak256=None))
    for role,record in (base['contracts']|graph['contracts']).items():
        record.update(address=roles[role],runtime_keccak256=pins[role])
    with (out/'graph.json').open('xb') as f:
        f.write(D.render(graph))
    return graph


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for k in ('capsule','request','output'):
        parser.add_argument('--'+k, type=Path,required=True)
    parser.add_argument('--empty',action='store_true')
    a = parser.parse_args()
    capsule = a.capsule.resolve(strict=True)
    D,obs = gate.load(capsule)
    raw = gate.bounded(a.request,1<<20)
    gate.check(D.sha(raw)==REQUEST,'private fixture')
    out = a.output.absolute()
    out.mkdir(exist_ok=False)
    roles,source,plan,sale = make_review(D,capsule,D.decode(raw,1<<20),out,empty=a.empty)
    bindings(D,obs,capsule,source,sale,roles,out)
    print('Synthetic graph prepared',len(roles),len(plan['steps']),flush=True)


if __name__ == '__main__':
    main()
