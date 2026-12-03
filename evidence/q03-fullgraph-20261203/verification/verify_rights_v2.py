"""Bounded snapshot proof of all NFT claimable rights; no holder payout claim.

Called only by the isolated fixture runner with its PID-owned transport. The two
constructor-return probes use STATICCALL, never deployment or stored financial
caches. Saved raw matrices stay private; sanitized rows/digests are evidence.
"""
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SOURCE_SHA = '16037a2d968a3a890fde229c996b003cdae0b6e2c87b5c39d5b89cce43d9f829'
COMPILED_SHA = '32030767828522c051bef853b45dd81e5e7b82c0683643a68a4f1cbf5f5e0625'
CAP = 24_000_000
ZERO = '0x' + '0' * 40
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def word(number):
    number = int(number, 16) if isinstance(number, str) and number.startswith('0x') else int(number)
    need(0 <= number < 2**256, 'uint256 input')
    return number.to_bytes(32, 'big')


def words(value):
    need(isinstance(value, str) and re.fullmatch(r'0x(?:[0-9a-fA-F]{64})*', value) is not None, 'canonical word output')
    return [int(value[i:i+64], 16) for i in range(2, len(value), 64)]


def weight(ordinal):
    return 1 if ordinal <= 599 or ordinal == 1000 else 2 if ordinal <= 899 else 3


def initial_model(amount, cursor):
    """Independent individual-ticket walk, not production bitmap/tree code."""
    need(type(amount) is int and amount >= 0 and type(cursor) is int and 0 <= cursor < 1499, 'opening model inputs')
    tickets, entitlement, at = {}, {i: 0 for i in range(1, 1001)}, 1
    unit_owners = []
    for ordinal in range(999, 0, -1):
        tickets[ordinal] = at
        unit_owners.extend([ordinal] * weight(ordinal))
        at += weight(ordinal)
    need(at == 1500 and len(unit_owners) == 1499, 'fixed quota/ticket domain')
    tickets[1000] = 1500
    whole, remaining = divmod(amount, 1499)
    for ordinal in unit_owners:
        entitlement[ordinal] += whole
    for offset in range(remaining):
        entitlement[unit_owners[(cursor+offset) % 1499]] += 1
    need(sum(entitlement.values()) == amount and entitlement[1000] == 0, 'old-cohort-only unit conservation')
    return tickets, entitlement


