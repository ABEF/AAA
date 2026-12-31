"""Independent loopback decoder for the three exact Entry reader calls."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from zzz_ops.abi import keccak256

CONFIG = 'abbf206d0e72b96830d94f3315a217c872916307e0464415d68052535565a25a'
PHYSICAL = '9ba258f7d4d32e281c0296bd5728be905b795c9e4d31bef7fd405b55ea30f5e3'
SEALED = '5ecacde904475a74690d167e0ce1d83237a89dd390922cb101bd8d2a7e0d107a'


def check(ok):
    if not ok:
        raise ValueError('Entry proof fixture mismatch')


def word(n):
    return n.to_bytes(32, 'big')


@lru_cache(maxsize=2)
def program(name):
    path = Path(__file__).resolve().parent
    root = path.parent if path.name == 'lab' else path.parents[1]
    raw = (root/'frontend_api'/'read_batch'/('Wallet'+name+'Batch.json')).read_bytes()
    code = json.loads(raw)['creation_bytecode']
    digest = sha256(bytes.fromhex(code[2:])).hexdigest()
    check(digest == {'Entry':'932fd01d00dbac6737f7128e234a9928c295c5e4b41c130e081b8c540ed18298',
                     'Binding':'7f89fc361de8d59485fae77efbd7be06eb3b72121808b830994661941ce76be8'}[name])
    return code


def decode(tx):
    data = tx['data']
    check(tx == {'data':data, 'gas':hex(24000000), 'value':'0x0', 'from':'0x'+'0'*40})
    name = 'Entry' if data.startswith(program('Entry')) else 'Binding'
    code = program(name)
    check(data.startswith(code))
    args = bytes.fromhex(data[len(code):])
    number = lambda idx: int.from_bytes(args[idx*32:idx*32+32], 'big')
    if name == 'Entry':
        start, n = 3, number(2)
        check(n in (10,19) and number(0)==64 and number(1)==(n+3)*32)
        count, digest = (71, PHYSICAL) if n==10 else (125, CONFIG)
    else:
        start, n, count, digest = 0, 23, 105, SEALED
        check(number(23)==768)
    ids = tuple(number(i) for i in range(start, start+n))
    check(len(set(ids))==n and min(ids)>0 and max(ids)<2**160)
    offset = 96+32*n if name=='Entry' else 768
    size = int.from_bytes(args[offset:offset+32], 'big')
    plan = args[offset+32:offset+32+size]
    check(keccak256(plan).hex()==digest and len(plan)==size and args[offset+32+size:]==bytes(-size%32))
    pos, rows = 0, []
    for i in range(count):
        end = pos + (37 if name=='Binding' and i>=95 else 5)
        rows.append(dict(to=f'0x{ids[plan[pos]]:040x}', data='0x'+plan[pos+1:end].hex()))
        pos = end
    check(pos==size)
    header = keccak256(f'PoPL.Wallet{name}Batch.v1'.encode())+word(31337)+keccak256(args)+word(count)
    return rows, '0x'+header.hex()


def simulate(source, params):
    tx, block = params
    rows, header = decode(tx)
    parts = [source.call('eth_call', [row,block]) for row in rows]
    check(all(part.startswith('0x') and len(part)==66 for part in parts))
    return header+''.join(part[2:] for part in parts)


def expand(rows):
    out, counts = [], []
    for method, params, value in rows:
        if method != 'eth_call' or 'to' in params[0]:
            out.append((method,params,value))
            continue
        getters, prefix = decode(params[0])
        check(value.startswith(prefix) and len(value)==len(prefix)+64*len(getters))
        counts.append(len(getters))
        words = value[len(prefix):]
        for i, getter in enumerate(getters):
            out.append((method, [getter,params[1]], '0x'+words[64*i:64*i+64]))
    check(counts == [105,125,71])
    return out
