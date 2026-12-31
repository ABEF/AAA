"""Two continuous, unsigned V12 inventory and settlement replays in a private Forge VM."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# Preserve the original capsule when unrelated off-chain services advance.
RELEASE = '6f571e6da92e1a14297929068f1e0b43f47a1ef764e5761968d58d4bbe4e49d5'
SOL = '5002836376d7d36fdc650ad409fff5baf3095d9e7085d784c1edd6deceda15f5'
FORGE = '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101'
SOLC = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(args):
    cap, out = args.capsule.resolve(strict=True), args.output.resolve()
    manifest = cap/'release/popl.json'
    need(sys.flags.isolated and sys.dont_write_bytecode and sha(manifest) == RELEASE and
         sha(cap/'guarded-v12/compiler-output.json') == SOL and
         sha(args.forge) == FORGE and sha(args.solc) == SOLC, 'Original capsule and tools required')
    pins = json.loads(manifest.read_bytes())['service_sha256']
    need(all(sha(cap/path) == digest for path, digest in pins.items()), 'Service identity')
    sys.path[:0] = [str(cap), str(HERE.parent/'v12-sale-content'), str(ROOT)]
    import frontend_api, keeper, indexer
    from zzz_ops import deployment_plan as d, opensea_drop as drop, preseal_plan
    import checkout as c
    from rights import _order, ORDER_HASH
    need(d.capsule_profile(cap) == d.GUARDED_BUILD_PROFILE, 'Guarded profile')
    ctx, _, genesis, _ = c.screen.state(args)
    a = ctx['contracts']
    need(genesis['config']['chainId'] == 4663 and a['seadrop'] == d.SEADROP, 'Chain and SeaDrop')
    code = bytes.fromhex(genesis['alloc'][a['seadrop']]['code'][2:])
    need('0x'+c.keccak256(code).hex() == d.SEADROP_HASH, 'SeaDrop runtime')
    plan = c.plan(a, cap, False)
    need(len(plan['proofs']) == 501 and
         plan['allocations']['public_base'] == '480' and
         plan['allocations']['release_unused_team_to_public'] is False, 'Sale manifest')
    for row in plan['proofs']:
        leaf = drop.mint_leaf(row['minter'], row['mint_params'])
        need(drop.verify_proof(leaf, row['proof'], plan['allowlist_root']), 'Phase proof')
    for name, module in list(sys.modules.items()):
        if name.split('.')[0] in ('frontend_api', 'keeper', 'zzz_ops', 'indexer') and getattr(module, '__file__', None):
            need(Path(module.__file__).resolve().is_relative_to(cap), 'Mixed service source ' + name)
    out.mkdir(exist_ok=False)
    (out/'src').mkdir()
    (out/'test').mkdir()
    inp = out/'fixture'
    inp.mkdir()
    shutil.copyfile(args.population/'private-genesis.json', inp/'genesis.json')
    need(sha(inp/'genesis.json') == c.screen.GENESIS_SHA, 'Genesis copy')
    (inp/'art').write_bytes(b''.join(n.to_bytes(2, 'big') for n in _order()))
    abi = preseal_plan._ABI(d.Artifacts(build_profile=d.GUARDED_BUILD_PROFILE, source_capsule=cap))
    names = {role: name for role, name, _ in d.TOP}
    actions = [
        ('nft', 'setMintPaused', [True]),
        ('seadrop_mint', 'configure', [plan['mint_config'], str(c.PRICE), plan['review_hash']]),
        ('nft', 'updatePublicDrop', [d.SEADROP, plan['public_drop']]),
        ('nft', 'updateAllowList', [d.SEADROP, dict(merkleRoot=plan['allowlist_root'],
                                  publicKeyURIs=[], allowListURI='ar://'+'A'*43+'/fixture/')]),
        ('nft', 'updatePayer', [d.SEADROP, c.PAYER, True]),
        ('nft', 'setMintPaused', [False])]
    for i, (role, method, values) in enumerate(actions):
        data = abi.encode(names[role], method, values)[1]
        (inp/f'config{i}').write_bytes(bytes.fromhex(data[2:]))
    for qty in (1, 4):
        raw = c.mint(plan, c.TEAM, c.TEAM_USER, qty)['data']
        (inp/f'team{qty}').write_bytes(bytes.fromhex(raw[2:]))
    for i in range(500):
        who = c.ALLOW_USER if i == 0 else c.addr(101000+i-1)
        raw = c.mint(plan, c.ALLOW, who, 1, c.PAYER if i == 0 else None)['data']
        (inp/f'allow{i}').write_bytes(bytes.fromhex(raw[2:]))
    source = (HERE/'sale_capacity.t.sol').read_text(encoding='ascii')
    for role in ('nft', 'seadrop_mint', 'access', 'vault', 'royalties', 'seadrop'):
        tag = 'ROLE_' + role.upper() + '_ADDR'
        need(source.count(tag) == 1, tag)
        source = source.replace(tag, 'address(uint160(0x00'+a[role][2:]+'))')
    (out/'test/Sale.t.sol').write_text(source, encoding='ascii', newline='\n')
    # One runner counter covers two long sequences. Every sale call has an explicit local cap.
    (out/'foundry.toml').write_text(
        '[profile.default]\ngas_limit=60000000000\nevm_version="cancun"\noptimizer=true\n'
        'optimizer_runs=200\nvia_ir=true\nfs_permissions=[{access="read",path="./fixture"}]\n',
        encoding='ascii', newline='\n')
    cmd = [str(args.forge.resolve()), 'test', '--root', str(out), '--offline', '--use',
           str(args.solc.resolve()), '--threads', '1', '--isolate', '--match-test',
           r'^test(Full|Partial)Sale\(\)$', '-vv']
    env = {k: v for k, v in os.environ.items()
           if k.upper() in {'TEMP', 'TMP', 'PATH', 'SYSTEMROOT', 'WINDIR', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA'}}
    env['NO_COLOR'] = '1'
    with (out/'private-run.txt').open('xb') as log:
        proc = subprocess.run(cmd, cwd=out, env=env, stdin=subprocess.DEVNULL,
                              stdout=log, stderr=subprocess.STDOUT, timeout=360)
    raw = (out/'private-run.txt').read_text(encoding='utf-8')
    need(proc.returncode == 0 and '2 passed; 0 failed; 0 skipped' in raw and
         raw.count('[PASS] testFullSale()') == raw.count('[PASS] testPartialSale()') == 1,
         'See private-run.txt for failure')
    results = []
    for team, allow, public in ((20, 500, 480), (13, 400, 580)):
        gross = (allow + public)*c.PRICE
        fee = (allow + public)*c.UNIT_FEE
        results.append(dict(team=team, allowlist=allow, public=public, total=team+allow+public,
                            reserved_team=20-team, gross_wei=str(gross), fee_wei=str(fee),
                            creator_wei=str(gross-fee)))
    helper_paths = [Path(__file__).resolve(), HERE/'sale_capacity.t.sol', Path(c.__file__),
                    Path(c.screen.__file__), HERE.parent/'v12-guard-graph/rights.py']
    result = dict(source_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in helper_paths},
                  capsule_sha256=RELEASE, guarded_compiler_output=SOL, tools=dict(forge=FORGE, solc=SOLC),
                  graph_sha256=c.screen.GRAPH_SHA, genesis_sha256=c.screen.GENESIS_SHA,
                  plan_sha256=d.sha(drop.canonical(plan)), proof_count=501, artwork_order_hash=ORDER_HASH,
                  exact_sale_wei=str(c.PRICE), fee_bps=250, public_lifetime=4, max_batch=4,
                  branches=results, controls_per_branch=['transfer then reused ALLOWLIST proof',
                  'lifetime public limit after transfer', 'two requests competing for the final slot',
                  'reverting creator on final payment', 'second buyer after last permitted mint'],
                  checks='Exact sender, fee and creator deltas per batch. All four fixed traits, original recipient, '
                  'stage and zero activation shares/weight per ordinal. Both branches start from fresh genesis.',
                  scope='Offline VM. Synthetic governance, recipients, fees and proof inputs. '
                  'No platform response, live configuration, gas or production qualification.',
                  submitted=0, deployment=False, sealing=False, production_approved=False)
    (out/'result.json').write_text(json.dumps(result, indent=2, sort_keys=True)+'\n',
                                  encoding='utf-8', newline='\n')
    print('Guarded V12 complete and partial sale paths passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for arg in ('capsule', 'cache', 'population', 'output', 'forge', 'solc'):
        parser.add_argument('--'+arg, type=Path, required=True)
    run(parser.parse_args())
