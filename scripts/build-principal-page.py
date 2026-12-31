"""Reproduce the Principal or Entry helper without changing checkpoint-bound build inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
PROFILE = runpy.run_path(str(HERE/'build-wallet-summary-batch.py'))
SOURCE = 'frontend_api/read_batch/WalletPrincipalBatch.sol'


def build(compiler, *, entry=False):
    name = "WalletEntryBatch" if entry else "WalletPrincipalBatch"
    path = f"frontend_api/read_batch/{name}.sol"
    need, sha = PROFILE['need'], PROFILE['sha']
    compiler = compiler.resolve(strict=True)
    src = HERE.parent/path
    source = src.read_bytes()
    need(compiler.stat().st_size <= 32*1024*1024 and sha(compiler.read_bytes()) == PROFILE['COMPILER_SHA256'],
         'Unreviewed compiler')
    need(0 < len(source) <= 32768, 'Source size')
    request = dict(language='Solidity', sources={path:dict(content=source.decode())},settings=PROFILE['SETTINGS'])
    result = subprocess.run([str(compiler),'--standard-json'],input=json.dumps(request).encode(),
                            stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=True)
    need(len(result.stdout)+len(result.stderr)<=1048576, 'Response size')
    compiled = json.loads(result.stdout)
    need(all(e['severity']!='error' for e in compiled.get('errors',[])) and set(compiled['contracts'])=={path}
         and set(compiled['contracts'][path])=={name}, 'Unexpected compiler result')
    data = compiled['contracts'][path][name]
    code = bytes.fromhex(data['evm']['bytecode']['object'])
    need(0<len(code)<=49152 and [item['type'] for item in data['abi']]==['constructor']
         and source==src.read_bytes() and sha(compiler.read_bytes())==PROFILE['COMPILER_SHA256'],'Build changed')
    kind = 'entry' if entry else 'principal'
    record = dict(schema=1,kind=f'constructor_only_static_wallet_{kind}_tool',source=path,
                  source_sha256=sha(source),compiler=PROFILE['COMPILER'],compiler_sha256=PROFILE['COMPILER_SHA256'],
                  settings=PROFILE['SETTINGS'],abi=data['abi'],creation_bytecode='0x'+code.hex(),
                  creation_sha256=sha(code),normal_F6_graph_changed=False,deployment_authorized=False)
    raw = (json.dumps(record,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=65536, 'Output size')
    return raw


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solc',type=Path,required=True)
    parser.add_argument('--entry',action='store_true',help='Check the fixed Entry binding reader')
    args=parser.parse_args()
    raw=build(args.solc,entry=args.entry)
    source = 'frontend_api/read_batch/WalletEntryBatch.sol' if args.entry else SOURCE
    if raw!=(HERE.parent/source).with_suffix('.json').read_bytes():
        raise SystemExit('Reader reproducibility check failed')
    print('Verified static reader',source,hashlib.sha256(raw).hexdigest())
