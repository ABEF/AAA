"""Compare both Entry read plans to direct getters on an owned, unmined Anvil.

All synthetic code is scoped to individual eth_call overrides. No transactions,
deployment, operational configuration or external provider are involved.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_royalty_helper as lab
from verify_binding_helper import GETTER, fault_code, require_revert
from frontend_api import entry_binding_batch as reader
from zzz_ops.errors import RpcError


ARTIFACT = lab.ROOT / 'frontend_api/read_batch/WalletEntryBatch.json'


def compare(node, anchor, creation, kind):
    roles, rows, plan = reader._plan(kind)
    targets = tuple(f'0x{0xd000-i:040x}' for i in range(len(roles)))
    args = reader._arguments(kind, targets)
    # Check every position, including repeated selectors, in the encoded plan.
    packed = b''.join(bytes([index]) + bytes.fromhex(data[2:]) for index, data in rows)
    tail = lab.word(len(plan)) + plan + bytes(-len(plan) % 32)
    lab.require(len(plan) == 5 * len(rows) and packed == plan and args.endswith(tail)
                and len(creation + args) <= 49152, 'entry_plan_encoding')
    overrides = {target: dict(code=node.code) for target in targets}

    def call(request):
        tx = {**request, 'from': lab.ORIGIN, 'gas': hex(lab.GAS), 'value': '0x0'}
        return node.rpc('eth_call', [tx, anchor, overrides])

    def helper(encoded):
        return call(dict(data='0x' + (creation + encoded).hex()))

    getters = [dict(to=targets[index], data=data) for index, data in rows]
    direct = tuple(call(row) for row in getters)
    expected = tuple('0x' + lab.keccak256(lab.word(int(row['to'], 16)) +
                     bytes.fromhex(row['data'][2:])).hex() for row in getters)
    lab.require(direct == expected, 'direct_values')
    raw = helper(args)
    header = (lab.keccak256(b'PoPL.WalletEntryBatch.v1') + lab.word(node.chain) +
              lab.keccak256(args) + lab.word(len(rows)))
    transcript = bytes.fromhex(''.join(x[2:] for x in direct))
    lab.require(raw == '0x' + (header + transcript).hex(), 'constructor_output')
    lab.require(tuple(reader._parse(raw, args, node.chain, len(rows))) == direct, 'entry_results')
    other = reader._arguments(kind, targets[::-1])
    for data, chain in ((args, node.chain + 1), (other, node.chain)):
        try:
            reader._parse(raw, data, chain, len(rows))
        except RpcError:
            continue
        raise lab.Refused('accepted_foreign_response')

    # Modify only the last selector. Even the synthetic getters will return a
    # valid word for it, so rejection must come from the program's plan check.
    offset = len(args) - len(tail) + 32 + len(plan) - 1
    changed = args[:offset] + bytes([args[offset] ^ 1]) + args[offset + 1:]
    require_revert(lambda: helper(changed), 'tampered_plan')

    # A repeated getter can occur earlier in the plan. Pick the latest unique
    # target/selector with a preceding unaffected read at that same address.
    index = next(i for i in reversed(range(len(rows))) if rows.count(rows[i]) == 1
                 and any(row[0] == rows[i][0] for row in rows[:i]))
    target = getters[index]['to']
    selector = bytes.fromhex(getters[index]['data'][2:])
    prior = next(i for i, row in enumerate(getters[:index]) if row['to'] == target)
    faults = {'revert': ('5f5ffd', None), 'empty': ('5f5ff3', 0), 'short': ('601f5ff3', 31),
              'long': ('60405ff3', 64), 'write': ('60015f55' + GETTER.hex(), 32)}
    for name, (tail_code, width) in faults.items():
        overrides[target] = dict(code='0x' + fault_code(selector, bytes.fromhex(tail_code)).hex())
        lab.require(call(getters[prior]) == direct[prior], 'fault_not_isolated')
        if width is None:
            require_revert(lambda: call(getters[index]), 'direct_revert')
        else:
            value = call(getters[index])
            lab.require(value == (direct[index] if name == 'write' else '0x' + '00' * width), 'direct_fault')
        require_revert(lambda: helper(args), 'accepted_' + name)
    lab.require(node.rpc('eth_getCode', [target, '0x0']) == '0x' and
                int(node.rpc('eth_getStorageAt', [target, '0x0', '0x0']), 16) == 0,
                'persistent_override')
    return dict(targets=len(targets), direct_matches=len(direct), repeated_rows=len(rows)-len(set(rows)),
                getter_transcript_sha256=lab.sha(transcript), plan_sha256=lab.sha(plan),
                result_bytes=(len(raw)-2)//2, initcode_bytes=len(creation + args),
                fault_row=index + 1, faults_rejected=list(faults),
                tampered_plan_rejected=True, wrong_chain_and_arguments_rejected=True)


def verify(anvil):
    path = lab.pinned(anvil, lab.ANVIL)
    artifact = ARTIFACT.read_bytes()
    creation = reader._creation()
    with tempfile.TemporaryDirectory(prefix='v12-entry-reader-') as folder:
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=folder, TMP=folder, HOME=folder, USERPROFILE=folder)
        with lab.owned(path, folder, env, GETTER) as node:
            before = node.baseline()
            anchor = dict(blockHash=before[0], requireCanonical=True)
            plans = {kind: compare(node, anchor, creation, kind) for kind in ('configuration', 'portfolio')}
            lab.require(node.baseline() == before, 'unexpected_persistent_change')
        lab.require(lab.pinned(anvil, lab.ANVIL) == path and ARTIFACT.read_bytes() == artifact,
                    'verification_inputs_changed')
    return dict(complete=True, scope='synthetic_entry_getters_only', anvil_sha256=lab.ANVIL,
                artifact_sha256=lab.sha(artifact), creation_sha256=lab.sha(creation),
                fixture_sha256=lab.sha(GETTER), helper_call_gas_limit=lab.GAS, plans=plans,
                child_stopped=True, transactions=0, deployment=False, production_approved=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--anvil', required=True)
    try:
        print(json.dumps(verify(parser.parse_args().anvil), sort_keys=True))
    except Exception as error:
        print(json.dumps(dict(complete=False, kind=type(error).__name__,
                              reason=str(error) if isinstance(error, lab.Refused) else 'isolated_check_failed')))
        raise SystemExit(1)
