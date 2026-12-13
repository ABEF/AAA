"""Narrow follow-up to the strict source receipt. Preserve its Permit2 refusal.

Locate relevant callback and settlement code against the pinned source trees.
These are source locations for human review, never a proof of runtime execution.
"""
import argparse
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).parent))
import review as v

UNITS = {
    'zzz': {'PonsV2LauncherToken.sol', 'ERC20.sol', 'ERC20Burnable.sol'},
    'permit2': {'AllowanceTransfer.sol', 'Allowance.sol', 'Permit2.sol', 'SafeTransferLib.sol'},
    'core': {'PoolManager.sol', 'ProtocolFees.sol'},
    'positions': {'PositionManager.sol', 'Notifier.sol', 'DeltaResolver.sol', 'Multicall_v4.sol'},
    'state': {'StateView.sol'},
}
LOOK = re.compile(r'function (?:burn|burnFrom|transferFrom|approve|subscribe|_subscribe|_update|_burn|_pay|'
                  r'_transferFrom|_settlePair|_settle|_modifyLiquidity|_increase|modifyLiquidities|'
                  r'_handleAction|modifyLiquidity|unlock|multicall|setProtocolFee|setProtocolFeeController|'
                  r'getPositionLiquidity)\b|\b(?:notifyModifyLiquidity|_notifyModifyLiquidity|'
                  r'hasSubscriber|unlockCallback|safeTransferFrom|delegatecall|beforeModifyLiquidity|'
                  r'afterModifyLiquidity|_spendAllowance|onlyIfApproved)\b|_mint\(curve_|'
                  r'permit2\.transferFrom|poolManager\.(?:settle|sync|modifyLiquidity)|'
                  r'callerDelta = |feesAccrued|address public immutable|\.expiration|\.amount =')


def verify_permit2(d):
    """Only this exact auxdata shape may differ. Never drop a length blindly."""
    data = d['runtimeBytecode']
    actual = v.payload(data['onchainBytecode'])
    compiler = bytearray(v.payload(data['recompiledBytecode']))
    pin = v.digest(actual)
    v.need(d['runtimeMatch'] == 'match' and d['compilation']['name'] == 'Permit2' and
           pin == v.PINS['EXPECTED_RUNTIME_HASHES']['permit2'], 'Permit2 identity')
    suffix = bytes.fromhex('fea164736f6c6343000811000a')
    expected = (bytes.fromhex('fea2646970667358221220') +
                bytes.fromhex('9739b7e45cc13e1e991a839e4fc8dd704c508a8fb6156d340532ba6ce84cf16a') +
                bytes.fromhex('64736f6c63430008110033'))
    v.need(actual.endswith(suffix) and compiler.endswith(expected) and
           data['immutableReferences'] == {'1026': [{'start': 6983, 'length': 32}],
                                           '1028': [{'start': 6945, 'length': 32}]}, 'Permit2 metadata')
    for i in (6945, 6983):
        v.need(compiler[i-1] == 127 and not any(compiler[i:i+32]), 'Permit2 immutable')
        compiler[i:i+32] = actual[i:i+32]
    v.need(compiler[:-53] == actual[:-12], 'Permit2 executable')
    return dict(runtime_keccak=pin, creation_match=d['creationMatch'], runtime_match=d['runtimeMatch'],
                compiler=d['compilation']['compilerVersion'], actual_length=len(actual),
                compiled_length=len(compiler), executable_length_with_invalid_separator=len(actual)-12,
                immutable_operand_offsets=[6945, 6983], compiled_executable_match=True,
                metadata_equal=False, independent_recompile=False)


def collect(out):
    initial = v.parse((v.BASE / 'SOURCIFY.json').read_bytes())['contracts']
    v.need(initial['permit2'] == {'refused': 'compiled_shape'}, 'prior_scope')
    client = v.Public()
    for role, files in UNITS.items():
        address = v.ADDRESS[role]
        out['stage'] = role
        fields = 'compilation,sources' + (',runtimeBytecode' if role == 'permit2' else '')
        d = client.fetch('sourcify.dev', '/server/v2/contract/4663/' + address + '?fields=' + fields)
        v.need(d['address'].lower() == address and d['chainId'] == '4663', 'source_identity')
        sources = d['sources']
        index = {k: v.sha(entry['content'].encode()) for k, entry in sources.items()}
        key = v.sha(json.dumps(index, sort_keys=True).encode())
        if role == 'permit2':
            out['permit2_followup'] = verify_permit2(d)
            out['permit2_followup']['source_set_sha256'] = key
        else:
            v.need(initial[role]['source_set_sha256'] == key, 'changed_source')
        matches = {}
        for path, entry in sources.items():
            name = path.split('/')[-1]
            if name not in files:
                continue
            for number, line in enumerate(entry['content'].splitlines(), 1):
                if LOOK.search(line) and not line.lstrip().startswith('//'):
                    print(role, name, number, ascii(line.strip())[:160])
                    matches.setdefault(name, []).append(number)
        out['lines'][role] = matches
    out['stage'] = 'located'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    path = v.BASE / 'LOCATIONS.json'
    v.need(not args.record or not path.exists(), 'receipt_exists')
    result = dict(lines={}, release_approved=False, tool_sha256=v.sha(Path(__file__).read_bytes()),
                  library_sha256=v.sha(Path(v.__file__).read_bytes()))
    collect(result)
    if args.record:
        with path.open('x', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(result, indent=2, sort_keys=True) + '\n')
