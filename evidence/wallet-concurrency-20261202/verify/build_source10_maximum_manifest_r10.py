"""NEW unsigned Source10 maximum-fixture manifest, with actual authenticated inputs.

No network, deployment, signing, dummy runtime, provider approval or adoption.
All operational inputs remain inside the separately owned server namespace.
"""
import argparse
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

ROLES = ('access','nft','vault','rewards','royalties','claim_router','handoff','vault_canonical','principal_exit','rewards_canonical',
 'pools','liquidity','strategy','budget','portfolio_policy','rebalance_confirmation','balancing_router','lp_balance_math','lp_position_executor',
 'protocol_policy','pool_manager','state_view','position_manager','permit2','entry','oracle','activation_assets','contribution_pricing','fees',
 'seadrop_mint','seadrop','metadata_renderer','nft_canonical')
VERSIONS = dict(source_profile=10,mint_integration_version=2,accounting_version=7,lp_allocation_version=1,custody_version=5,
 protocol_policy_version=1,royalty_settlement_version=4,royalty_reporting_schema=5,pricing_version=2,routing_version=3,review_policy_version=2,
 governance_version=2,fee_intake_version=1,portfolio_version=2,maintenance_policy_version=3,rebalance_confirmation_version=3,
 idle_compounding_version=4,lp_routing_version=3,execution_quality_version=1,residual_exit_version=1,residual_reinvest_version=1,
 execution_price_version=1)
SHA = re.compile('[0-9a-f]{64}')
sha = lambda raw: hashlib.sha256(raw).hexdigest()
HEADER_FIELDS = ('parentHash','sha3Uncles','miner','stateRoot','transactionsRoot','receiptsRoot',
 'logsBloom','difficulty','number','gasLimit','gasUsed','timestamp','extraData','mixHash','nonce',
 'baseFeePerGas','withdrawalsRoot','blobGasUsed','excessBlobGas','parentBeaconBlockRoot')
HEADER_QUANTITIES = {'difficulty','number','gasLimit','gasUsed','timestamp','baseFeePerGas','blobGasUsed','excessBlobGas'}

def need(condition, reason):
    if not condition: raise ValueError(reason)

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def pairs(rows):
    result = {}
    for key,value in rows:
        need(key not in result, 'Duplicate input field')
        result[key] = value
    return result

def load(path, expected=None, maximum=1048576):
    with Path(path).open('rb') as handle: raw = handle.read(maximum+1)
    need(len(raw)<=maximum and (expected is None or SHA.fullmatch(expected) and sha(raw)==expected), 'Bounded input pin differs')
    return json.loads(raw,object_pairs_hook=pairs),raw

def save(path,value,maximum=1048576):
    raw = canonical(value)+b'\n'
    need(len(raw)<=maximum, 'Output exceeds existing bound')
    with path.open('xb') as handle: handle.write(raw)
    return sha(raw)

def number(value):
    need(type(value)is int or type(value)is str and re.fullmatch('0x[0-9a-f]+',value), 'Invalid authenticated quantity')
    return value if type(value)is int else int(value,16)

