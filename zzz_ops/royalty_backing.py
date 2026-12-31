"""Bounded review of V12 royalty backing. No claims, syncs or allocation calls.

A page reads one canonical block. A summary requires contiguous coverage of
the reviewed registry and the optional list of known, unadmitted tokens.
Amounts are always separate raw units. Never turn a failed read into zero.
"""
from time import time

from zzz_ops import operator_review as docs, production_observer as chain
from zzz_ops.abi import address, keccak256
from zzz_ops.errors import RpcError, WorkLimit
from zzz_ops.rpc import WrongChain
from zzz_ops.work_budget import Budget, request_scope

ZERO = chain.ZERO
PAGE = 10
WATCH = 8
BOOK = ('liabilities', 'orphaned', 'openingPool', 'accounted')
COHORT = ('eligibleCount', 'eligibleWeight', 'effectiveEligibleCount', 'allocationCursor')
NFT = '0x'+keccak256(b'ZZZNFT').hex()


def template():
    return dict(schema=1, chain_id=None, genesis_hash=None, minimum_confirmations=None,
                observed_block=dict(number=None, hash=None),
                contracts={k: dict(address=None, runtime_hash=None) for k in ('access', 'nft', 'royalties')},
                admitted_erc20=[], watch_erc20=[])


def check(valid, stage):
    if not valid:
        raise ValueError('Royalty review: '+stage)


def checksum(value):
    return docs.digest(docs.canonical(value))


def integer(value, low=0, high=2**256-1):
    check(type(value) is int and low <= value <= high, 'integer')
    return value


def pins(cfg):
    def shape(obj, model):
        check(type(obj) is dict and obj.keys() == model.keys(), 'config fields')
        for k, v in model.items():
            if isinstance(v, dict):
                shape(obj[k], v)
    shape(cfg, template())
    integer(cfg['schema'], 1, 1)
    integer(cfg['chain_id'], 1, 2**64-1)
    integer(cfg['minimum_confirmations'], 1, 1024)
    integer(cfg['observed_block']['number'], 1, 2**64-1)
    chain._hash(cfg['genesis_hash'])
    chain._hash(cfg['observed_block']['hash'])
    targets = {}
    for key, entry in cfg['contracts'].items():
        targets[key] = address(entry['address'])
        chain._hash(entry['runtime_hash'])
    used = set(targets.values())
    check(len(used) == 3, 'overlapping targets')
    assets = [(ZERO, None)]
    for key, limit in (('admitted_erc20', 64), ('watch_erc20', WATCH)):
        entries = cfg[key]
        check(type(entries) is list and len(entries) <= limit, 'currency list')
        for entry in entries:
            shape(entry, dict(address=None, runtime_hash=None))
            asset = address(entry['address'])
            check(asset not in used, 'duplicate currency')
            used.add(asset)
            assets.append((asset, chain._hash(entry['runtime_hash'])))
    return targets, assets


