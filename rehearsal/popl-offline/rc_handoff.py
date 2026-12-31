"""Replay a pinned mixed-owner handoff on both RC1 peers. Only synthetic in-memory EVM state."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent/'v12-replacement')]
from vault_runtime import bind, need, BASE
from review_maximum import verify

GENESIS = '74237375134d2630c8e53d691cf60f5401490f229e18956b8ee866fd85ab681d'
HARNESS = '1ebe953285a106e4f16886d1156e180b77e1b1d81d8daaa545dd2498f47e4d64'
CONFIG = '33badfb982174f3e61e9943132d049e45a7683490e53402d0dac4e9539dce2e8'
OLD = '5002836376d7d36fdc650ad409fff5baf3095d9e7085d784c1edd6deceda15f5'
NEW = 'fb8fbf3dcda36a9c057af97434da72fd77d87bb31f7f6896b01b570fa4158e84'
GRAPH = 'fa97b66d160def77bdb517530c30cdf550988f538ab2752956162b4fab0d0286'
ROLES = '1ef4ea9dd7c7e468e6b7eae346aca42fe40cb4d42e1dd6cc83561ae35dd8326d'
CONTROL = 'a62c2482efc67169fcac411d14ffcd9359ca1452dbcb94ff0689671aa72d2ab8'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, expected):
    need(path.stat().st_size <= 96*1024*1024, 'File size')
    raw = path.read_bytes()
    need(sha(raw) == expected, 'Changed input '+path.name)
    return raw


def vault(graph, spec, output, digest):
    record = json.loads(read(graph, spec))['instances']['vault']
    doc = json.loads(read(output, digest))['contracts']['src/ZZZVault.sol']['ZZZVault']
    raw = bytes.fromhex(doc['evm']['deployedBytecode']['object'])
    need(sha(raw) == record['template_sha256'], 'Vault template')
    return raw, record['offsets']


def project(a, genesis):
    old = vault(HERE.parent/'v12-guard-graph/graph.json', BASE, a.original, OLD)
    new = vault(ROOT/'release/vault-rc1/graph.json', GRAPH, a.candidate, NEW)
    peers = json.loads(read(a.roles, ROLES))
    state = json.loads(genesis)
    need(len(peers)==2 and len({p['vault'] for p in peers})==2, 'Two Vaults')
    for peer in peers:
        values = dict(access=int(peer['access'],16), migrationBudget=int(peer['migration_budget'],16),
                      canonicalChainId=4663)
        account = state['alloc'][peer['vault']]
        need(account['code']==bind(*old, values), 'Old binding')
        account['code'] = bind(*new, values)
    return json.dumps(state, sort_keys=True, separators=(',',':')).encode('ascii')


def runner(a, name, genesis, test):
    out = a.output.resolve()/name
    out.mkdir(exist_ok=False)
    (out/'test').mkdir()
    (out/'src').mkdir()
    (out/'private-genesis.json').write_bytes(genesis)
    (out/'test/Maximum.t.sol').write_bytes(test.encode('ascii'))
    (out/'foundry.toml').write_bytes(read(a.fixture/'foundry.toml',CONFIG))
    cmd = [str(a.forge.resolve()), 'test', '--root', str(out), '--offline', '--use', str(a.solc.resolve()),
           '--threads','1','--isolate','--match-test',r'^testMaximum\(\)$','-vv']
    env = {k:v for k,v in os.environ.items()
           if k.upper() in {'TEMP','TMP','PATH','SYSTEMROOT','WINDIR','USERPROFILE','LOCALAPPDATA','APPDATA'}}
    env['NO_COLOR'] = '1'
    print(name,sha(genesis),flush=True)
    path = out/'private-run.txt'
    with path.open('xb') as f:
        proc = subprocess.run(cmd, cwd=out, env=env, stdin=subprocess.DEVNULL,
                              stdout=f, stderr=subprocess.STDOUT, timeout=1200)
    need(proc.returncode==0 and path.stat().st_size<65536, 'Inspect private '+name+' receipt')
    log = path.read_text(encoding='utf-8')
    need(log.count('[PASS] testMaximum()')==1 and '1 passed; 0 failed; 0 skipped' in log, 'Result')
    return log


def labels(log):
    pairs = re.findall(r'^  ([\w ]+): (0x[0-9a-f]{64}|[0-9]+)$',log,re.M)
    need(len(pairs)==len(dict(pairs)), 'Duplicate log label')
    return dict(pairs)


def run(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json', GENESIS)
    fresh = project(a, seed)
    code = read(a.fixture/'test/Maximum.t.sol', HARNESS).decode('ascii')
    a.output.mkdir(exist_ok=False)
    # Only read the historical destination commitment. No old lifecycle rerun.
    init = code[code.index('        vm.chainId('):code.index('        gov = s.access')]
    control = code[:code.index('    function testMaximum()')]+'    function testMaximum() public {\n'+init+"""
        emit log_named_bytes32("old destination",d.coordinator.deploymentCommitment());
    }
}
"""
    old = labels(runner(a, 'control', seed, control))['old destination']
    need(re.fullmatch(r'0x[0-9a-f]{64}',old) and int(old,16)>0, 'Control commitment')
    marker = '        vm.prank(gov);\n        s.access.startPreparation{gas:BOUND}(n);'
    need(code.count(marker)==1, 'Notice guard')
    code = code.replace(marker, """
        bytes32 current=n.deployment;
        n.deployment=OLD_TARGET;
        require(current!=n.deployment,"stale identity");
        vm.prank(gov);
        (bool ok,bytes memory err)=address(s.access).call{gas:BOUND}(abi.encodeCall(I.startPreparation,(n)));
        require(!ok && keccak256(err)==keccak256(abi.encodeWithSignature("InvalidConfiguration()")),"old notice");
        n.deployment=current;
        emit log_named_bytes32("fresh destination",current);
""".replace('OLD_TARGET',old)+marker)
    log = runner(a,'candidate',fresh,code)
    summary = verify(log)
    observed = labels(log)
    baseline = json.loads(read(ROOT/'evidence/popl-next-20261230/HOLDERS.json', CONTROL))['cases']['mixed']['observed']
    for k in ('different holders','parked ETH','parked ZZZ','records','funding legs','positive funding legs',
              'frozen rights','restored rights','successor rights','backing','effective owner payouts',
              'original page calls','outer groups','resume import','resume export','fund checkpoint','return checkpoint'):
        need(observed[k]==str(baseline[k]), 'Unexpected delta '+k)
    need(observed['shared state root']!=baseline['shared state root'] and
         observed['fresh destination']!=old, 'Deployment-specific identities')
    proof = dict(old_destination=old,baseline=CONTROL,genesis=sha(fresh),historical_fixture=GENESIS,
                 harness=sha(code.encode('ascii')),observed=observed,verified=summary)
    with (a.output/'result.json').open('x',encoding='ascii') as f:
        json.dump(proof, f, sort_keys=True, indent=2)
    print('RC1 mixed-owner commit and funded abort passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for arg in ('fixture','roles','original','candidate','forge','solc','output'):
        parser.add_argument('--'+arg,type=Path,required=True)
    run(parser.parse_args())
