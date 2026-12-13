"""Verify the sealed V12 binding reader on a disposable, unmined Anvil.

All getter code exists only in individual eth_call overrides. No wallet,
deployment or production contract state is involved.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_royalty_helper as lab
from frontend_api import binding_batch as reader, wallet_rpc_batch as wire
from zzz_ops.errors import RpcError


ARTIFACT = lab.ROOT / 'frontend_api/read_batch/WalletBindingBatch.json'
# MSTORE(0, ADDRESS), CALLDATACOPY(32, 0, CALLDATASIZE), then return
# keccak256(abi.encode(address(this)) || msg.data) as one word.
GETTER = bytes.fromhex('305f52365f602037366020015f205f5260205ff3')


def fault_code(selector, fault):
    # Only the last selector on the handoff contract takes this branch.
    # All earlier calls on that same address must continue to work.
    condition = bytes.fromhex('5f3560e01c63') + selector + bytes.fromhex('1460')
    destination = len(condition) + 2 + len(GETTER)
    return condition + bytes([destination, 0x57]) + GETTER + b'\x5b' + fault


def require_revert(action, reason):
    try:
        action()
    except lab.Reverted:
        return
    raise lab.Refused(reason)


def compare(node, anchor, creation):
    roles = tuple(wire._LINKS)
    targets = tuple(f'0x{0xc000-i:040x}' for i in range(len(roles)))
    contracts = {role: SimpleNamespace(address=a) for role, a in zip(roles, targets, strict=True)}
    p = SimpleNamespace(contracts=contracts, wallet_proof_batch=1, mint_integration_version=3,
                        accounting_version=7, execution_price_version=1)
    getters = wire.deployment_calls(p, 'sealed')
    final = getters[-1]
    selector = lab.keccak256(b'moduleAt(uint8)')[:4]
    lab.require(len(getters) == 105 and final == dict(to=contracts['handoff'].address,
                data='0x' + (selector + lab.word(3)).hex()), 'sealed_plan')
    args = reader._arguments(targets)
    start = 32 * (len(targets) + 2)
    prefix = b''.join(lab.word(int(a, 16)) for a in targets) + lab.word(start - 32)
    lab.require(args.startswith(prefix) and len(args) > start and len(creation + args) <= 49152,
                'binding_arguments')
    overrides = {a: dict(code=node.code) for a in targets}

    def call(request):
        tx = {**request, 'from': lab.ORIGIN, 'gas': hex(lab.GAS), 'value': '0x0'}
        return node.rpc('eth_call', [tx, anchor, overrides])

    def helper(encoded):
        return call(dict(data='0x' + (creation + encoded).hex()))

    direct = tuple(call(row) for row in getters)
    expected = tuple('0x' + lab.keccak256(lab.word(int(row['to'], 16)) +
                     bytes.fromhex(row['data'][2:])).hex() for row in getters)
    lab.require(direct == expected, 'direct_values')
    raw = helper(args)
    header = (lab.keccak256(b'PoPL.WalletBindingBatch.v1') + lab.word(node.chain) +
              lab.keccak256(args) + lab.word(len(getters)))
    transcript = bytes.fromhex(''.join(x[2:] for x in direct))
    lab.require(raw == '0x' + (header + transcript).hex(), 'constructor_output')
    lab.require(tuple(reader._parse(raw, args, node.chain)) == direct, 'binding_results')
    other = reader._arguments(targets[::-1])
    for data, chain in ((args, node.chain + 1), (other, node.chain)):
        try:
            reader._parse(raw, data, chain)
        except RpcError:
            continue
        raise lab.Refused('accepted_foreign_response')

    changed = args[:start] + bytes([args[start] ^ 1]) + args[start + 1:]
    require_revert(lambda: helper(changed), 'tampered_plan')
    # Establish each fault through ordinary calls before requiring atomic
    # rejection. SSTORE succeeds in plain eth_call but fails in STATICCALL.
    faults = {'revert': ('5f5ffd', None), 'empty': ('5f5ff3', 0), 'short': ('601f5ff3', 31),
              'long': ('60405ff3', 64), 'write': ('60015f55' + GETTER.hex(), 32)}
    prior = next(i for i, row in enumerate(getters[:-1]) if row['to'] == final['to'])
    for name, (tail, width) in faults.items():
        overrides[final['to']] = dict(code='0x' + fault_code(selector, bytes.fromhex(tail)).hex())
        lab.require(call(getters[prior]) == direct[prior], 'fault_not_isolated')
        if width is None:
            require_revert(lambda: call(final), 'direct_revert')
        else:
            value = call(final)
            lab.require(value == (direct[-1] if name == 'write' else '0x' + '00' * width), 'direct_fault')
        require_revert(lambda: helper(args), 'accepted_' + name)
    lab.require(node.rpc('eth_getCode', [final['to'], '0x0']) == '0x' and
                int(node.rpc('eth_getStorageAt', [final['to'], '0x0', '0x0']), 16) == 0,
                'persistent_override')
    return dict(targets=len(targets), direct_matches=len(direct), result_bytes=(len(raw)-2)//2,
                getter_transcript_sha256=lab.sha(transcript),
                initcode_bytes=len(creation + args), final_faults_rejected=list(faults),
                tampered_plan_rejected=True, wrong_chain_and_arguments_rejected=True)


def verify(anvil):
    path = lab.pinned(anvil, lab.ANVIL)
    artifact = ARTIFACT.read_bytes()
    creation = reader._creation()
    with tempfile.TemporaryDirectory(prefix='v12-binding-') as folder:
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=folder, TMP=folder, HOME=folder, USERPROFILE=folder)
        with lab.owned(path, folder, env, GETTER) as node:
            before = node.baseline()
            result = compare(node, dict(blockHash=before[0], requireCanonical=True), creation)
            lab.require(node.baseline() == before, 'unexpected_persistent_change')
        lab.require(lab.pinned(anvil, lab.ANVIL) == path and ARTIFACT.read_bytes() == artifact,
                    'verification_inputs_changed')
    return dict(complete=True, scope='synthetic_binding_getters_only', anvil_sha256=lab.ANVIL,
                artifact_sha256=lab.sha(artifact), creation_sha256=lab.sha(creation),
                fixture_sha256=lab.sha(GETTER), helper_call_gas_limit=lab.GAS,
                child_stopped=True, transactions=0, deployment=False, production_approved=False, **result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--anvil', required=True)
    try:
        print(json.dumps(verify(parser.parse_args().anvil), sort_keys=True))
    except Exception as error:
        print(json.dumps(dict(complete=False, kind=type(error).__name__,
                              reason=str(error) if isinstance(error, lab.Refused) else 'isolated_check_failed')))
        raise SystemExit(1)
