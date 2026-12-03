"""Fresh39-contract construction and genuine seal preflight; no population yet."""
import ast,hashlib,importlib.util,inspect,json,sys,textwrap
from pathlib import Path
R=Path(__file__).resolve().parents[1];B=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
source=R/'reports/full-claim-admission-20261120/tools/native_fixture.py'
spec=importlib.util.spec_from_file_location('q03_retained_native_construction',source);N=importlib.util.module_from_spec(spec);spec.loader.exec_module(N)
N.WORK=B
N.TOKENS=R/'cache-activation-q03-20261202/producer-003/test-out/Mocks.sol'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert N.P.DEFAULT_BUILD_PROFILE=='activation-bitmap-20261202'
assert sha(R/'src/libraries/ExactRoyaltyAllocation.sol')=='16011c45d213be23e8841013c626a3afbe7e0f99d0cd316d1dd2c2cf983a7644'
base=textwrap.dedent(inspect.getsource(N.NativeF6Fixture._configure))
boundary=' # 63 conventional exact-transfer currencies and one explicit tax-failure currency.'
assert base.count(boundary)==1
base=base.split(boundary)[0]+" self.configure('access','seal()')\n require(self.read('access','isSealed()')==[1]and self.read('access','bootstrap()')==[0],'Genuine sealed production Access')\n"
assert base.count('self.sale_end=now+1800')==1
base=base.replace('self.sale_end=now+1800','self.sale_end=now+7*86400')
ast.parse(base);namespace=dict(vars(N));exec(compile(base,'<private_Q03_native_configuration>','exec'),namespace)
class Preflight(N.NativeF6Fixture):
 _configure=namespace['_configure']

def main():
 out=B/'preflight-002';fixture=Preflight(out)
 prep=fixture.prepare()
 N.save(out/'Q03_PLAN.json',{'schema':1,'kind':'new_genuine_Access_Registry39graph_preflight_only',
  'normal_build':fixture.artifacts.profile,'legacy_native_helper_sha256':sha(source),'new_driver_sha256':sha(Path(__file__)),
  'production_contracts_modified':False,'native_registry_override_used':False,'expected_population_this_stage':0,
  'legacy_preparation_expected32_fields_are_not_current_population_claims':True,
  'configuration_delta':'Keep all real admission/binding checks; extend controlled sale end to7days and postpone currency registration/population to later actual entrypoints.',
  'no_protocol_ledger_storage_seeded':True,'public_transactions':0,'production_approved':False})
 try:
  fixture.node=N.OwnedNode(N.ANVIL,out/'node',fixture.initial);fixture.node.__enter__();fixture.rpc=fixture.node
  fixture._construct();print(json.dumps({'stage':'real39constructed','normal_build':fixture.artifacts.profile}),flush=True)
  fixture._configure()
  result={'schema':1,'complete':True,'normal_build':fixture.artifacts.profile,
   'production_instances':39,'actual_normal_Access':True,'actual_normal_Registry':True,'Registry_native_override':False,
   'sealed':fixture.read('access','isSealed()')==[1],'bootstrap_zero':fixture.read('access','bootstrap()')==[0],
   'minted':fixture.read('nft','mintedCount()')[0],'active':fixture.read('royalties','activationCount()')[0],
   'registry_native_identity':fixture.read('pools','isNativePool(bytes32)',N.POOL)==[1],
   'actual_child_assets_registry':fixture.read('activation_assets','registry()')==[int(fixture.contracts['pools'],16)],
   'actual_child_entry_registry':fixture.read('activation_entry','registry()')==[int(fixture.contracts['pools'],16)],
   'actual_registry_contribution_pool':fixture.read('pools','contributionPool()')==[int(N.POOL,16)],
   'actual_chain_id':int(fixture.rpc.call('eth_chainId'),16),'public_transactions':0,'production_approved':False}
  assert all(result[k]for k in('sealed','bootstrap_zero','registry_native_identity','actual_child_assets_registry','actual_child_entry_registry','actual_registry_contribution_pool'))
  assert result['minted']==result['active']==0
  fixture.export_state('PREPOPULATION_STATE.json')
  N.save(out/'CONTINUATION_CONTEXT.json',{'contracts':fixture.contracts,'runtime_pins':fixture.runtime_pins,
   'sale_end':fixture.sale_end,'original_genesis':fixture.initial,'normal_build':fixture.artifacts.profile,
   'source_sha256':fixture.artifacts.source_pins,'public_transactions':0})
  N.save(out/'RESULT.json',result);print(json.dumps(result,sort_keys=True),flush=True)
 finally:
  fixture.__exit__(*sys.exc_info())
  if fixture.node and fixture.node.proc:N.save(out/'STOP.json',{'owned_node_stopped':fixture.node.proc.poll()is not None,'owned_PID':fixture.node.proc.pid,'existing_services_targeted':False})
if __name__=='__main__':main()
