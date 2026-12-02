"""NEW independent literal-event/raw-state review of a maximum checkpoint.

No Replay/ExactReplay/Tree or financial reader is used. The existing tagged
decoder only parses the immutable checkpoint. LP splitting is independently
evaluated as one rational integer expression; royalties use literal ticket
interval overlap. All calls are read-only against the owned local node.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
import time

SHA=re.compile('[0-9a-f]{64}');HASH=re.compile('0x[0-9a-f]{64}');ZERO='0x'+'0'*40
SCALE=10**36;Q=1<<128;UINT=(1<<256)-1
sha=lambda raw:hashlib.sha256(raw).hexdigest()
enc=lambda value:(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def need(condition,reason):
    if not condition:raise ValueError(reason)

def file_sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for piece in iter(lambda:handle.read(1048576),b''):digest.update(piece)
    return digest.hexdigest()

def load(path,digest,maximum=1048576):
    with Path(path).open('rb') as handle:raw=handle.read(maximum+1)
    need(len(raw)<=maximum and SHA.fullmatch(digest) and sha(raw)==digest,'Reviewed bounded input differs')
    return json.loads(raw),raw

def number(value):
    need(type(value)is int or type(value)is str and re.fullmatch('0x[0-9a-fA-F]+',value),'Malformed quantity')
    value=value if type(value)is int else int(value,16)
    need(0<=value<1<<63,'Quantity outside database domain');return value

def words(data):
    need(type(data)is str and re.fullmatch('0x(?:[0-9a-fA-F]{64})*',data),'Malformed static event words')
    return [int(data[i:i+64],16) for i in range(2,len(data),64)]

def addr(topic):
    need(HASH.fullmatch(topic.lower()) and int(topic[2:26],16)==0,'Malformed event address')
    return '0x'+topic[-40:].lower()

def rational_split(amount,left,total,high,low):
    need(all(type(n)is int and 0<=n<=UINT for n in(amount,left,total,low))and
         0<total and left<=total and type(high)is int and 0<=high<Q and low<total,'Invalid exact split inputs')
    result=(amount*left*Q+high*total+low)//(total*Q)
    need(0<=result<=amount,'Invalid rational LP allocation')
    return result

def tree_claims(raw,book,count):
    """Independent exact rational path traversal; phase is not monetary value."""
    weights,pending,carry=raw['weights'],raw['pending'][book],raw['carry'][book]
    result=[]
    for ordinal in range(1,count+1):
        node,incoming=1,0
        for shift in range(9,-1,-1):
            incoming+=pending.get(node,0)
            need(0<=incoming<=UINT,'Invalid LP whole-unit node amount')
            right=((ordinal-1)>>shift)&1
            if incoming:
                total,left=weights.get(node,0),weights.get(node*2,0)
                high,low=carry.get(node,(0,0))
                need(0<total<=UINT and 0<=left<=total and 0<=high<Q and 0<=low<total,'Invalid LP phase denominator')
                left_money=rational_split(incoming,left,total,high,low)
                incoming=incoming-left_money if right else left_money
            node=node*2+right
        result.append(incoming+pending.get(node,0))
    need(sum(result)==raw['outstanding'][book],'Whole LP leaf units do not conserve outstanding')
    return result

def literal(db,chain,roles,keccak,prefix,through,owner,assets):
    names={
      'mint':('nft','Transfer(address,address,uint256)'),
      'shares':('vault','SharesAdded(uint256,uint256,uint256,uint256)'),
      'weight':('royalties','Activated(uint256,uint256)'),
      'lp':('rewards','PoolRewardsCredited(uint256,address,uint256,uint256)'),
      'royalty':('royalties','RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)'),
      'lp_claim':('rewards','Claimed(uint256,address,address,uint256)'),
      'royalty_claim':('royalties','Claimed(uint256,address,address,uint256)'),
      'conversion':('rewards','LPRewardsConverted(uint256,address,uint256,uint256,uint256,uint256)')}
    specs={(roles[role],'0x'+keccak(signature.encode()).hex()):name for name,(role,signature) in names.items()}
    mints=[];owners={};shares={};weights={};activation=[];lp=[];royalty=[];last=None
    rows=0;royalty_cursors={};prefix_cursors={};asserted_empty=Counter()
    pending_activation=set();last_transaction=None;seen_transactions=set()
    cursor=db.execute('SELECT l.block_number,l.block_hash,l.transaction_hash,l.log_index,l.address,l.raw,b.hash,b.timestamp FROM logs l JOIN blocks b ON b.chain=l.chain AND b.number=l.block_number WHERE l.chain=? AND l.block_number<=? ORDER BY l.block_number,l.log_index',(chain,through))
    for block,block_hash,transaction,index,emitter,raw,canonical_hash,stamp in cursor:
        rows+=1;need(rows<=1000000 and block_hash==canonical_hash,'Noncanonical or oversized indexed log inventory')
        order=(block,index);need(last is None or order>last,'Repeated or out-of-order indexed log');last=order
        if transaction!=last_transaction:
            need(not pending_activation,'Activation lacks a later share event in the same transaction')
            need(transaction not in seen_transactions,'Repeated noncontiguous indexed transaction')
            seen_transactions.add(transaction);last_transaction=transaction
        event=json.loads(raw);topics=event['topics'];data=words(event['data'])
        need(event['address'].lower()==emitter and event['blockHash'].lower()==block_hash and event['transactionHash'].lower()==transaction and number(event['blockNumber'])==block and number(event['logIndex'])==index,'Raw log differs from indexed columns')
        name=specs.get((emitter,topics[0].lower()))
        if name in ('lp_claim','royalty_claim','conversion'):
            asserted_empty[name]+=1;raise ValueError('This finite no-claim/no-conversion reference cannot accept payout events')
        if name=='mint':
            need(len(topics)==4 and not data and int(topics[1],16)==0 and addr(topics[2])==owner,'Unsupported transfer or mint owner')
            identifier=int(topics[3],16);need(identifier>0 and identifier not in owners,'Duplicate NFT mint')
            mints.append(identifier);owners[identifier]=owner
        elif name=='shares':
            need(len(topics)==3 and len(data)==2 and block<=prefix,'Postprefix share changes are outside this finite proof')
            identifier,bucket=int(topics[1],16),int(topics[2],16)
            prior_bucket,prior=shares.get(identifier,(bucket,0))
            need(identifier in owners and identifier in weights and prior_bucket==bucket and bucket>0 and data[0]>0,'Invalid literal share addition')
            if identifier not in shares:
                need(identifier in pending_activation,'Initial shares lack a preceding activation in this transaction')
                pending_activation.remove(identifier)
            shares[identifier]=(bucket,prior+data[0])
        elif name=='weight':
            need(len(topics)==2 and len(data)==1 and block<=prefix,'Postprefix activation outside this finite proof')
            identifier=int(topics[1],16);need(identifier in owners and identifier not in shares and identifier not in weights and data[0]in(1,2,3),'Invalid literal rarity entitlement')
            weights[identifier]=data[0];activation.append(identifier)
            pending_activation.add(identifier)
        elif name=='lp':
            need(len(topics)==3 and len(data)==2 and int(topics[1],16)>0 and sum(data)>0,'Malformed LP credit')
            asset=addr(topics[2]);need(asset in assets,'Unknown LP credit asset')
            lp.append([block,stamp,asset,*map(str,data)])
        elif name=='royalty':
            need(len(topics)==2 and len(data)==5 and data[1]==1000 and data[2]==1500 and len(weights)==1000,'Royalty allocation not the complete initial cohort')
            asset=addr(topics[1]);need(asset in assets and data[0]>0 and data[3]==royalty_cursors.get(asset,0) and 0<=data[3]<1500 and 0<=data[4]<1500 and data[4]==(data[3]+data[0])%1500,'Invalid literal royalty cursor')
            royalty_cursors[asset]=data[4]
            if block<=prefix:prefix_cursors[asset]=data[4]
            royalty.append([block,stamp,asset,*map(str,data)])
    need(not pending_activation,'Activation lacks a later share event in the same transaction')
    need(len(mints)==len(shares)==len(weights)==1000 and Counter(weights.values())=={1:600,2:300,3:100},'Literal genuine1000 population/quotas differ')
    return dict(mints=mints,owners=owners,shares=shares,weights=weights,activation=activation,lp=lp,royalty=royalty,rows=rows,prefix_cursors=prefix_cursors)

def run(a):
    root=Path(a.root).resolve();out=Path(a.output).resolve()
    need(root==Path('/source-next') and out.is_relative_to(Path('/work')) and not out.exists(),'Fresh owned review output required')
    pins,pins_raw=load(a.pins,a.pins_sha256)
    need(pins['schema']==1 and sha(Path(__file__).read_bytes())==pins['reviewer_sha256'],'Independent reviewer source differs')
    generation,_=load(a.generation,pins['source_generation_sha256'])
    all_sources={**generation['source_files'],**generation['runtime_additional_files']}
    need(len(all_sources)==129,'Exact new source closure required')
    for name,digest in all_sources.items():need(file_sha(root/name)==digest,'Reviewed source closure differs')
    config,config_raw=load(a.configuration,pins['configuration_sha256'])
    fixture,_=load(a.fixture,pins['fixture_sha256']);index,_=load(a.index_result,pins['index_result_sha256'])
    build,_=load(a.build_result,pins['build_result_sha256'])
    candidate,candidate_raw=load(a.checkpoint,pins['checkpoint_sha256'],32*1048576)
    need(build.get('complete')is True and build['result']['sha256']==pins['checkpoint_sha256'] and
         build['configuration_sha256']==pins['configuration_sha256'] and build['source_generation_sha256']==pins['source_generation_sha256'], 'Actual candidate/build/config linkage differs')
    need(index['complete']is True and index['active_nfts']==1000 and index['royalty_currencies']==65 and index['asset_descriptors']==66 and
         index['genuine_indexed_suffix_seconds']>=86400 and index['source_anchor']==fixture['source_anchor'],'Actual maximum/full-day fixture differs')
    need(type(config.get('wallet_summary_batch'))is int and config['wallet_summary_batch']==1,
         'Exact enabled complete-summary configuration required')
    need(config['chain_id']==4663 and config['accounting_version']==7 and config['wallet_read_batch']==1 and
         config['rpc_urls']==['http://127.0.0.1:19727'] and 'checkpoint'not in config['earnings_history'],'Only genuine unseeded isolated read configuration')
    database=Path(config['history']['database']).resolve();need(database.is_relative_to(Path('/work')) and file_sha(database)==pins['history_database_sha256']==index['history_database_sha256'],'Independent history SHA differs')
    wal=Path(str(database)+'-wal');need(not wal.exists()or wal.stat().st_size==0,'Uncommitted database unsupported')
    sys.path.insert(0,str(root))
    from frontend_api.earnings_checkpoint import decode,source_identity
    from zzz_ops.abi import keccak256
    from zzz_ops.rpc import Rpc
    from zzz_ops.work_budget import request_scope
    from frontend_api.earnings_checkpoint_build import BuildBudget
    state,anchor,identity=map(decode,(candidate['state'],candidate['anchor'],candidate['identity']))
    need(candidate['schema']==2 and candidate['previous_sha256']is None and candidate['sources']==source_identity(2),'Exact source-bound fresh checkpoint2 required')
    prefix=index['source_anchor'];pn=number(prefix['number']);through=number(index['current_head']['number'])
    need((anchor['number'],anchor['hash'],anchor['timestamp'])==(pn,prefix['hash'],number(prefix['timestamp'])),'Checkpoint prefix differs')
    descriptors={item['address']:{key:item[key] for key in('symbol','decimals','code_hash')}for item in config['assets']}
    profile=config['earnings_history']['deployments'];need(len(profile)==1 and profile[0]['controller']==config['contracts']['access']['address'],'Original one-epoch profile required')
    expected_identity=dict(chain=4663,deployment_block=config['deployment_block'],deployment_hash=config['deployment_block_hash'],
      accounting=7,custody=5,fee_intake=1,royalty_settlement=4,lp_allocation=1,wallet_summary_batch=1,contracts=config['contracts'],
      extra={name:profile[0][name] for name in('fees','membership')},assets=descriptors,
      history=dict(start=config['history']['start_block'],parent=config['history']['start_parent_hash'],contracts=sorted(config['history']['contracts']),
                   nft=config['contracts']['nft']['address'],rewards=config['contracts']['rewards']['address'],royalties=config['contracts']['royalties']['address']))
    if 'runtime_catalogue'in config:
        catalogue_config={key:value for key,value in config.items()if key not in('rpc_urls','runtime_catalogue')}
        catalogue_config['earnings_history']={key:value for key,value in catalogue_config['earnings_history'].items()if key!='checkpoint'}
        expected_identity['runtime_catalogue']=dict(schema=1,sha256=config['runtime_catalogue']['sha256'],
          configuration_sha256=sha(json.dumps(catalogue_config,sort_keys=True,separators=(',',':'),allow_nan=False).encode()))
    need(identity==expected_identity,'Candidate identity differs from explicit configuration fields')
    roles=fixture['contracts'];owner='0x000000000000000000000000000000000000a0a0';assets=tuple(sorted(item['address']for item in config['assets']))
    need(len(assets)==66 and len(set(assets))==66,'Full distinct descriptor inventory required')
    db=sqlite3.connect('file:'+str(database)+'?mode=ro',uri=True)
    try:
        need(db.execute('SELECT next_block FROM cursors WHERE chain=4663').fetchone()[0]==through+1,'Literal database head differs')
        literal_state=literal(db,4663,roles,keccak256,pn,through,owner,assets)
        prefix_row=db.execute('SELECT hash,timestamp FROM blocks WHERE chain=4663 AND number=?',(pn,)).fetchone()
        need(prefix_row==(prefix['hash'],number(prefix['timestamp'])),'Indexed prefix differs')
    finally:db.close()
    shared,accounts,exact=state['shared'],state['accounts'],state['exact_lp']
    need(shared['mints']==literal_state['mints'] and shared['shares']==literal_state['shares'] and shared['weights']==literal_state['weights'] and
         shared['activation_order']==literal_state['activation'] and state['history']['owners']==literal_state['owners'] and
         set(accounts)==set(literal_state['mints']),'All1000 checkpoint NFT identities/shares/weights differ from literal events')
    need(set(shared['members'])==set(literal_state['mints']) and len(state['royalty_assets'])==65 and len(state['lp_assets'])==2,'Complete membership/currency checkpoint required')
    need(all(type(value)is int and value in(1,2,3)for value in shared['weights'].values()) and
         all(type(bucket)is int and type(amount)is int and bucket>0 and amount>0 for bucket,amount in shared['shares'].values()),'Noninteger economic checkpoint fields')
    pair=tuple(state['lp_assets']);need(pair[0]==ZERO and pair[1]!=ZERO and set(pair)<=set(assets),'Fixed ETH/ZZZ pair differs')
    buckets=sorted(set(bucket for bucket,_ in shared['shares'].values()));need(len(buckets)==1,'Finite one-physical-main fixture required')
    bucket=buckets[0];supply=sum(value for domain,value in shared['shares'].values());need(shared['supply']=={bucket:supply},'Exact denominator differs')
    ordinals={identifier:n for n,identifier in enumerate(shared['mints'],1)};need(exact['ordinals']==ordinals,'Immutable ordinals differ')
    lp_expected={};collection_expected={}
    for book,asset in enumerate(pair):
        own=tree_claims(exact['owner_trees'][bucket],book,1000);collective=tree_claims(exact['collective_tree'],book,1000)
        totals=[0,0]
        for identifier in shared['mints']:
            direct=exact['direct'].get((identifier,asset),[0,0]);ordinal=ordinals[identifier]-1
            expected=(own[ordinal]+direct[0],collective[ordinal]+direct[1]);lp_expected[identifier,asset]=expected
            need(accounts[identifier].get(('lp_individual',asset),0)==expected[0]*SCALE and accounts[identifier].get(('lp_collective',asset),0)==expected[1]*SCALE,'Raw LP phase does not match exact NFT earnings')
            totals[0]+=expected[0];totals[1]+=expected[1]
        credited=[sum(int(row[3+n])for row in literal_state['lp']if row[0]<=pn and row[2]==asset)for n in(0,1)]
        need(totals==credited,'All1000 whole LP units differ from literal80/10 receipts')
        collection_expected[asset]=totals
    offsets={};cursor=0
    for identifier in shared['activation_order']:offsets[identifier]=cursor;cursor+=shared['weights'][identifier]
    need(cursor==1500,'Full royalty ticket denominator differs')
    need(shared['ticket_offsets']==offsets and set(shared['cohorts'])==set(state['royalty_assets']) and
         all(cohort==set(shared['mints'])for cohort in shared['cohorts'].values()),'Literal ticket positions or complete healthy cohorts differ')
    prefix_cursors={asset:literal_state['prefix_cursors'].get(asset,0)for asset in state['royalty_assets']}
    need(all(shared['royalty_cursors'].get(asset,0)==value for asset,value in prefix_cursors.items()) and
         set(shared['royalty_cursors'])<=set(state['royalty_assets']),'Literal exact royalty cursor state differs')
    royalty_expected=defaultdict(int)
    for block,stamp,asset,amount,count,weight,before,after in literal_state['royalty']:
        if block>pn:continue
        amount,before=int(amount),int(before);whole,remainder=divmod(amount,1500)
        segments=[(before,min(before+remainder,1500))]
        if before+remainder>1500:segments.append((0,before+remainder-1500))
        for identifier in shared['activation_order']:
            first=offsets[identifier];end=first+shared['weights'][identifier]
            royalty_expected[identifier,asset]+=whole*shared['weights'][identifier]+sum(max(0,min(end,b)-max(first,a))for a,b in segments)
    for identifier in shared['mints']:
        for asset in state['royalty_assets']:
            need(accounts[identifier].get(('royalties',asset),0)==royalty_expected[identifier,asset]*SCALE,'Exact NFT royalty tickets differ from independent interval allocation')
    budget=BuildBudget(seconds=120,calls=4096,posts=8192);rpc=Rpc(['http://127.0.0.1:19727'],4663,timeout=5,retries=1)
    calls=Counter();transcript=hashlib.sha256();began=time.monotonic()
    def read(method,params):
        need(method in('eth_chainId','eth_blockNumber','eth_getBlockByNumber','eth_call','eth_getBalance'),'Independent reads only')
        from zzz_ops.work_budget import consume
        consume('calls');value=rpc.call(method,params);calls[method]+=1;transcript.update(enc([method,params,value]));return value
    def get(role,signature,*arguments,count=1,gas=1000000):
        encoded='0x'+keccak256(signature.encode())[:4].hex()+''.join(format(int(value,16)if type(value)is str else value,'064x')for value in arguments)
        result=read('eth_call',[{'to':roles[role],'data':encoded,'gas':hex(gas)},block])
        values=words(result);need(len(values)==count,'Actual independent static return shape');return values
    def backing(role,asset):
        if asset==ZERO:
            raw=read('eth_getBalance',[roles[role],block])
            need(type(raw)is str and re.fullmatch('0x(?:0|[1-9a-fA-F][0-9a-fA-F]*)',raw),'Malformed exact backing quantity')
            value=int(raw,16);need(value<=UINT,'Backing exceeds uint256');return value
        encoded='0x'+keccak256(b'balanceOf(address)')[:4].hex()+format(int(roles[role],16),'064x')
        result=words(read('eth_call',[{'to':asset,'data':encoded,'gas':'0xc350'},block]))
        need(len(result)==1,'Malformed exact ERC20 backing');return result[0]
    cards=[];selected=sorted(shared['mints'])[:8]
    with request_scope(budget):
        need(read('eth_chainId',[])==4663,'Owned review chain differs')
        current=read('eth_getBlockByNumber',['latest',False]);prefix_live=read('eth_getBlockByNumber',[hex(pn),False])
        need(prefix_live['hash']==prefix['hash'] and current['timestamp'] and number(current['timestamp'])-anchor['timestamp']>=86400,'Canonical prefix/full-day proof differs')
        block={'blockHash':prefix['hash'],'requireCanonical':True}
        need(get('nft','balanceOf(address)',owner)==[1000] and get('nft','mintedCount()')==[1000] and
             get('royalties','activationCount()')==[1000] and get('royalties','totalWeight()')==[1500] and get('royalties','royaltiesOpen()')==[1],'Actual prefix population/opening differs')
        need(get('vault','bucketTotalShares(uint256)',bucket)==[supply],'Actual prefix supply differs')
        for domain,raw_tree in [(0,exact['collective_tree']),(bucket,exact['owner_trees'][bucket])]:
            need(get('rewards','allocationTree(uint256)',domain,count=3)==[raw_tree['weights'][1],*raw_tree['outstanding']],'Actual prefix tree totals differ')
        for asset in pair:
            direct=sum(sum(values)for (identifier,token),values in exact['direct'].items()if token==asset)
            need(get('rewards','liabilities(address)',asset)==[sum(collection_expected[asset])] and
                 get('rewards','orphaned(address)',asset)==[0] and get('rewards','directLiabilities(address)',asset)==[direct],
                 'Actual prefix LP liabilities/direct/orphan books differ')
            need(backing('rewards',asset)>=sum(collection_expected[asset]),'Actual prefix LP units lack raw asset backing')
        for asset in state['royalty_assets']:
            actual=get('royalties','liabilities(address)',asset)[0]
            need(actual==sum(royalty_expected[i,asset]for i in shared['mints']) and
                 get('royalties','pending(address)',asset)==[0] and get('royalties','openingPool(address)',asset)==[0] and get('royalties','orphaned(address)',asset)==[0], 'Actual prefix royalty liabilities or unallocated state differs')
            need(backing('royalties',asset)>=actual,'Actual prefix royalty units lack raw asset backing')
            need(get('royalties','eligibleCount(address)',asset)==[1000] and
                 get('royalties','eligibleWeight(address)',asset)==[1500] and
                 get('royalties','allocationCursor(address)',asset)==[prefix_cursors[asset]],'Actual prefix currency cohort or cursor differs')
        for identifier in selected:
            lp={}
            for asset in pair:
                actual=get('rewards','claimableComponents(uint256,address)',identifier,asset,count=2,gas=500000)
                need(tuple(actual)==lp_expected[identifier,asset],'Actual prefix selected LP phases differ');lp[asset]=list(map(str,actual))
            royalties={}
            for asset in state['royalty_assets']:
                actual=get('royalties','claimable(uint256,address)',identifier,asset)[0]
                need(actual==royalty_expected[identifier,asset],'Actual prefix selected royalty amount differs');royalties[asset]=str(actual)
            cards.append(dict(token_id=str(identifier),lp=lp,royalties=royalties))
        need(read('eth_getBlockByNumber',[hex(pn),False])==prefix_live and read('eth_chainId',[])==4663,'Prefix changed during independent review')
    need(file_sha(database)==pins['history_database_sha256'] and (not wal.exists()or wal.stat().st_size==0),'History changed during review')
    for name,digest in all_sources.items():need(file_sha(root/name)==digest,'Source changed during independent review')
    need(source_identity(2)==candidate['sources'] and file_sha(a.checkpoint)==pins['checkpoint_sha256'],'Candidate semantic source or bytes changed')
    projection_sha=sha(json.dumps({key:value for key,value in config.items()if key!='rpc_urls'},sort_keys=True,separators=(',',':')).encode())
    expected=dict(schema=1,kind='independent_literal_events_and_canonical_prefix_reads',chain_id=4663,owner=owner,prefix=prefix,
      through_block=index['current_head'],assets=list(assets),royalty_assets=list(state['royalty_assets']),pair=list(pair),bucket=str(bucket),supply=str(supply),
      shares=[[str(i),str(shared['shares'][i][1])]for i in sorted(shared['mints'])],cards_prefix=cards,
      lp_credits=literal_state['lp'],royalty_credits=literal_state['royalty'],
      no_claims_conversions_transfers_or_postprefix_share_changes=True,all1000_same_owner=True,
      source_generation_sha256=pins['source_generation_sha256'],history_database_sha256=pins['history_database_sha256'],
      current_state_values_must_be_rechecked_in_timed_journey=True,historical_prefix_reads_reused_explicitly=True,
      not_a_cryptographic_log_completeness_proof=True,production_approved=False)
    raw=enc(expected);need(len(raw)<=1048576,'Independent reference exceeds one MiB')
    out.mkdir()
    with (out/'LITERAL_EXPECTATIONS.json').open('xb')as handle:handle.write(raw)
    result=dict(schema=1,complete=True,reviewed_checkpoint_sha256=pins['checkpoint_sha256'],source_generation_sha256=pins['source_generation_sha256'],
      configuration_sha256=pins['configuration_sha256'],configuration_file_sha256=pins['configuration_sha256'],projection_sha256=projection_sha,
      history_database_sha256=pins['history_database_sha256'],active_nfts=1000,royalty_currencies=65,asset_descriptors=66,
      raw_total_economic_assertions=True,all1000_literal_shares_weights_owners_and_raw_unit_accounts=True,
      independent_rational_LP_tree_traversal=True,independent_literal_rotating_ticket_allocation=True,actual_prefix_cards=8,
      independent_literal_currency_cohorts_ticket_offsets_and_cursor_chains=True,
      activation_then_shares_same_transaction_checked=True,
      prefix_actual_read_calls=dict(calls),prefix_actual_elapsed_seconds=time.monotonic()-began,transcript_sha256=transcript.hexdigest(),
      literal_reference_sha256=sha(raw),literal_reference_bytes=len(raw),existing_files_modified=False,
      candidate_adopted=False,production_approved=False)
    with(out/'INDEPENDENT_REVIEW.json').open('xb')as handle:handle.write(enc(result))
    print(json.dumps({key:result[key]for key in('complete','literal_reference_sha256','literal_reference_bytes','active_nfts','production_approved')}))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in('root','configuration','fixture','index-result','build-result','checkpoint','generation','pins','pins-sha256','output'):
        parser.add_argument('--'+key,required=True)
    args=parser.parse_args()
    try:run(args)
    except Exception as error:
        print(json.dumps(dict(complete=False,error='Independent maximum review refused',kind=type(error).__name__,production_approved=False)),file=sys.stderr)
        raise SystemExit(1)
