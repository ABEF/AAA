"""Match current operator selectors against the guarded ABI and test role separation on a private projection."""
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE.parent/x) for x in ('popl-integration', 'v12-lifecycle')]
from bundle import admit
from session import run, need, address, number, screen, selector, hash_rows


def encode(fields):
    """Minimal decodable arguments, with empty lists and well formed tuple offsets."""
    items = []
    for field in fields:
        typ = field['type']
        if typ == 'tuple':
            items.append(encode(field['components']))
        elif typ.endswith('[]') or typ in ('bytes', 'string'):
            items.append((True, [0]))
        else:
            need(re.fullmatch(r'address|bool|u?int\d+|bytes32', typ), 'Unexpected type ' + typ)
            items.append((False, [1]))
    size = sum(1 if dynamic else len(value) for dynamic, value in items)
    head, tail = [], []
    for dynamic, value in items:
        if dynamic:
            head.append((size+len(tail))*32)
            tail.extend(value)
        else:
            head.extend(value)
    return any(d for d, _ in items), head+tail


def signature(row):
    def kind(param):
        if param['type'].startswith('tuple'):
            return '('+','.join(map(kind, param['components']))+')'+param['type'][5:]
        return param['type']
    return row['name']+'('+','.join(map(kind, row['inputs']))+')'


def inventory(root):
    evidence = admit(root)
    graph = screen.load(screen.seed.HERE/'graph.json', screen.seed.GRAPH)
    need(graph['guarded_output_sha256'] == evidence['compiler_output'], 'Graph drift')
    release = json.loads((root/'guarded-v12/compiler-output.json').read_bytes())
    policy = json.loads((root/'release/management.json').read_bytes())
    expected = {(name, sig) for name, items in policy.items() for sig, _ in items}
    rows = {}
    name = None
    for line in (ROOT/'docs/V12_CALLS.md').read_text('utf-8').splitlines():
        if line.startswith('### '):
            name = line[4:]
        match = re.match(r'^\| `([GBNK])` `([^`]+)`<br>`(0x[0-9a-f]{8})` nonpayable ', line)
        if match:
            tag, sig, method = match.groups()
            need((name, sig) not in rows and selector(sig) == method, 'Duplicate or stale method '+sig)
            rows[name, sig] = tag, method
    need(Counter(r[0] for r in rows.values()) == dict(G=71, B=10, N=2, K=7), 'Review operator coverage')
    need(expected == {key for key, (tag, _) in rows.items()
                      if tag in ('G', 'B') and key[0] != 'ZZZSeaDropMint'}, 'Management mismatch')
    found = {}
    for role, record in graph['instances'].items():
        name, path = record['contract'], record['source']
        if not any(c == name for c, _ in rows):
            continue
        functions = release['contracts'][path][name]['abi']
        for entry in functions:
            if entry['type'] != 'function' or entry['stateMutability'] in ('view','pure'):
                continue
            sig = signature(entry)
            if (name, sig) in rows:
                need(entry['stateMutability'] == 'nonpayable', 'Unexpected payable function')
                tag, method = rows[name, sig]
                found[name, sig] = (role, tag, method, entry)
    need(set(found) == set(rows), 'Missing live selector')
    return evidence, found


def examine(s, found):
    keeper, guardian, candidate, payee = (address(0xa01180+i) for i in range(4))
    need(all(a not in s.accounts for a in (keeper, guardian, candidate, payee)), 'Occupied actor')
    need(s.one('access','isSealed()') == 1 and not s.one('access','paused()'), 'Expected operating fixture')
    for actor, method in ((keeper,'setKeeper'), (guardian,'setGuardian')):
        s.step(method, s.tx(s.gov, 'access', method+'(address,bool)', number(actor), 1))
    need(s.one('access','keeperAuthorized(address)', number(keeper)) == 1 and
         s.one('access','guardians(address)', number(guardian)) == 1, 'Role setup')
    matrix = []
    for (name, sig), (role, tag, method, entry) in sorted(found.items()):
        if sig == 'seal()':
            matrix.append([role, sig, tag, 'static only'])
            continue
        _, words = encode(entry['inputs'])
        body = method+''.join(f'{word:064x}' for word in words)
        reason = 'InvalidState' if sig.startswith('recoverCancelledRoyalties(') else 'Unauthorized'
        for actor, who in [(s.other,'holder'), (guardian,'guardian'), (keeper,'keeper')]:
            if (tag == 'K' and actor == keeper) or (sig == 'setPaused(bool)' and actor == guardian):
                continue
            s.reject(who+' '+role+'.'+sig, dict(to=s.a[role], data=body, gas=hex(12_000_000),
                     **{'from':actor}), reason)
        matrix.append([role, sig, tag, reason])
    s.results['selectors'] = dict(count=len(matrix), classes=dict(Counter(r[2] for r in matrix)),
        matrix_sha256=hash_rows(matrix), negative_cases=len(s.rejections),
        coverage='Minimal ABI arguments. seal static only. Cancelled royalty recovery stops at phase check.')
    # These are independent capabilities. Exercise a handover with live grants
    # and a pending proceeds nominee, including cancellation by the successor.
    before = s.get('protocol_policy','salePolicy()')
    need(before[2] == 0, 'Outstanding payee')
    def propose(who, nominee):
        return s.tx(who,'protocol_policy','proposeMintRecipient(address,bytes32)',number(nominee),1)
    accept = s.tx(payee, 'protocol_policy','acceptMintRecipient()')
    s.step('propose future proceeds', propose(s.gov,payee))
    s.step('propose governance during nomination', s.tx(s.gov,'access','proposeGovernance(address)',number(candidate)))
    s.step('accept governance during nomination', s.tx(candidate,'access','acceptGovernance()'))
    need(s.get('protocol_policy','salePolicy()') == [*before[:2], number(payee), before[3]+1] and
         s.one('access','governance()') == number(candidate) and not s.one('access','pendingGovernance()') and
         all(s.one('access','keeperAuthorized(address)',number(k)) for k in (s.gov,keeper)) and
         s.one('access','guardians(address)',number(guardian)), 'Unexpected implicit revocation')
    s.reject('previous governor cannot cancel proceeds',propose(s.gov,address(1234)),'Unauthorized')
    # Demonstrate what still works, then return to the same parent projection.
    parent = deepcopy(s.state)
    s.step('remaining nominee can accept', accept)
    need(s.get('protocol_policy','salePolicy()') == [before[0],number(payee),0,before[3]+2], 'Payee rights')
    s.state = parent
    s.step('successor cancels proceeds',propose(candidate,'0x'+'0'*40))
    s.reject('withdrawn nominee cannot accept',accept,'Unauthorized')
    for actor, method in ((s.gov,'setKeeper'), (keeper,'setKeeper'), (guardian,'setGuardian')):
        s.step('successor revoke '+method, s.tx(candidate,'access',method+'(address,bool)',number(actor),0))
    need(s.get('protocol_policy','salePolicy()') == [*before[:2],0,before[3]+2] and
         not any(s.one('access','keeperAuthorized(address)',number(k)) for k in (s.gov,keeper)) and
         not s.one('access','guardians(address)',number(guardian)), 'Explicit removal failed')
    s.results['rotation'] = dict(governance_changed=True, keeper_and_guardian_survive=True,
        payee_nomination_survives=True, independent_accept_and_cancel_branches=True, grants_removed=True)


if __name__ == '__main__':
    proof, surface = inventory(Path(sys.argv.pop()).resolve(strict=True))
    with run() as scenario:
        scenario.results['release'] = proof['release']
        examine(scenario, surface)