class Reader(chain.Observer):
    def uint(self, who, signature, *args):
        return int(self.read(who, signature, *args)[0], 16)

    def toggle(self, who, signature, *args):
        return chain._decode(self.read(who, signature, *args)[0], False)

    def binding(self, targets):
        a, n, r = (targets[k] for k in ('access','nft','royalties'))
        for key, who in targets.items():
            check(self.code(who) == chain._hash(self.chain['contracts'][key]['runtime_hash']), 'runtime pin')
        check(self.toggle(a,'isSealed()') and self.uint(a,'canonicalState()') == 0
              and self.uint(a,'bootstrap()') == 0 and self.uint(a,'module(bytes32)',NFT) == int(n,16)
              and self.uint(n,'access()') == self.uint(r,'canonicalController()') == int(a,16)
              and self.uint(n,'royaltyRewards()') == int(r,16) and self.uint(r,'nft()') == int(n,16),
              'sealed current collection')
        check(self.uint(n,'MINT_ARTWORK_PROFILE()') == 3 and self.uint(r,'ROYALTY_SETTLEMENT_VERSION()') == 4
              and self.uint(r,'ROYALTY_ALLOCATION_VERSION()') == self.uint(r,'ROYALTY_RECOVERY_VERSION()') == 2
              and self.uint(r,'ACTIVATION_WINDOW()') == 3600, 'V12 profile')
        # Fixed price probes the receiver and rounding, never a receipt.
        receiver, quote = self.read(n,'royaltyInfo(uint256,uint256)',0,19999,count=2)
        check(int(receiver,16) == int(r,16) and int(quote,16) == 999, 'royalty quote')
        snapshot = dict(block=self.start, chain_id=self.chain['chain_id'], ledger=r,
                        paused=self.toggle(a,'paused()'), preparing=self.toggle(a,'preparationActive()'),
                        lp_exit_started=self.toggle(a,'lpExitStarted()'),
                        minted=self.uint(n,'mintedCount()'), active=self.uint(r,'activationCount()'),
                        weight=self.uint(r,'totalWeight()'), capacity=self.uint(r,'assetCapacity()'),
                        admitted=self.uint(r,'assetCount()'), mint_end=self.uint(r,'mintEnd()'),
                        mint_revision=self.uint(r,'mintEndRevision()'), cutoff=self.uint(r,'royaltiesOpenAt()'),
                        opened=self.toggle(r,'royaltiesOpen()'))
        validate_snapshot(self.chain, snapshot)
        return snapshot

    def observe_asset(self, snapshot, index, asset, expected_code):
        ledger = snapshot['ledger']
        admitted = index < snapshot['admitted']
        check(self.toggle(ledger,'isAsset(address)',asset) == admitted, 'admission')
        result = dict(index=index, asset=asset, admitted=admitted)
        if admitted:
            check(self.uint(ledger,'assets(uint256)',index) == int(asset,16), 'registry order')
            for field in BOOK+COHORT:
                value = self.uint(ledger,field+'(address)',asset)
                result[field] = str(value) if field in BOOK else value
        # The external ERC20 can fail independently of the ledger. Chain,
        # anchor, ledger shape and budget failures must stop the whole page.
        stage = 'runtime'
        try:
            if asset == ZERO:
                observed = self.rpc.call('eth_getBalance',[ledger,self.block])
                balance = chain._quantity(observed)
            else:
                if self.code(asset) != expected_code:
                    return dict(result, error='runtime_changed')
                stage = 'balance'
                balance = self.uint(asset,'balanceOf(address)',ledger)
            result['balance'] = str(balance)
            if admitted and balance >= int(result['accounted']):
                stage = 'pending'
                result['pending'] = str(self.uint(ledger,'pending(address)',asset))
        except (WrongChain, WorkLimit):
            raise
        except (RpcError, ValueError):
            if asset == ZERO:
                raise
            result['error'] = stage+'_unavailable'
        return result


def validate_snapshot(cfg, s):
    block = s['block']
    stamp = integer(block['timestamp'], 0, 2**64-1)
    check(integer(block['number']) == cfg['observed_block']['number'] and
          block['hash'] == cfg['observed_block']['hash'].lower() and
          integer(s['chain_id']) == cfg['chain_id'] and s['ledger'] == address(cfg['contracts']['royalties']['address']),
          'anchor identity')
    for key in ('opened','paused','preparing','lp_exit_started'):
        check(type(s[key]) is bool, 'boolean')
    integer(s['admitted'], 1, integer(s['capacity'],16,64)+1)
    check(s['admitted'] == 1+len(cfg['admitted_erc20']), 'registry size')
    integer(s['active'], 0, integer(s['minted'],0,1000))
    integer(s['weight'], s['active'], 3*s['active'])
    end = integer(s['mint_end'],0,2**64-1)
    integer(s['mint_revision'],0,2**64-1)
    check(integer(s['cutoff']) == (end+3600 if end else 0)
          and s['opened'] == bool(end and stamp >= s['cutoff']), 'opening clock')


def raw(value):
    check(type(value) is str and 0 < len(value) <= 78 and value.isascii() and value.isdecimal()
          and str(int(value)) == value, 'canonical raw amount')
    return integer(int(value))


