"""Offline exact-envelope reconstruction plan; no EVM, RPC or state writes."""
import collections,gzip,hashlib,json
from pathlib import Path
B=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 transactions=json.loads((B/'hybrid-001/setup-transactions.json').read_bytes())
 records=json.loads(gzip.decompress((B/'live-001/node/rpc-records.json.gz').read_bytes()))
 heads={int(x['response']['result']['number'],16):x['response']['result']for x in records if x['request']['method']=='eth_getBlockByNumber'and isinstance(x['response'].get('result'),dict)}
 byhash={r['receipt']['transactionHash']:r for r in transactions};assert len(byhash)==986
 number=523;pending=None;actions=[]
 for x in records:
  method=x['request']['method'];params=x['request']['params']
  if method=='evm_setNextBlockTimestamp':pending=params[0]
  elif method=='evm_mine':
   number+=1;assert pending is not None
   actions.append({'kind':'empty','number':number,'timestamp':pending,'timestamp_provenance':'actual_evm_setNextBlockTimestamp'});pending=None
  elif method=='eth_sendTransaction'and'result'in x['response']:
   old=byhash[x['response']['result']];height=int(old['receipt']['blockNumber'],16);assert height==number+1;number=height
   stamps={int(v['blockTimestamp'],16)for v in old['receipt']['logs']if 'blockTimestamp'in v};assert len(stamps)<=1
   stamp=int(heads[number]['timestamp'],16)if number in heads else next(iter(stamps))if stamps else None
   if number in heads and stamps:assert stamps=={stamp}
   actions.append({'kind':'transaction','number':number,'original_transaction_hash':old['receipt']['transactionHash'],'timestamp':stamp,'timestamp_provenance':'actual_full_header'if number in heads else'actual_receipt_log_blockTimestamp'if stamps else'NEW_admin_timestamp_not_original','label':old['label'],'row':old})
 assert number==1511 and len(actions)==988
 previous=int(json.loads((B/'population-002/FAILURE_STATE.json').read_bytes())['anchor']['timestamp'],16)
 unknown=known=0
 for i,a in enumerate(actions):
  if a['timestamp']is None:
   assert a['label']=='actual opening native royalty receipt'or(a['label'].startswith('configure:currency_')and a['label'].endswith(':slowFor(address)'))
   following=next(v for v in actions[i+1:]if v['timestamp']is not None)
   a.update(timestamp=previous,neighbor_lower_timestamp=previous,neighbor_upper_timestamp=following['timestamp'],unknown_original_timestamp=True,new_clock_rule='previous evidenced/chosen timestamp, nondecreasing; never an original-time claim')
   assert a['timestamp']<=following['timestamp'];unknown+=1
  elif a['kind']=='transaction':known+=1
  assert a['timestamp']>=previous;previous=a['timestamp']
 assert known==922 and unknown==64
 plan={'schema':1,'kind':'isolated_account_state_reconstruction_not_new_qualification','original_journal_sha256':sha(B/'hybrid-001/setup-transactions.json'),'original_RPC_sha256':sha(B/'live-001/node/rpc-records.json.gz'),'actual_known_transaction_timestamps':known,'explicit_NEW_timestamp_independent_admin_clocks':unknown,'starting_state_file_sha256':sha(B/'population-002/FAILURE_STATE.json'),'expected_original_final_header':heads[1511],'known_headers':heads,'actions':actions,'preparation_source_sha256':sha(__file__),'new_original_blockhash_identity_claimed':False}
 path=B/'RECONSTRUCTION_PLAN_PRIVATE.json'
 with path.open('x')as handle:json.dump(plan,handle,separators=(',',':'))
 print(json.dumps({'plan_sha256':sha(path),'actions':len(actions),'known_transaction_timestamps':known,'NEW_admin_clocks':unknown,'final_account_stateRoot':heads[1511]['stateRoot']}))
if __name__=='__main__':main()