def header_hash(header, keccak):
    # Independently authenticate serialized Cancun headers; Anvil's serialized
    # header does not include its own hash. This is ordinary canonical RLP.
    need(set(header)==set(HEADER_FIELDS), 'Exact pinned Cancun header layout required')
    def rlp(value):
        if type(value)is list:
            data=b''.join(rlp(item) for item in value);base=192
        else:
            data=value;base=128
            if len(data)==1 and data[0]<128:return data
        if len(data)<56:return bytes([base+len(data)])+data
        length=len(data).to_bytes((len(data).bit_length()+7)//8,'big')
        return bytes([base+55+len(length)])+length+data
    values=[]
    for key in HEADER_FIELDS:
        if key in HEADER_QUANTITIES:
            value=number(header[key]);need(value>=0,'Negative header quantity')
            values.append(value.to_bytes((value.bit_length()+7)//8,'big'))
        else:values.append(bytes.fromhex(header[key][2:]))
    return '0x'+keccak(rlp(values)).hex()

def run(a):
    root,website,fixture,out = map(lambda value:Path(value).resolve(),(a.root,a.website,a.fixture,a.output))
    need((root,website,fixture)==(Path('/source-next'),Path('/source-website'),Path('/fixture')) and
         out.is_relative_to(Path('/work')) and not out.exists(), 'Fresh owned source/fixture/output paths required')
    pins,pins_raw = load(a.pins,a.pins_sha256)
    need(pins.get('schema')==1 and sha(Path(__file__).read_bytes())==pins['manifest_builder_sha256'], 'Reviewed builder differs')
    generation,_ = load(a.generation,pins['generation_sha256'])
    sources = {**generation['source_files'],**generation['runtime_additional_files']}
    need(len(sources)==129 and generation['production_adoption']is False, 'Exact new R10 source closure required')
    for name,digest in sources.items():
        need(not Path(name).is_absolute() and '..'not in Path(name).parts and sha((root/name).read_bytes())==digest, 'New source closure differs')
    need(len(pins['website_source_sha256'])==26, 'Complete unchanged website source map required')
    for name,digest in pins['website_source_sha256'].items():
        need(not Path(name).is_absolute() and '..'not in Path(name).parts and sha((website/name).read_bytes())==digest, 'Website source differs')
    source,_ = load(fixture/'FIXTURE_MANIFEST.json',pins['fixture_manifest_sha256'])
    index,_ = load(fixture/'INDEX_RESULT.json',pins['index_result_sha256'])
    need(index.get('complete')is True and index.get('active_nfts')==1000 and index.get('royalty_currencies')==65 and
         index.get('asset_descriptors')==66 and index.get('genuine_indexed_suffix_seconds',0)>=86400 and
         index['source_anchor']==source['source_anchor'] and source.get('active_nfts')==1000 and
         source.get('actual_entry_activations')==1000 and source.get('existing_source445_or32_model_relabelled')is False,
         'Genuine normal1000/65/66/full-day source required')
    projection_config,projection_raw = load(a.projection,pins['projection_config_sha256'])
    activation_config,activation_raw = load(a.activation,pins['activation_config_sha256'])
    limits,_ = load(a.limits,pins['limits_sha256'])
    need(projection_config.get('rpc_urls')==['http://127.0.0.1:19727'], 'Only isolated reviewed loopback provider')
    sys.path.insert(0,str(root))
    from frontend_api.service import Projection
    from frontend_api.activation_config import ActivationConfig
    from frontend_api.transactions import TransactionConfig
    from zzz_ops.abi import keccak256
    need(type(projection_config.get('wallet_summary_batch'))is int and projection_config['wallet_summary_batch']==1,
         'Explicit complete-summary configuration required')
    projection = Projection(projection_config)
    need(projection.chain==4663 and projection.accounting_version==7 and projection.wallet_read_batch==1 and
         projection.mint_integration_version==2 and projection.execution_price_version==1 and
         projection.earnings_history is not None and projection.earnings_history.checkpoint is not None and
         projection.wallet_summary_batch==1 and projection.max_age==120 and projection.confirmations==1,
         'Actual exact7/Source10/read1/120s/one-confirmation fixture required')
    activation = ActivationConfig(activation_config,projection)
    need(activation.schema==2 and activation.routing_version==3 and activation.max_gas_limit==32000000,
         'Actual unchanged32M activation candidate required')
    helper = root/'reports/full-claim-admission-20261120/tools/normal_admission.py'
    module_spec=importlib.util.spec_from_file_location('maximum_pure_transaction_configuration',helper)
    normal=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(normal)
    transactions_config=normal.transaction_configuration(projection)
    transactions=TransactionConfig(transactions_config,projection)
    need(transactions.schema==2 and transactions.max_gas_limit==12000000, 'Existing12M claim policy required')
    need(set(limits)=={'gas','gas_price_wei','network_fee_wei','native_value_wei','contribution_usd_18','maximum_contribution_loss_bps'}, 'Explicit reviewed spending limits required')
    need(type(limits['gas'])is int and 21000<=limits['gas']<=32000000, 'Manifest gas exceeds actual candidate')
    for key,ceiling in (('gas_price_wei',min(transactions.max_price,activation.max_gas_price)),
                        ('network_fee_wei',min(transactions.max_fee,activation.max_network_fee)),
                        ('native_value_wei',2**128-1),('contribution_usd_18',2**128-1)):
        value=limits[key]
        need(type(value)is str and re.fullmatch('[1-9][0-9]*',value) and int(value)<=ceiling, 'Reviewed spending limit differs')
    need(type(limits['maximum_contribution_loss_bps'])is int and 0<=limits['maximum_contribution_loss_bps']<=1000, 'Invalid contribution-loss policy')
    packed=(fixture/'CURRENT_STATE.json.gz').read_bytes()
    need(len(packed)<=16777216 and sha(packed)==pins['current_state_compressed_sha256'], 'Exact current snapshot compressed pin differs')
    with gzip.GzipFile(fileobj=__import__('io').BytesIO(packed)) as handle: decoded=handle.read(134217729)
    need(len(decoded)<=134217728 and sha(decoded)==pins['current_state_decoded_sha256'], 'Exact current snapshot decoded pin differs')
    state=json.loads(decoded)
    headers={number(row['header']['number']):row['header'] for row in state['blocks'] if number(row['header']['number'])!=0}
    genesis=headers[1]['parentHash']
    need(any(number(row['header']['number'])==0 and header_hash(row['header'],keccak256)==genesis for row in state['blocks']), 'Actual genesis ancestry unavailable')
    need(header_hash(headers[projection.start],keccak256)==projection.start_hash==source['deployment_block_hash'] and
         number(state['best_block_number'])==number(index['current_head']['number']) and
         header_hash(headers[number(state['best_block_number'])],keccak256)==index['current_head']['hash'], 'Actual deployment/current headers differ')
    contracts={}
    for role in ROLES:
        target=source['contracts'][role];code=state['accounts'][target]['code']
        need('0x'+keccak256(bytes.fromhex(code[2:])).hex()==source['expected_runtime_pins'][role], 'Actual role runtime differs')
        contracts[role]={'address':target,'runtime_code':code}
    for target,descriptor in projection.assets.items():
        if int(target,16):
            need('0x'+keccak256(bytes.fromhex(state['accounts'][target]['code'][2:])).hex()==descriptor.code_hash, 'Actual reward runtime differs')
    pools={pool for pool,_ in activation.sources};need(len(pools)==1, 'Exactly one contribution pool required')
    pool=pools.pop();inputs=[];zero='0x'+'0'*40
    for symbol,target in (('ETH',zero),('ZZZ',activation.zzz_input)):
        token=activation.tokens[target];policy=activation.sources[pool,target][1]
        code=None if target==zero else state['accounts'][target]['code']
        if target!=zero:need('0x'+keccak256(bytes.fromhex(code[2:])).hex()==token['code_hash'], 'Actual fixedZZZ runtime differs')
        inputs.append(dict(symbol=symbol,address=target,decimals=token['decimals'],valuation_asset=target,enabled=True,
                           runtime_code=code,price_policy_id=token['price_policy']['policy_id'],asset_policy_id=policy))
    rewards=[dict(address=target,symbol=value.symbol,decimals=value.decimals) for target,value in projection.assets.items()]
    need(len(rewards)==66 and len(contracts)==33, 'Actual manifest scope differs')
    basis=dict(projection=projection.identity,transaction=transactions.identity,activation=activation.identity,
               fixture=pins['fixture_manifest_sha256'],index=pins['index_result_sha256'],limits=limits,wallet_summary_profile=1)
    manifest=dict(schema=5,wallet_summary_profile=1,mode='read-and-prepare',environment='rehearsal',id=sha(canonical(basis)),**VERSIONS,
       canonical_schema='0x'+keccak256(b'ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_V10').hex(),
       transaction_policy_schema=2,activation_policy_schema=2,chain_id=4663,genesis_hash=genesis,
       deployment_block=projection.start,deployment_block_hash=projection.start_hash,confirmations=projection.confirmations,
       max_age_seconds=120,chain_name='PoPL isolated genuine1000 F6 lab',api_prefix='/api',rpc_url='http://127.0.0.1:19727',
       projection_sha256=projection.identity,transaction_sha256=transactions.identity,activation_sha256=activation.identity,
       transaction_fee_review=transactions.review,activation_fee_review=activation.fee_review,
       contracts=contracts,pool_id=pool,input_assets=inputs,reward_assets=rewards,limits=limits)
    out.mkdir()
    manifest_sha=save(out/'MANIFEST.json',manifest,2*1048576)
    save(out/'LOCAL_TRANSACTION_CONFIG.json',transactions_config)
    save(out/'PREPARATION.json',dict(schema=1,complete=True,manifest_sha256=manifest_sha,inputs={k:v for k,v in pins.items()if k.endswith('_sha256')},
         actual_runtime_roles=33,actual_reward_descriptors=66,actual_activated_NFTs=1000,genuine_genesis_ancestry_derived=True,
         complete_wallet_summary_profile=1,
         network_calls=0,signing_or_adoption=False,production_approved=False))
    print(json.dumps(dict(complete=True,manifest_sha256=manifest_sha,projection_sha256=projection.identity,production_approved=False)))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ('root','website','fixture','generation','projection','activation','limits','pins','pins-sha256','output'):
        parser.add_argument('--'+key,required=True)
    args=parser.parse_args()
    try: run(args)
    except Exception as error:
        print(json.dumps(dict(complete=False,error='Maximum manifest preparation refused',kind=type(error).__name__,production_approved=False)),file=sys.stderr)
        raise SystemExit(1)
