"""Run just the V12 import boundary diagnostic on the successful synthetic input."""
from pathlib import Path
import argparse
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from maximum import FORGE, SOLC, need, sha


def run(args):
    forge, solc = args.forge.resolve(), args.solc.resolve()
    need(sha(forge)==FORGE and sha(solc)==SOLC, 'Tools')
    expected = {
        'private-genesis.json':'74237375134d2630c8e53d691cf60f5401490f229e18956b8ee866fd85ab681d',
        'test/Maximum.t.sol':'2cca8c39b28350728a17086aa5f308ae780f04983d4b11aa06da13b501d5f88e',
        'foundry.toml':'33badfb982174f3e61e9943132d049e45a7683490e53402d0dac4e9539dce2e8'}
    dest = args.output.resolve()
    dest.mkdir(exist_ok=False)
    (dest/'test').mkdir()
    (dest/'src').mkdir()
    for name,pin in expected.items():
        path=args.replay/name
        need(path.stat().st_size<=32<<20, 'Input limit')
        (dest/name).write_bytes(path.read_bytes())
        need(sha(dest/name)==pin,'Changed input: '+name)
    (dest/'test/Probe.t.sol').write_bytes((HERE/'Probe.t.sol').read_bytes())
    env={k:v for k,v in os.environ.items()
         if k.upper() in {'TEMP','TMP','PATH','SYSTEMROOT','WINDIR','USERPROFILE','LOCALAPPDATA','APPDATA'}}
    env['NO_COLOR']='1'
    cmd=[str(forge),'test','--root',str(dest),'--offline','--use',str(solc),'--threads','1',
         '--isolate','--match-test',r'^testImportBoundary\(\)$','-vv']
    with (dest/'private-run.txt').open('xb') as f:
        proc=subprocess.run(cmd,cwd=dest,env=env,stdin=subprocess.DEVNULL,stdout=f,
                            stderr=subprocess.STDOUT,timeout=300)
    log=(dest/'private-run.txt').read_text(encoding='ascii')
    print(log[-1200:])
    need(not proc.returncode and log.count('[PASS] testImportBoundary()')==1 and
         '1 passed; 0 failed; 0 skipped' in log,'Focused control')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('replay','output','solc','forge'):
        parser.add_argument('--'+name,required=True,type=Path)
    run(parser.parse_args())
