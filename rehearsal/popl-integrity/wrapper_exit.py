"""One offline VM test on the retained synthetic 384-paid cut. No provider or keys."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
FORGE = '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101'
SOLC = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
GENESIS = '61ce0f6acb12e241a333de45d496d38c2ceb477b1ecbffee703a92b5a43f635f'
REVIEW = '2299fd85064a9090018077e686accc966d103fcd26c20468e4c087f20bb93ef5'
CONTEXT = '5ebcb098407e6a13f7738a843aa8badf21cf3952011ccb40e30fa5905debe6b0'


def need(valid, message):
    if not valid:
        raise ValueError(message)


def data(path, pin, maximum=8 << 20):
    need(path.stat().st_size <= maximum, 'File size')
    raw = path.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == pin, 'Input identity')
    return raw


def ledger(rows, after):
    digest = bytes(32)
    left = [0, 0]
    for i, row in enumerate(rows, 1):
        ordinal, token, owner, _, shares, eth, zzz, status = row
        need(i == ordinal and status == ('paid' if i <= 384 else 'unpaid'), 'Order or state')
        recipient = int(owner, 16)
        if after:
            recipient = {385: 0x714002, 386: 0x714003, 387: 0x714005}.get(i, recipient)
        paid = i <= (416 if after else 384)
        words = (i, int(token), recipient, int(shares), int(eth), int(zzz), int(paid))
        digest = hashlib.sha256(digest + b''.join(x.to_bytes(32, 'big') for x in words)).digest()
        if not paid:
            left[0] += int(eth)
            left[1] += int(zzz)
    return '0x'+digest.hex(), list(map(str, left))


def run(args):
    forge, solc = args.forge.resolve(), args.solc.resolve()
    data(forge, FORGE, 256 << 20)
    data(solc, SOLC, 64 << 20)
    raw = data(args.dense/'term1/private-genesis-push384.json', GENESIS)
    genesis = json.loads(raw)
    review = json.loads(data(args.dense/'rev1/private-review.json', REVIEW))
    roles = json.loads(data(args.cache/'population-002/CONTINUATION_CONTEXT.json', CONTEXT))['contracts']
    need(roles['migration'] == review['migration'] and roles['zzz'] == review['zzz'] and
         genesis['config']['chainId'] == review['chain'] == 4663, 'Wrong state')
    need(not {int(x, 16) for x in genesis['alloc']}.intersection(range(0x714001, 0x714007)), 'Collision')
    rows = review['positions']
    need(len(rows) == 1000 and all(r[2] == review['governance'] for r in rows[384:416]), 'Selection')
    before, initial = ledger(rows, False)
    after, final = ledger(rows, True)
    need(initial == [review['terminal'][k] for k in ('remaining_eth','remaining_zzz')], 'Unpaid sums')
    constants = 'address constant OPERATOR = address(uint160(' + str(int(review['governance'], 16)) + '));'
    for label in ('access','nft','vault','royalties','rewards','zzz','migration','policy'):
        key = 'protocol_policy' if label == 'policy' else label
        constants += f'\n    Read constant {label} = Read(address(uint160({int(roles[key],16)})));'
    code = (HERE/'wrapper_exit.sol.inc').read_text('ascii')
    for key, value in (('ROLES',constants), ('STAMP',str(int(genesis['timestamp'],16))),
                       ('BEFORE',before), ('AFTER',after)):
        marker = key + '_PLACEHOLDER'
        need(code.count(marker) == 1, 'Template')
        code = code.replace(marker, value)
    out = args.output.resolve()
    out.mkdir(exist_ok=False)
    (out/'test').mkdir()
    (out/'src').mkdir()
    (out/'private-genesis.json').write_bytes(raw)
    (out/'test/Wrapper.t.sol').write_text(code, 'ascii', newline='\n')
    # This harness ceiling includes the full ledger twice. Payout calls use
    # their own explicit budgets and the actual protocol payoutGas.
    (out/'foundry.toml').write_text(
        '[profile.default]\ngas_limit=2000000000\nevm_version="cancun"\noptimizer=true\nvia_ir=true\n'
        'fs_permissions=[{access="read",path="./private-genesis.json"}]\n',encoding='ascii')
    cmd = [str(forge), 'test', '--root', str(out), '--offline', '--use', str(solc), '--threads',
           '1', '--isolate', '--match-test', r'^testWrappedExit\(\)$', '-vv']
    env = {k:v for k,v in os.environ.items()
           if k.upper() in {'TEMP','TMP','PATH','SYSTEMROOT','WINDIR','USERPROFILE','LOCALAPPDATA','APPDATA'}}
    env['NO_COLOR'] = '1'
    with (out/'private-log.txt').open('xb') as log:
        proc = subprocess.run(cmd, cwd=out, env=env, stdin=subprocess.DEVNULL,
                              stdout=log, stderr=subprocess.STDOUT, timeout=180)
    log = (out/'private-log.txt').read_text('utf-8')
    need(not proc.returncode and log.count('[PASS] testWrappedExit()') == 1 and
         '1 passed; 0 failed; 0 skipped' in log, 'Offline rehearsal failed, inspect the private log')
    readings = re.findall(r'^  (mixed|retry|stop|repeat): ([0-9]+)$',log,re.M)
    gas = {k:int(v) for k,v in readings}
    need(len(readings) == len(gas) == 4 and re.findall(r'^  currencies: ([0-9]+)$',log,re.M)==['1'],
         'Incomplete results')
    print(json.dumps(dict(whole_call_gas_deltas=gas, initial_raw=initial, final_raw=final,
                          paid_raw=[str(int(x)-int(y)) for x,y in zip(initial,final)]), sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('cache','dense','forge','solc','output'):
        parser.add_argument('--'+name, type=Path, required=True)
    run(parser.parse_args())