def collect(fixture, compiler_output, *, incumbent, entrant, expected_shares,
            receipt_units=2996, initial_cursor=0):
    """All1000×65 royalty views plus all1000 ETH/ZZZ LP views at one hash.

    expected_shares is supplied from actual independently checked Entry receipts
    and pre-operation captures, including the target's net-NAV issuance. It must
    not be populated from these post-operation reads just to satisfy this proof.
    """
    source = (HERE / 'RightsProbe.sol').read_bytes()
    need(sha(source) == SOURCE_SHA, 'probe source pin')
    raw_compiled = Path(compiler_output).read_bytes()
    need(sha(raw_compiled) == COMPILED_SHA, 'probe compiler output pin')
    compiled = json.loads(raw_compiled)['contracts']['RightsProbe.sol']
    creations = {name: bytes.fromhex(compiled[name]['evm']['bytecode']['object'])
                 for name in ('Q03RoyaltyRightsProbe', 'Q03LPRightsProbe')}
    need(set(expected_shares) == set(range(1, 1001)), 'all1000 independent expected shares')
    need(all(type(v) is int and v > 0 for v in expected_shares.values()), 'all1000 activated shares')
    c, rpc = fixture.contracts, fixture.rpc
    anchor = rpc.call('eth_getBlockByNumber', ['latest', False])
    height = anchor['number']
    start_count = len(fixture.node.records)
    # Explicit read context: zero is the test currency's disabled fault-reader
    # sentinel, not an actual contributing EOA. Keep every monetary check.
    root = HERE.parents[2]
    need(sha((root/'zzz_ops/abi.py').read_bytes()) == 'c4c755f1a9bf8db70b1ecb81e2b4e6765581961289f6f550502983e375293d91', 'read ABI source pin')
    from zzz_ops.abi import keccak256
    need(re.fullmatch(r'0x[0-9a-f]{40}', incumbent) is not None and int(incumbent,16) != 0, 'nonzero actual read caller')
    def read(role, signature, *args):
        target = c.get(role, role)
        payload = '0x' + (keccak256(signature.encode())[:4] + b''.join(word(v) for v in args)).hex()
        return words(rpc.call('eth_call', [{'from': incumbent, 'to': target, 'data': payload}, height]))
    need(read('nft', 'mintedCount()') == [1000] and read('royalties', 'activationCount()') == [1000]
         and read('royalties', 'totalWeight()') == [1500] and read('membership', 'totalEligible()') == [1000], 'all1000 actual active/weight')
    need(read('royalties', 'assetCount()') == [65] and read('royalties', 'assetCapacity()') == [64], 'actual65 reviewed assets')
    opening = read('royalties', 'royaltiesOpenAt()')[0]
    need(opening == fixture.sale_end+3600 and int(anchor['timestamp'],16) >= opening
         and read('royalties', 'royaltiesOpen()') == [1], 'actual one-hour opening boundary')
    assets = ['0x' + f'{read("royalties", "assets(uint256)", i)[0]:040x}' for i in range(65)]
    need(assets[0] == ZERO and len(set(assets)) == 65, 'ETH plus64 distinct actual currencies')
    need(len(fixture.ids) == 1000 and len(set(fixture.ids)) == 1000, 'all1000 genuine minted IDs')
    tickets, entitlement = initial_model(receipt_units, initial_cursor)

    def probe(name, arguments):
        payload = '0x' + (creations[name] + arguments).hex()
        # Constructor-only eth_call returns the matrix; no send/deploy or nonce.
        return words(rpc.call('eth_call', [{'from': incumbent, 'data': payload, 'gas': hex(CAP)}, height]))

    royalty_rows = []
    for first in range(1, 1001, 4):
        count = min(4, 1001-first)
        arguments = b''.join(word(x) for x in (c['nft'], c['royalties'], first, count, 160, 65, *assets))
        result = probe('Q03RoyaltyRightsProbe', arguments)
        need(len(result) == 4 + count + count*65 and result[:3] == [64, (3+count)*32, count], 'exact royalty matrix ABI')
        ids = result[3:3+count]
        need(result[3+count] == count*65, 'exact royalty matrix length')
        amounts = result[4+count:]
        need(ids == fixture.ids[first-1:first-1+count], 'actual ordinal IDs match minted capture')
        for i, identifier in enumerate(ids):
            ordinal = first+i
            row = amounts[i*65:(i+1)*65]
            need(row == [entitlement[ordinal]]*65, 'each actual NFT/currency exact old-cohort share')
            royalty_rows.append([ordinal, identifier, *row])

    lp_rows = []
    bucket = fixture.bucket
    for first in range(1, 1001, 16):
        count = min(16, 1001-first)
        arguments = b''.join(word(x) for x in (c['nft'], c['vault'], c['membership'], c['rewards'], c['royalties'], c['zzz'], first, count))
        result = probe('Q03LPRightsProbe', arguments)
        need(len(result) == 2 + count*10 and result[:2] == [32, count*10], 'exact LP matrix ABI')
        for i in range(count):
            ordinal = first+i
            row = result[2+i*10:2+(i+1)*10]
            owner = entrant if ordinal == 1000 else incumbent
            need(row[:8] == [ordinal, fixture.ids[ordinal-1], int(owner,16), bucket,
                             expected_shares[ordinal], 1, weight(ordinal), tickets[ordinal]], 'each actual owner/share/membership/rarity/ticket')
            lp_rows.append(row)
    need(sum(row[4] for row in lp_rows) == read('vault', 'bucketTotalShares(uint256)', bucket)[0], 'all1000 shares exhaust supply')
    lp_books = []
    for index, asset in enumerate((ZERO, c['zzz'])):
        claims = sum(row[8+index] for row in lp_rows)
        liabilities = read('rewards', 'liabilities(address)', asset)[0]
        orphaned = read('rewards', 'orphaned(address)', asset)[0]
        balance = int(rpc.call('eth_getBalance', [c['rewards'], height]),16) if asset == ZERO else read(asset, 'balanceOf(address)', c['rewards'])[0]
        need(claims == liabilities and balance == liabilities+orphaned, 'all1000 exact LP claims/backing conservation')
        lp_books.append({'asset': asset, 'claimable_sum': claims, 'liabilities': liabilities, 'orphaned': orphaned, 'actual_balance': balance})
    royalty_books = []
    for index, asset in enumerate(assets):
        total = sum(row[2+index] for row in royalty_rows)
        need(total == receipt_units, 'all1000 exact royalty unit total')
        expected = {'liabilities(address)': receipt_units, 'accounted(address)': receipt_units,
                    'openingPool(address)': 0, 'orphaned(address)': 0,
                    'pending(address)': 0, 'allocationCursor(address)': (initial_cursor+receipt_units)%1499,
                    'eligibleCount(address)': 1000, 'eligibleWeight(address)': 1500}
        actual = {signature: read('royalties', signature, asset)[0] for signature in expected}
        need(actual == expected, 'all65 royalty liabilities/cohort/backing classes')
        balance = int(rpc.call('eth_getBalance', [c['royalties'], height]),16) if asset == ZERO else read(asset, 'balanceOf(address)', c['royalties'])[0]
        need(balance == receipt_units, 'actual royalty currency backs every unit')
        royalty_books.append({'asset': asset, 'claimable_sum': total, 'actual_balance': balance, **actual})
    final = rpc.call('eth_getBlockByNumber', ['latest', False])
    need(all(final[key] == anchor[key] for key in ('number', 'hash', 'timestamp', 'stateRoot')), 'fixed snapshot changed')
    need((HERE/'RightsProbe.sol').read_bytes() == source, 'probe source changed')
    digest = lambda value: sha(json.dumps(value, separators=(',',':'), sort_keys=True).encode())
    return {'summary': {'schema': 1, 'pass': True, 'anchor': {key: anchor[key] for key in ('number','hash','timestamp','stateRoot')},
        'NFTs': 1000, 'royalty_currencies': 65, 'actual_royalty_claimable_views': 65000,
        'actual_LP_claimable_views': 2000, 'royalty_probe_calls': 250, 'LP_probe_calls': 63,
        'RPC_records': len(fixture.node.records)-start_count, 'read_only_outer_gas_cap': CAP,
        'all_original_owner_share_weight_ticket_checks': True, 'all_whole_unit_liabilities_and_backing_checks': True,
        'royalty_individual_entitlements_independently_modeled': True,
        'LP_individual_fee_allocations_independently_recomputed': False,
        'LP_scope': 'Each actual LP claim observed; all1000 summed against actual liabilities/backing. Unchanged allocator component proofs remain separate.',
        'royalty_rows_sha256': digest(royalty_rows), 'LP_rows_sha256': digest(lp_rows),
        'normal_claim_transactions': 0, 'holder_payouts_proved': False, 'deployed_probe_instances': 0,
        'cross_request_financial_cache': False, 'public_transactions': 0},
        'royalty_rows': royalty_rows, 'LP_rows': lp_rows, 'royalty_books': royalty_books, 'LP_books': lp_books,
        'assets': assets}
