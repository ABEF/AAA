"""Run the changed RC1 constructor as ordinary in-memory code. No CREATE, RPC or signing."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import vault_rc_review as review
from rc_handoff import GRAPH, NEW, labels, need, read, runner, sha, vault
from vault_runtime import bind

FIXTURE = '78a73cd2d2564b41370d052b709e7b65263de9262d5e3433b89b9f83e3a8a19c'
OLD = '684612f7e8102704fd3f55978acd439bc848e8481ffd0db18ca562b7ea97e701'
NEW_BOUND = 'fe3eea8c4aa2245e732498d248d6eee7fa1325a965096a8b89d384cc17157596'
ALT = '0x0000000000000000000000000000000000764312'


SOL = """
// SPDX-License-Identifier: MIT
pragma solidity 0.8.26;
interface Vm {
    function chainId(uint256) external;
    function loadAllocs(string calldata) external;
    function etch(address,bytes calldata) external;
    function prank(address) external;
    function mockCall(address,bytes calldata,bytes calldata) external;
    function clearMockedCalls() external;
    function load(address,bytes32) external view returns(bytes32);
}
interface Read {
    function protocolPolicy() external view returns (address);
    function activationAssets() external view returns (address);
    function royaltyRewards() external view returns (address);
    function access() external view returns (address);
    function migrationBudget() external view returns (address);
    function canonicalChainId() external view returns (uint256);
}
contract ConstructorCheck {
    Vm constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    event log_named_bytes32(string key,bytes32 value);
    CONSTANTS
    function exercise(bool ok,bytes32 expected) private {
        require(vm.load(target,0)==bytes32(0),"nonempty");
        vm.prank(bootstrap);
        (bool success,bytes memory response) = target.call{gas:10000000}("");
        require(success==ok,"execution");
        if (!ok) {
            require(keccak256(response)==keccak256(abi.encodeWithSignature("InvalidConfiguration()"))
                && vm.load(target,0)==bytes32(0),"rollback");
            return;
        }
        require(response.length==23810 && sha256(response)==expected && vm.load(target,0)==bytes32(uint256(1)),
            "runtime or guard");
        emit log_named_bytes32("runtime",sha256(response));
        vm.etch(target,response);
    }
    function testMaximum() public {
        vm.chainId(4663);
        vm.loadAllocs("private-genesis.json");
        require(Read(controller).protocolPolicy()==policy && policy.code.length>0, "policy");
        require(Read(registry).activationAssets()==assets && Read(nft).royaltyRewards()==royalty,
            "late getters");
        // Execute the unmodified initcode and ABI suffix as code in an empty account.
        // This checks constructor logic only. There is no address creation or code deposit.
        bytes memory init=target.code;
        require(init.length==25174 && target.codehash==payload,"init bytes");
        vm.chainId(4664);
        exercise(false,0);
        vm.chainId(4663);
        vm.mockCall(controller,abi.encodeWithSignature("protocolPolicy()"),abi.encode(address(0)));
        exercise(false,0);
        vm.clearMockedCalls();
        vm.mockCall(budget,abi.encodeWithSignature("access()"),abi.encode(address(0)));
        exercise(false,0);
        vm.clearMockedCalls();
        vm.mockCall(budget,abi.encodeWithSignature("IDLE_COMPOUNDING_VERSION()"),abi.encode(uint256(3)));
        exercise(false,0);
        vm.clearMockedCalls();
        exercise(true,expectedBody);
        require(Read(target).access()==controller && Read(target).migrationBudget()==budget &&
            Read(target).canonicalChainId()==4663,"immutable getters");
        // A second compatible test dependency would satisfy these getter checks.
        // The independent artifact/graph verifier must reject this alternate binding.
        require(alternate.code.length==0 && holder.code.length==0,"fixture collision");
        vm.etch(alternate,budget.code);
        address other=alternate;
        assembly ("memory-safe") { mstore(add(init, mload(init)), other) }
        vm.etch(holder,init);
        vm.prank(bootstrap);
        (bool ok,bytes memory changed) = holder.call{gas:10000000}("");
        require(ok && sha256(changed)==alternateBody && changed.length==23810, "alternate");
        emit log_named_bytes32("alternate",sha256(changed));
    }
}
"""


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def rehash(D, plan, snapshot):
    for name,obj in (('plan',plan),('bindings_plan',plan['bindings_plan']),
                     ('policy_plan',plan['bindings_plan']['policy_plan'])):
        snapshot[name+'_sha256'] = D.sha(D.canonical(obj))


def run(a):
    need(sys.flags.isolated and sys.dont_write_bytecode and not a.output.exists(), 'Use -I -B and new output')
    a.capsule = a.capsule.resolve(strict=True)
    read(a.forge, '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc, '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    D = review.load(a.capsule)
    C = module(a.capsule/'scripts/check-v12-construction.py', 'rc_constructor_check')
    C.load_release(a.capsule)
    need(C.D is D and C.RELEASE==review.PIN, 'Wrong companion')
    source = HERE.parent/'popl-integrity/construction_review.py'
    read(source, FIXTURE)
    read(ROOT/'scripts/check-v12-construction.py','862701ef9abb3f4d7b9f26069b3729ddf8496af8d265b93260b824b6d1f53ab4')
    generator = module(source, 'fixture_only')
    # Reuse the synthetic envelope builder, never a prior verification result.
    generator.C = C
    config,plan,snapshot,rows,_ = generator.create_fixture(a.cache,a.population,a.capsule)
    before = json.loads(read(a.population/'private-accounts.json',
                             '54c191dc558962327ac8eedb418a4a948b822782ac4c4acfbbd0072f5ff827a8'))
    graph = plan['bindings_plan']
    roles = graph['contracts'] | graph['policy_plan']['contracts']
    addresses = {k:v['address'] for k,v in roles.items()}
    target = addresses['vault']
    old = bytes.fromhex(before[target]['code'][2:])
    need(sha(old)==OLD, 'Control body')
    body, offsets = vault(ROOT/'release/vault-rc1/graph.json',GRAPH,
                          a.capsule/'guarded-v12/compiler-output.json',NEW)
    values = dict(access=int(addresses['access'],16),canonicalChainId=4663,
                  migrationBudget=int(addresses['migration_budget'],16))
    runtime = bytes.fromhex(bind(body,offsets,values)[2:])
    alt = bytes.fromhex(bind(body,offsets,dict(values,migrationBudget=int(ALT,16)))[2:])
    need(sha(runtime)==NEW_BOUND and len(runtime)==len(alt)==23810 and runtime!=alt, 'Bound body')
    pin = '0x'+D.keccak256(runtime).hex()
    roles['vault']['runtime_keccak256'] = pin
    rehash(D,plan,snapshot)
    prepared = C.prepare(a.capsule,config,'0',plan,snapshot)
    steps, frames = prepared[:2]
    frame = frames[target]
    record, = (r for r in rows if r['receipt']['contractAddress']==target)
    index = rows.index(record)
    need(record['trace']['output']=='0x'+old.hex() and frame['root']=='vault' and
         frame['pin']==pin and frame['init']==record['trace']['input']==steps[index]['payload'],
         'Vault frame')
    init = bytes.fromhex(frame['init'][2:])
    need(len(init)==25174 and init[-96:]==b''.join(k.to_bytes(32,'big') for k in values.values()),
         'Initcode arguments')
    names = dict(controller='access',budget='migration_budget',policy='protocol_policy',
                 registry='pools',assets='activation_assets',nft='nft',royalty='royalty_rewards')
    # Exact stored runtime dependencies, limited to the five getters' hosts.
    alloc = {addresses[k]:before[addresses[k]] for k in ('access','migration_budget','protocol_policy','pools','nft')}
    alloc[target] = dict(balance='0x0',code=frame['init'],nonce='0x1',storage={})
    constants = {n:addresses[k] for n,k in names.items()}
    constants.update(target=target,bootstrap=frame['owner'],alternate=ALT,holder='0x'+'0'*34+'764313')
    code = [f'address constant {n}=address(uint160(0x00{v[2:]}));' for n,v in constants.items()]
    code += ['bytes32 constant payload=0x'+D.keccak256(init).hex()+';',
             'bytes32 constant expectedBody=0x'+sha(runtime)+';',
             'bytes32 constant alternateBody=0x'+sha(alt)+';']
    harness = SOL.replace('CONSTANTS','\n    '.join(code))
    output = dict(schema=1,build=D.GUARDED_BUILD_PROFILE,manifest=review.PIN,graph=GRAPH,
                  script=sha(Path(__file__).read_bytes()),harness=sha(harness.encode('ascii')),
                  init_sha256=sha(init),init_bytes=len(init),runtime_bytes=len(runtime),
                  immutable_counts={k:len(v) for k,v in offsets.items()},
                  deployment=False,submitted_transactions=0,sealing=False,production_approved=False)
    seed = D.canonical(dict(alloc=alloc))
    a.output.mkdir(exist_ok=False)
    log = runner(a,'evm',seed,harness)
    need(labels(log)==dict(runtime='0x'+sha(runtime),alternate='0x'+sha(alt)), 'EVM mismatch')
    record['trace']['output'] = '0x'+runtime.hex()
    outputs = {}
    check = C.verify(prepared,plan,rows,outputs)
    need(len(outputs)==39 and not check['production_approved'] and not check['ready_for_submission']
         and not check['canonical_history_proven'] and not check['sealing_authorized'], 'Scope')
    refusals = {}
    def reject(name,reason,verify):
        try:
            verify()
        except C.Refused as err:
            need(str(err)==reason,'Unexpected failure '+name)
            refusals[name] = reason
            return
        raise ValueError('Accepted '+name)

    wrong = deepcopy(rows)
    changed = wrong[index]
    changed['trace']['input'] = changed['transaction']['input'] = frame['init'][:-64]+ALT[2:].zfill(64)
    changed['trace']['output'] = '0x'+alt.hex()
    reject('different budget argument','direct transaction or constructor bytes',
           lambda: C.verify(prepared,plan,wrong,outputs))
    changed['transaction']['input'] = changed['trace']['input'] = frame['init']
    reject('different budget runtime','constructor returned different code',
           lambda: C.verify(prepared,plan,wrong,outputs))
    changed['trace']['output'] = '0x'+old.hex()
    reject('prior Vault runtime','runtime length',lambda: C.verify(prepared,plan,wrong,outputs))
    stale, summary = deepcopy(plan), deepcopy(snapshot)
    stale['bindings_plan']['contracts']['vault']['runtime_keccak256'] = '0x'+D.keccak256(old).hex()
    rehash(D,stale,summary)
    reject('prior Vault graph','observed graph differs from build',
           lambda: C.prepare(a.capsule,config,'0',stale,summary))
    for k,m in tuple(sys.modules.items()):
        if k.split('.')[0] in ('frontend_api','keeper','zzz_ops','indexer'):
            need(Path(m.__file__).resolve().is_relative_to(a.capsule),'Wrong import')
    output.update(verified={k:check[k] for k in ('top_level_creations','nested_creations','bindings','sequence_sha256')},
                  seed=sha(seed),receipt=sha((a.output/'evm/private-run.txt').read_bytes()),observed=labels(log),
                  getter_inputs=['Registry.activationAssets()', 'NFT.royaltyRewards()'],
                  constructor_refusals=['different chain','absent policy','wrong budget controller','wrong version'],
                  companion_refusals=refusals, prior_outputs_reused=38,
                  scope='CALL of optimized initcode at an empty simulated Vault slot. Synthetic historical dependencies and envelopes. No CREATE, deployment gas, live getters, signatures or authentic receipts.')
    with (a.output/'result.json').open('xb') as f:
        f.write((json.dumps(output,indent=2,sort_keys=True)+'\n').encode())
    print('RC1 constructor return, two getter dependencies and graph controls passed.')


if __name__=='__main__':
    cli = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('capsule','cache','population','forge','solc','fixture','output'):
        cli.add_argument('--'+name,required=True,type=Path)
    run(cli.parse_args())