def diagnose(s, row):
    """Classify backing separately from eligibility. Never derive any NFT's share."""
    flags = []
    error = row.get('error')
    if 'error' in row:
        check(row['asset'] != ZERO and error in ('runtime_changed','runtime_unavailable',
                                                'balance_unavailable','pending_unavailable'), 'fault')
        flags.append(error)
    balance = raw(row['balance']) if 'balance' in row else None
    check((balance is None) == (error in ('runtime_changed','runtime_unavailable','balance_unavailable')),
          'balance availability')
    if not row['admitted']:
        check(not any(k in row for k in BOOK+COHORT+('pending',)) and error != 'pending_unavailable',
              'unadmitted currency')
        if balance:
            flags.append('unadmitted_balance')
        return dict(attention=flags)
    liability, orphan, opening, accounted = [raw(row[k]) for k in BOOK]
    check(liability+orphan+opening == accounted, 'ledger conservation')
    count, weight, effective, cursor = [integer(row[k]) for k in COHORT]
    waiting = s['active'] - count
    check(count <= effective <= s['active'] and count <= weight <= 3*count
          and waiting <= s['weight']-weight <= 3*waiting and cursor < max(weight,1)
          and (s['opened'] or effective == count), 'enrollment')
    if not s['mint_end']:
        flags.append('opening_unconfigured')
    if waiting:
        flags.append('enrollment_deferred')
    if opening and s['opened']:
        flags.append('opening_sync_due')
    if orphan:
        if (not s['opened'] or not s['active'] or s['paused'] or s['preparing'] or error
                or balance < accounted or raw(row['pending']) != balance-accounted):
            flags.append('unallocated_wait')
        else:
            flags.append('unallocated_review')
    if balance is None or balance < accounted:
        check('pending' not in row and error != 'pending_unavailable', 'missing backing')
        if balance is not None:
            flags.append('deficit')
            return dict(attention=flags, deficit=str(accounted-balance))
        return dict(attention=flags)
    if error:
        check('pending' not in row, 'unexpected pending')
        return dict(attention=flags)
    pending = raw(row['pending'])
    if pending != balance-accounted:
        flags.append('pending_mismatch')
    elif pending:
        flags.append('pending_sync' if s['opened'] else 'pending_opening')
    # Never present a hypothetical post-sync amount as available to governance.
    return dict(attention=flags)


def page(rpc, cfg, *, first=0, limit=PAGE):
    target, assets = pins(cfg)
    integer(first,0,len(assets)-1)
    integer(limit,1,PAGE)
    with request_scope(Budget(seconds=60, calls=256, posts=1024)):
        reader = Reader(rpc, cfg)
        reader.anchor()
        check(reader.start['timestamp'] <= reader.head['timestamp'] <= time()+60, 'chronology')
        snapshot = reader.binding(target)
        rows = []
        for index in range(first,min(first+limit,len(assets))):
            row = reader.observe_asset(snapshot,index,*assets[index])
            rows.append(dict(row, **diagnose(snapshot,row)))
        reader.finish()
    data = dict(schema=1, config_sha256=checksum(cfg), snapshot=snapshot, first=first,
                rows=rows, total=len(assets), release_approved=False)
    return dict(data, sha256=checksum(data))


def summarize(cfg, pages):
    _, assets = pins(cfg)
    check(type(pages) is list and 1 <= len(pages) <= len(assets), 'page count')
    identity = checksum(cfg)
    snapshot = pages[0]['snapshot']
    validate_snapshot(cfg,snapshot)
    rows = {}
    for part in pages:
        check(part['sha256'] == checksum({k:v for k,v in part.items() if k != 'sha256'})
              and integer(part['schema']) == 1 and part['config_sha256'] == identity
              and part['release_approved'] is False and integer(part['total']) == len(assets)
              and checksum(part['snapshot']) == checksum(snapshot), 'mixed pages')
        first = integer(part['first'],0,len(assets)-1)
        check(type(part['rows']) is list and 1 <= len(part['rows']) <= PAGE,'page size')
        for i,row in enumerate(part['rows'],first):
            check(i < len(assets) and i not in rows and integer(row['index']) == i
                  and row['asset'] == assets[i][0] and row['admitted'] is (i < snapshot['admitted']),
                  'duplicate or mismatched asset')
            expected = diagnose(snapshot,row)
            check(row['attention'] == expected['attention'] and row.get('deficit') == expected.get('deficit'),
                  'inconsistent findings')
            rows[i] = row
    check(len(rows) == len(assets), 'missing currencies')
    attention = [i for i in sorted(rows) if rows[i]['attention']]
    return dict(schema=1, config_sha256=identity, snapshot=snapshot, rows=[rows[i] for i in sorted(rows)],
                attention_indices=attention, page_sha256=[p['sha256'] for p in pages],
                unlisted_token_discovery=False, release_approved=False)
