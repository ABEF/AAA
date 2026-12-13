#!/usr/bin/env python3
"""Reproduce a fixed read-only artifact without deploying or signing.

Uses only the reviewed compiler executable and one fixed public source/settings.
An output is exclusive; checking compares exact bytes without rewriting a file.
No protocol graph, configuration, checkpoint or release is adopted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'frontend_api/read_batch/WalletSummaryBatch.sol'
COMPILER = '0.8.26+commit.8a97fa7a'
COMPILER_SHA256 = '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67'
SETTINGS = {'optimizer':{'enabled':True,'runs':1,'details':{'yul':False}},
            'viaIR':True,'evmVersion':'cancun',
            'outputSelection':{'*':{'*':['abi','evm.bytecode.object','evm.deployedBytecode.object']}}}
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:raise ValueError(reason)


def build(compiler, *, royalty=False, binding=False):
    need(not (royalty and binding), 'Select only one reader')
    kind = 'binding' if binding else 'royalty' if royalty else 'summary'
    name = 'Wallet' + kind.title() + 'Batch'
    path = f'frontend_api/read_batch/{name}.sol' if kind != 'summary' else SOURCE
    compiler = Path(compiler)
    binary = compiler.read_bytes();source = (ROOT/path).read_bytes()
    need(len(binary)<=32*1024*1024 and sha(binary)==COMPILER_SHA256,'Reviewed compiler binary differs')
    need(0<len(source)<=32*1024,'Reader source exceeds its bound')
    request = {'language':'Solidity','sources':{path:{'content':source.decode('utf-8')}},'settings':SETTINGS}
    compiled = subprocess.run([str(compiler),'--standard-json'],input=json.dumps(request).encode(),
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30,check=True)
    need(len(compiled.stdout)+len(compiled.stderr)<=1048576,'Bounded compiler output required')
    result = json.loads(compiled.stdout)
    need(not any(e['severity']=='error' for e in result.get('errors',[])),'Reader compilation failed')
    need(set(result['contracts'])=={path} and set(result['contracts'][path])=={name},
         'Only the fixed reader contract may compile')
    contract = result['contracts'][path][name]
    code = bytes.fromhex(contract['evm']['bytecode']['object'])
    need(0<len(code)<=49152 and [item['type'] for item in contract['abi']]==['constructor'],
         'Bounded constructor-only reader artifact required')
    need((ROOT/path).read_bytes()==source and sha(compiler.read_bytes())==COMPILER_SHA256,
         'Source or compiler changed during compilation')
    artifact = {'schema':1,'kind':f'constructor_only_static_wallet_{kind}_tool',
        'source':path,'source_sha256':sha(source),'compiler':COMPILER,'compiler_sha256':COMPILER_SHA256,
        'settings':SETTINGS,'abi':contract['abi'],'creation_bytecode':'0x'+code.hex(),'creation_sha256':sha(code),
        'normal_F6_graph_changed':False,'deployment_authorized':False}
    raw = (json.dumps(artifact,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    need(len(raw)<=64*1024,'Bounded reader artifact required')
    return raw,artifact,len(code)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--solc',required=True)
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument('--royalty',action='store_true',help='Use the fixed V12 royalty ledger reader')
    profile.add_argument('--binding',action='store_true',help='Use the fixed V12 binding reader')
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--output');choice.add_argument('--check')
    args = parser.parse_args(argv)
    try:
        raw,artifact,size = build(args.solc,royalty=args.royalty,binding=args.binding)
        if args.check:
            need(Path(args.check).read_bytes()==raw,'Existing reader artifact differs from reproducible build')
        else:
            with Path(args.output).open('xb') as handle:handle.write(raw)
        print(json.dumps({'complete':True,'checked':bool(args.check),'source_sha256':artifact['source_sha256'],
            'creation_sha256':artifact['creation_sha256'],'artifact_sha256':sha(raw),'creation_bytes':size,
            'artifact_bytes':len(raw),'compiler_sha256':COMPILER_SHA256,'normal_F6_graph_changed':False,
            'deployed_or_signed':False},sort_keys=True))
        return 0
    except Exception as error:
        print(json.dumps({'complete':False,'kind':type(error).__name__,'error':'Reader artifact action refused'},
                         sort_keys=True),file=sys.stderr)
        return 1


if __name__=='__main__':raise SystemExit(main())
