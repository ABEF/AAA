#!/usr/bin/env python3
"""Create/check bounded exact-runtime candidates; never adopt or sign anything."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from frontend_api import runtime_catalogue as catalogue
from frontend_api.earnings_checkpoint_build import BuildBudget
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import BudgetedRPC, request_scope


def quantity(raw):
    if type(raw) is not str or re.fullmatch(r'0x(?:0|[1-9a-fA-F][0-9a-fA-F]*)', raw) is None:
        raise ValueError('Malformed canonical block quantity')
    return int(raw, 16)


def header(rpc, number):
    value = rpc.call('eth_getBlockByNumber', [hex(number), False])
    if (type(value) is not dict or quantity(value.get('number')) != number or
            type(value.get('hash')) is not str or catalogue.HASH.fullmatch(value['hash'].lower()) is None):
        raise ValueError('Canonical runtime-catalogue header differs')
    return {'number': number, 'hash': value['hash'].lower()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('--output')
    choice.add_argument('--check')
    parser.add_argument('--sha256')
    parser.add_argument('--block', type=int)
    args = parser.parse_args(argv)
    try:
        with Path(args.config).open('rb') as handle:
            raw_config = handle.read(catalogue.MAX_BYTES + 1)
        if len(raw_config) > catalogue.MAX_BYTES:
            raise ValueError('Configuration exceeds the reviewed input bound')
        config = json.loads(raw_config, object_pairs_hook=catalogue._unique_pairs)
        if type(config) is not dict:
            raise ValueError('Expected an API configuration object')
        if args.check:
            if args.block is not None or not args.sha256 or catalogue.SHA.fullmatch(args.sha256) is None:
                raise ValueError('Checking needs an exact SHA-256 and no block')
            with request_scope(BuildBudget()):
                result = catalogue.check(config, args.check, args.sha256)
        else:
            if args.sha256 is not None:
                raise ValueError('Candidate creation calculates its SHA-256')
            chain, confirmations, start = config['chain_id'], config['confirmations'], config['deployment_block']
            if (type(chain) is not int or chain <= 0 or type(confirmations) is not int or
                    not 1 <= confirmations <= 1024 or type(start) is not int or start < 0):
                raise ValueError('Invalid reviewed chain/depth inputs')
            rpc = BudgetedRPC(Rpc(config['rpc_urls'], chain, timeout=5, retries=2))
            with request_scope(BuildBudget()):
                if rpc.call('eth_chainId', []) != chain:
                    raise ValueError('Runtime catalogue chain differs')
                safe = quantity(rpc.call('eth_blockNumber', [])) - confirmations + 1
                number = safe if args.block is None else args.block
                if not start <= number <= safe:
                    raise ValueError('Runtime catalogue block is not confirmed')
                anchor = header(rpc, number)
                candidate = catalogue.create(config, rpc, {'blockHash': anchor['hash'], 'requireCanonical': True})
                if (header(rpc, number) != anchor or rpc.call('eth_chainId', []) != chain or
                        quantity(rpc.call('eth_blockNumber', [])) - confirmations + 1 < number):
                    raise ValueError('Runtime catalogue anchor/depth changed')
                digest = hashlib.sha256(candidate.raw).hexdigest()
                # The producer and explicit checker both recompute every Keccak.
                catalogue.publish(candidate, args.output)
                result = catalogue.check(config, args.output, digest)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception as exc:
        # Operational configurations/RPC errors can contain credentialed URLs.
        print(json.dumps({'ok': False, 'error': 'Runtime catalogue action refused',
                          'kind': type(exc).__name__}, sort_keys=True), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
