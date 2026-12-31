"""Offline Foundry replay from two synthetic V12 allocations. No provider, keys or chain writes."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent/'v12-guard-graph'), str(ROOT)]
import peer
import screen
from plan import need, pinned

CHECKPOINT = '2e21beeb875ade03d14f2d2cce2a4721ddb153672b50b270920cebbab78ed060'
SOLC = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
FORGE = '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def allocation(args):
    opts = SimpleNamespace(cache=args.cache, population=args.population)
    ctx, _, genesis, source = screen.state(opts)
    second, target = peer.peer(genesis, ctx)
    roles = ctx['contracts']
    state = pinned(args.checkpoint, CHECKPOINT, 1 << 20)
    need(state['active'] == 1000 and genesis['config']['chainId'] == 4663, 'Fixture dimensions')
    for address, diff in state['overlay'].items():
        need(set(diff) <= {'balance', 'nonce', 'stateDiff'}, 'Unexpected state changes')
        account = source[address]
        account.update({k: v for k, v in diff.items() if k != 'stateDiff'})
        account['storage'].update(diff.get('stateDiff', {}))
    for account in source.values():
        account['nonce'] = hex(account['nonce'])
    # Model the post-preparation, already inert peer only. No constructor, seal,
    # preparation or bootstrap operation is executed or inferred from this replay.
    # Access slot 6 packs protocolPolicy + canonicalState. Coordinator slot 1 packs
    # phase, settlementCursor and incomingSource. Check all three via getters too.
    def word(n):
        return f'0x{n:064x}'
    second[target['access']]['storage'][word(6)] = word(int(target['protocol_policy'], 16) | 2 << 160)
    second[target['canonical']]['storage'][word(1)] = word(4 | int(roles['access'], 16) << 16)
    # The source seed has its sale deadline already configured. Inert V12
    # importers take that expired deadline only from the authenticated header.
    royalty = second[target['royalty_rewards']]['storage']
    need(royalty[word(12)] == word(0x1000000006b19f20f10), 'Unexpected royalty header')
    royalty[word(12)] = word(16)
    need(set(second).isdisjoint(source), 'Collision')
    genesis.update(alloc=source | second, timestamp=hex(state['stamp']))
    return genesis, roles, target, state['stamp']


def run(args, *, adapt=None):
    forge, solc = args.forge.resolve(), args.solc.resolve()
    need(sha(forge) == FORGE and sha(solc) == SOLC, 'Tool identities')
    genesis, roles, target, stamp = allocation(args)
    out = args.output.resolve()
    out.mkdir(exist_ok=False)
    (out/'test').mkdir()
    (out/'src').mkdir()
    raw = json.dumps(genesis, sort_keys=True, separators=(',', ':')).encode('ascii')
    (out/'private-genesis.json').write_bytes(raw)
    names = ('access', 'canonical', 'vault', 'membership', 'nft', 'royalty_rewards', 'rewards',
             'fees', 'liquidity', 'migration')
    def system(mapping):
        return 'System('+','.join('I(address(uint160(0x00'+mapping[k][2:]+')))' for k in names)+')'
    template = HERE/'Maximum.t.sol'
    code = template.read_text(encoding='utf-8')
    for marker, value in (('SOURCE_SYSTEM', system(roles)), ('TARGET_SYSTEM', system(target)),
                          ('TOKEN_ADDR', 'address(uint160(0x00'+roles['zzz'][2:]+'))'),
                          ('TIME_ANCHOR', str(stamp))):
        need(code.count(marker) == 1, marker)
        code = code.replace(marker, value)
    if adapt is not None:
        code = adapt(code)
    (out/'test/Maximum.t.sol').write_text(code, encoding='ascii', newline='\n')
    # Forge charges the entire test method, including three 65,000-view
    # comparisons, to a single runner counter. Individual actions below keep
    # their explicit ceilings. This counter is never a transaction budget.
    (out/'foundry.toml').write_text(
        '[profile.default]\ngas_limit=60000000000\nevm_version="cancun"\noptimizer=true\noptimizer_runs=200\nvia_ir=true\n'
        'fs_permissions=[{access="read",path="./private-genesis.json"}]\n', encoding='ascii')
    cmd = [str(forge), 'test', '--root', str(out), '--offline', '--use', str(solc),
           '--threads', '1', '--isolate', '--match-test', r'^testMaximum\(\)$', '-vv']
    env = {k:v for k,v in os.environ.items()
           if k.upper() in {'TEMP','TMP','PATH','SYSTEMROOT','WINDIR','USERPROFILE','LOCALAPPDATA','APPDATA'}}
    env['NO_COLOR'] = '1'
    print('Synthetic allocation SHA256', hashlib.sha256(raw).hexdigest(), flush=True)
    with (out/'private-run.txt').open('xb') as log:
        proc = subprocess.run(cmd, cwd=out, env=env, stdin=subprocess.DEVNULL,
                              stdout=log, stderr=subprocess.STDOUT, timeout=600)
    log = (out/'private-run.txt').read_text(encoding='utf-8')
    if proc.returncode:
        print(log[-1300:])
        raise RuntimeError('Isolated replay did not pass')
    need(log.count('[PASS] testMaximum()') == 1 and '1 passed; 0 failed; 0 skipped' in log, 'Result')
    print(log[-2100:])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for arg in ('cache','population','checkpoint','output','solc','forge'):
        parser.add_argument('--'+arg, type=Path, required=True)
    run(parser.parse_args())
