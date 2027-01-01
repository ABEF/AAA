"""Produce two private synthetic planner outputs for RC1 wallet-draft verification.

Use a separate new private output folder. No submission, signer or RPC transport.
"""
from pathlib import Path
import argparse
import hashlib
import runpy
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
TREE = '52a75211ac5e000f73863beab6af5e73ca55f669f467528273f2ede70e9532ba'


def run(capsule, output):
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise ValueError('Use isolated Python with -I -B')
    verify = runpy.run_path(str(ROOT/'rehearsal/popl-complete/rc1.py'))
    files, _, _, _ = verify['inventory'](capsule)
    if verify['C']['verify_tree'](capsule, files) != TREE:
        raise ValueError('Expected the published RC1 assembly')
    sys.path[:0] = [str(capsule), str(ROOT)]
    from zzz_ops import operator_review as offline
    from zzz_ops.abi import keccak256
    from tests_python import test_v12_management as fixtures
    from tests_python import test_manual_lp_review as manual
    from tests_python import test_management_exit as terminal
    from tests_python.test_frontend_api import words

    catalog = offline.FixedArtworkCatalog(capsule, guarded_only=True)
    planner = runpy.run_path(str(capsule/'scripts/plan-principal.py'))
    action = 'distribute_principal'
    selector = '0x' + keccak256(b'distributePrincipal(uint256[])').hex()[:8]
    output.mkdir(exist_ok=False)
    with patch.object(manual.ManualLPReviewTests, 'catalog', catalog, create=True), \
         patch.object(terminal.ManagementExitTests, 'catalog', catalog, create=True):
        case = unittest.TestCase()
        case.catalog = catalog
        try:
            h = fixtures.V12UnsignedManagement.setup(case, action)
            h.rpc.gas = 100000
            original = h.rpc.call
            first = int(h.request['parameters']['nft_ids'][0])

            def reply(method, params):
                if method == 'eth_call' and params[0]['data'].startswith(selector):
                    tx = params[0]
                    if int(tx['gas'], 16) != 1000000:
                        raise ValueError('Unexpected probe allowance')
                    data = tx['data'][138:]
                    ids = [int(data[i:i+64], 16) for i in range(0, len(data), 64)]
                    h.rpc.output = words(len(ids) - int(split and first in ids))
                return original(method, params)

            h.rpc.call = reply
            for split, name in [(False, 'whole'), (True, 'partial')]:
                plan = planner['plan'](h.config, h.policy, h.request, catalog, rpc=h.rpc, clock=lambda:h.now)
                review = plan['next_unsigned_review']
                if len(review['arguments']['ids']) != (1 if split else 2):
                    raise ValueError('Unexpected selected batch')
                catalog.check(review['review'])
                raw = offline.render(plan)
                with (output/(name+'.json')).open('xb') as f:
                    f.write(raw)
                print(name, h.now, hashlib.sha256(raw).hexdigest())
            if any('sign' in method.lower() or 'send' in method.lower() for method, _ in h.rpc.calls):
                raise ValueError('Expected read-only test calls')
        finally:
            case.doCleanups()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--capsule', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.capsule.resolve(strict=True), args.output)
