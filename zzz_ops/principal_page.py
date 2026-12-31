"""Fixed program for one Ready inventory page. Only executes via pinned eth_call."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from zzz_ops.abi import address, keccak256
from zzz_ops.management_base import ManagementBlocked, ManagementReader

SOURCE = '79a6ee75876b97316a68d822590c4fe21b69a1e5e9ef7726d9e103bcb8d515f4'
ARTIFACT = 'cc8c4c537b56afeb38b7b2efd3210e065399db274a402ae5f30fa9e837d624da'
CREATION = '98c0b16b0d6763c766cbbb20ef3bc17423b61e24dcf59c5099102c9639c2ccea'
MAGIC = keccak256(b'PoPL.PrincipalInventory.v1')
GETTERS = (
    ('nft', 'tokenAtOrdinal(uint256)', 1), ('nft', 'mintOrdinalOf(uint256)', 1),
    ('nft', 'ownerOf(uint256)', 1), ('vault', 'sharesOf(uint256)', 1),
    ('vault', 'nftBucket(uint256)', 1), ('vault', 'nftStatus(uint256)', 1),
    ('principal_exit', 'principalOf(uint256)', 4), ('principal_exit', 'claimablePrincipal(uint256)', 2),
)


def require(ok):
    if not ok:
        raise ManagementBlocked('invalid_principal_page', 'Missing, changed or malformed principal read proof')


@lru_cache(maxsize=1)
def program():
    path = Path(__file__).resolve().parents[1]/'frontend_api/read_batch/WalletPrincipalBatch'
    for suffix, pin in (('.sol', SOURCE), ('.json', ARTIFACT)):
        with path.with_suffix(suffix).open('rb') as f:
            raw = f.read(65537)
        require(len(raw) <= 65536 and hashlib.sha256(raw).hexdigest() == pin)
    item = json.loads(raw)
    code = bytes.fromhex(item['creation_bytecode'][2:])
    require(item['compiler'] == '0.8.26+commit.8a97fa7a' and item['source_sha256'] == SOURCE and
            item['kind'] == 'constructor_only_static_wallet_principal_tool' and
            item['deployment_authorized'] is False and
            item['creation_sha256'] == CREATION == hashlib.sha256(code).hexdigest())
    return code


def parse(raw, arguments, count, chain):
    require(type(raw) is str and len(raw) == 2 + 64*(4 + 12*count)
            and re.fullmatch('0x[0-9a-fA-F]+', raw))
    words = [raw[i:i+64].lower() for i in range(2,len(raw),64)]
    require(words[:4] == [MAGIC.hex(), f'{chain:064x}', keccak256(arguments).hex(), f'{count:064x}'])
    return words[4:]


class PrincipalPage(ManagementReader):
    """Serve the same decoder from the exact getter sequence once, without fallback."""

    def __init__(self, reader, header, first, count):
        self.p = reader.p
        require(type(count) is int and type(first) is int and 1 <= count <= 32 and
                1 <= first <= 1001-count and self.p.chain == 4663 and
                reader.block == {'blockHash': header['hash'], 'requireCanonical': True})
        targets = [reader.targets[role] for role in ('nft', 'vault', 'principal_exit')]
        require(len(set(targets)) == 3 and all(address(t) == t and int(t,16) for t in targets))
        args = b''.join(i.to_bytes(32,'big') for i in
                        [*(int(t,16) for t in targets), first, count, header['number']])
        call = {'data':'0x'+(program()+args).hex(), 'gas':hex(24_000_000)}
        raw = self.p.rpc.call('eth_call', [call, reader.block])
        words = parse(raw, args, count, self.p.chain)
        self.rows = []
        offset = 0
        for ordinal in range(first, first+count):
            token = int(words[offset],16)
            for i, (role, method, width) in enumerate(GETTERS):
                self.rows.append((role, method, token if i else ordinal, words[offset:offset+width]))
                offset += width
        self.rows.reverse()

    def read(self, role, method, *args, count=1):
        require(bool(self.rows))
        target, getter, key, values = self.rows.pop()
        require((role, method, args, count) == (target, getter, (key,), len(values)))
        return values

    def finish(self):
        require(not self.rows)
