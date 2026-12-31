"""Read-only loopback V12 wallet journey. No proxy trust, signer or real provider.

Each simultaneous browser uses its own loopback source, one request in flight,
one canonical anchor and a fresh independent raw comparison before expiry.
Only bounded timings, digests and sanitized failure labels leave the client.
"""
import concurrent.futures
import hashlib
import http.client
import json
import re
import threading
import time


TIP = 99
LP_USD = 2500 * 10**18
ORDER_HASH = '0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646'
ZERO = '0x' + '00' * 20
MAX_BODY = 1024 * 1024


class Refused(Exception):
    """The message is always a local diagnostic, never supplied response data."""


def require(condition, label):
    if not condition:
        raise Refused(label)


def fields(source, label, **wanted):
    require(type(source) is dict, label + '.object')
    for key, value in wanted.items():
        require(key in source and type(source[key]) is type(value) and source[key] == value,
                label + '.' + key)


def digest(tokens):
    return hashlib.sha256(','.join(tokens).encode('ascii')).hexdigest()


def unique(rows):
    obj = dict(rows)
    require(len(obj) == len(rows), 'duplicate_json_field')
    return obj


def reject_float(_):
    raise Refused('non_integer_json_number')


class Journey:
    def __init__(self, port, lab, wallet, index, seconds, start, barrier):
        self.port, self.lab, self.wallet = port, lab, wallet
        self.peer = '127.0.0.' + str(2 + index)
        self.barrier, self.start, self.seconds = barrier, start, seconds
        self.attempts = []
        self.proofs = 0
        self.stage = 'initial'
        self.tokens = 11.
        self.last = start
        self.commitment = hashlib.sha256()
        self.report = dict(ok=False, client=index, requests=self.attempts)

    def remaining(self):
        left = min(self.seconds - (time.monotonic() - self.start),
                   120 - (time.time() - self.stamp))
        require(left > 0, 'deadline')
        return left

    def wait(self, delay):
        if delay > 0:
            require(delay < self.remaining(), 'deadline_wait')
            time.sleep(delay)

    def get(self, stage, path):
        self.stage = stage
        for attempt in range(3):
            # Leave one admission token unused. A 429/503 can be retried only
            # with a bounded Retry-After, never at another block or at latest.
            now = time.monotonic()
            self.tokens = min(11., self.tokens + now - self.last)
            self.last = now
            self.wait(1 - self.tokens)
            self.tokens -= 1
            begin = time.monotonic()
            response = dict(stage=stage)
            self.attempts.append(response)
            conn = http.client.HTTPConnection('127.0.0.1', self.port,
                source_address=(self.peer, 0), timeout=min(32., self.remaining()))
            try:
                conn.request('GET', path, headers={'Connection': 'close'})
                raw = conn.getresponse()
                response['status'] = raw.status
                size = raw.getheader('Content-Length', '')
                require(size.isdecimal() and len(size) <= 7 and 0 < int(size) <= MAX_BODY,
                        'content_length')
                require(raw.getheader('Transfer-Encoding') is None, 'chunking')
                body = raw.read(MAX_BODY + 1)
                require(len(body) == int(size), 'body_length')
                response['bytes'] = len(body)
                if raw.status in (429, 503) and attempt < 2:
                    retry = raw.getheader('Retry-After', '')
                    if retry in ('1', '2'):
                        response['retry_seconds'] = int(retry)
                        self.wait(int(retry))
                        continue
                require(raw.status == 200, 'http_status')
                require(raw.getheader('Cache-Control') == 'no-store' and
                        raw.getheader('Content-Type', '').split(';')[0] == 'application/json',
                        'response_headers')
                result = json.loads(body.decode('utf-8'), object_pairs_hook=unique,
                                    parse_constant=reject_float, parse_float=reject_float)
                self.commitment.update(hashlib.sha256(body).digest())
                self.remaining()
                return result
            finally:
                conn.close()
                response['seconds'] = round(time.monotonic() - begin, 4)

    def canonical(self, row, *, card_earnings=False):
        fields(row, 'snapshot', chain_id=self.lab.config['chain_id'])
        anchor = row['provenance']
        fields(anchor, 'provenance', block_number=TIP, block_hash=self.block,
               block_timestamp=self.stamp, configuration_sha256=self.identity,
               canonical_schema=12, mint_integration_version=3, protocol_policy_version=2,
               mint_artwork_profile=3, artwork_order_hash=ORDER_HASH,
               confirmations=self.lab.config['confirmations'], finality='confirmation_depth_only')
        require(type(anchor['observed_head']) is int and
                anchor['observed_head'] >= TIP + anchor['confirmations'] - 1, 'confirmations')
        if not card_earnings:
            fields(anchor, 'provenance', accounting_version=7, protocol_finalized=False,
                   eip1898_require_canonical=True)
        require(row['lifecycle'] == self.life, 'lifecycle_changed')
        self.remaining()

    def inventory(self, row):
        self.canonical(row)
        fields(row, 'inventory', wallet=self.wallet, count=len(self.ids), token_ids=self.ids,
               inventory_sha256=self.inventory_hash, nft_contract=self.lab.c['nft'])
        if row.get('kind') in ('fixed_block_complete_wallet_summary','fixed_block_wallet_earnings_page'):
            fields(row['history'], 'history', available=True, through_block=TIP,
                   block_hash=self.block, minted_count=1000)

    def descriptor(self, row):
        expected = self.descriptors[row['asset']]
        fields(row, 'descriptor', asset=expected['address'], symbol=expected['symbol'],
               decimals=expected['decimals'])

    def earnings(self, row, selected, count, weight, *, card=False):
        self.canonical(row, card_earnings=card)
        fields(row, 'earnings', available=True, lp_allocation_version=1,
               scope='nft' if card else 'wallet', claims_and_conversions_are_income=False,
               unprocessed_revenue_included=False)
        fields(row['window'], 'window', after_timestamp_exclusive=self.stamp-86400,
               through_timestamp_inclusive=self.stamp)
        for period, individual, collective, royalty in [('all_time',64,8,16), ('last_24h',48,6,9)]:
            entries = row[period]
            require([item['asset'] for item in entries] == selected, period+'.assets')
            for item in entries:
                asset = item['asset']
                self.descriptor(item)
                lp = count if asset in self.pair else 0
                holders = weight if asset in self.royalties else 0
                expected = dict(lp_individual=individual*lp, lp_collective=collective*lp,
                                royalties=royalty*holders)
                fields(item, period, **{k+'_raw': str(v) for k,v in expected.items()})
                fields(item['current_price'], period+'.price', available=False, usd_per_token_18=None)
                fields(item['usd_at_current_price_18'], period+'.mark',
                       **{k: None if v else '0' for k,v in expected.items()})

    def wallet_view(self):
        prefix = '/v1/wallets/' + self.wallet
        row = self.get('summary', f'{prefix}/summary-all/{TIP}')
        self.inventory(row)
        fields(row, 'summary', kind='fixed_block_complete_wallet_summary', available=True,
               complete=True, verified_count=len(self.ids))
        fields(row['summary'], 'amounts', lp_usd_18=str(LP_USD*len(self.ids)),
               claimable_eth_wei=str(72*len(self.ids) + 16*self.weight))
        self.report.update(summary=row['summary'], count=len(self.ids), inventory_sha256=self.inventory_hash)
        for offset in range(0,66,4):
            row = self.get(f'aggregate_{offset}', f'{prefix}/aggregate/{TIP}/{offset}')
            fields(row, 'aggregate', kind='fixed_block_wallet_earnings_page', available=True,
                   complete=True, verified_count=len(self.ids), earnings_error=None)
            selected = self.assets[offset:offset+4]
            for part in (row, row['earnings']):
                self.inventory(part)
                fields(part, 'page', asset_offset=offset, asset_chunk_size=4, asset_ids=self.assets,
                       asset_count=66, selected_asset_ids=selected, asset_inventory_sha256=self.asset_hash,
                       next_asset_offset=offset+4 if offset+4 < 66 else None)
            self.earnings(row['earnings'], selected, len(self.ids), self.weight)
        self.report.update(descriptors=66, pages=17, history_seconds=86400)

    def card(self, index, identifier):
        wallet = self.wallet
        weight = self.lab.history.weights[identifier]
        suffix = f'/at/{TIP}/{self.block}'
        path = f'/v1/nfts/{identifier}'
        item = self.get(f'card_{index}', path+('/card' if self.paired else '')+suffix)
        self.canonical(item)
        fields(item, 'nft', owner=wallet, token_id=str(identifier),
               mint_ordinal=self.ordinals[identifier], traits_ready=True)
        fields(item['traits'], 'traits', rarity=('Commun','Rare','Legendary')[weight-1])
        fields(item['contracts'], 'contracts', nft=self.lab.c['nft'])
        position = item['position']
        fields(position, 'position', bucket_id='7', shares_raw='1000',
               activated=True, royalty_weight=weight, principal_redeemable=False)
        fields(position['current_lp_value'], 'lp', available=True, raw=str(LP_USD), decimals=18, unit='USD')
        custody = position['local_custody']
        fields(custody, 'custody', share_numerator_raw='1000', share_denominator_raw='1000000')
        portfolio = custody['portfolio']
        fields(portfolio, 'portfolio', main_lp_token_id='123', secondary_lp_token_id='124')
        require(sorted(x['lp_token_id'] for x in portfolio['physical_legs']) == ['123','124'], 'legs')
        for category, expected, amount in (('lp',self.pair,72),('royalties',self.royalties,16*weight)):
            rows = item['claimable'][category]
            require(sorted(x['asset'] for x in rows) == sorted(expected), category+'.currencies')
            for one in rows:
                self.descriptor(one)
                fields(one, category, available=True, asset_verified=True, raw=str(amount))
        fields(item['royalty_reporting'], 'royalties', available=True, balances_complete=True)
        previous = item['previously_claimed']
        fields(previous, 'claimed', available=True)
        require([x['asset'] for x in previous['assets']] == self.assets, 'paid_inventory')
        for row in previous['assets']:
            self.descriptor(row)
            fields(row, 'paid', lp_raw='0', royalties_raw='0', total_raw='0')
        earned = item['card_earnings'] if self.paired else self.get(f'card_earnings_{index}', path+'/earnings'+suffix)
        fields(earned, 'card', owner=wallet, token_id=str(identifier))
        self.earnings(earned, self.assets, 1, weight, card=True)

    def verify_raw(self):
        # Independent plain getter bytes. Never reuse Projection's helper,
        # parser, amount calculation or a previously received API response.
        pinned = dict(blockHash=self.block, requireCanonical=True)
        rpc = self.lab.rpc
        def read(role, selector, args, expected):
            self.remaining()
            data = '0x'+selector+''.join(f'{v:064x}' for v in args)
            value = rpc.call('eth_call', [dict(to=self.lab.c[role], data=data), pinned])
            require(value == '0x'+''.join(f'{v:064x}' for v in expected), 'raw_'+role+'_'+selector)
            self.proofs += 1
        self.stage = 'raw_inventory'
        read('nft', 'cf721b15', (), (1000,))
        read('nft', '70a08231', (int(self.wallet,16),), (len(self.ids),))
        for index, identifier in enumerate(self.cards):
            self.stage = f'raw_card_{index}'
            w = self.lab.history.weights[identifier]
            read('nft','aa439cf7',(identifier,),(self.ordinals[identifier],))
            read('nft','6352211e',(identifier,),(int(self.wallet,16),))
            read('nft','4ccc76d9',(identifier,),(1,LP_USD))
            read('vault','878ecfec',(identifier,),(1000,))
            read('vault','375017cb',(identifier,),(7,))
            read('royalties','0767d178',(identifier,),(w,))
            for asset in self.pair:
                read('rewards','e539ae5b',(identifier,int(asset,16)),(64,8))
                read('rewards','a0c7f71c',(identifier,int(asset,16)),(72,))
            for asset in self.royalties:
                read('royalties','a0c7f71c',(identifier,int(asset,16)),(16*w,))
        self.stage = 'final_canonical'
        chain = rpc.call('eth_chainId', [])
        require(chain in (31337,'0x7a69'), 'chain_id')
        head = int(rpc.call('eth_blockNumber', []),16)
        require(head >= TIP+self.lab.config['confirmations']-1, 'depth')
        block = rpc.call('eth_getBlockByNumber', [hex(TIP),False])
        fields(block, 'final', number=hex(TIP), hash=self.block, timestamp=hex(self.stamp))
        self.report.update(block_number=TIP, block_hash=self.block, configuration_sha256=self.identity,
                           final_head=head, cards=len(self.cards), age_seconds=round(time.time()-self.stamp,6))
        self.remaining()

    def journey(self):
        self.stamp = self.lab.history.timestamp(TIP)
        self.block = self.lab.history.hash(TIP)
        history = self.lab.history
        self.ordinals = {n:i for i,n in enumerate(history.ids,1)}
        ids = sorted(n for n,owner in self.lab.owners.items() if owner == self.wallet)
        self.cards = ids[:8]
        self.ids = list(map(str,ids))
        self.inventory_hash = digest(self.ids)
        self.weight = sum(history.weights[n] for n in ids)
        self.pair, self.royalties = tuple(history.pair), tuple(history.royalties)
        self.assets = sorted(set(self.pair).union(self.royalties))
        self.asset_hash = digest(self.assets)
        require(len(self.ordinals)==len(self.lab.owners)==1000 and len(self.ids) in (250,1000)
                and len(self.cards)==8 and set(self.lab.owners)==set(self.ordinals)
                and all(history.weights[i] in (1,2,3) for i in ids), 'fixture_population')
        require(len(self.pair)==2 and len(self.royalties)==65 and len(self.assets)==66 and
                self.pair[0]==self.royalties[0]==ZERO, 'fixture_assets')
        config = {k:v for k,v in self.lab.config.items() if k!='rpc_urls'}
        self.descriptors = {item['address']:item for item in config['assets']}
        require(len(config['assets'])==66 and sorted(self.descriptors)==self.assets,
                'fixture_descriptors')
        self.identity = hashlib.sha256(json.dumps(config,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        require(config['chain_id']==31337 and time.time() >= self.stamp, 'fixture_identity')
        self.barrier.wait(timeout=min(5.,self.remaining()))
        protocol = self.get('protocol','/v1/protocol')
        self.life = protocol['lifecycle']
        self.paired = 'fixed_block_card_profile' in protocol
        if self.paired:
            fields(protocol, 'card_profile', fixed_block_card_profile=1)
        self.canonical(protocol)
        fields(protocol, 'protocol', wallet_view_profile=2, fixed_block_nft_view_profile=1,
               complete_wallet_summary_profile=1)
        fields(protocol['contracts'], 'contracts', nft=self.lab.c['nft'])
        fields(protocol['minting'], 'mint', channel='opensea', direct_transaction_preparation_supported=False)
        self.wallet_view()
        for index, identifier in enumerate(self.cards):
            self.card(index, identifier)
        self.verify_raw()
        require(sum(x['status']==200 for x in self.attempts) == (27 if self.paired else 35), 'incomplete')
        self.report.update(ok=True, stage='finished')

    def execute(self):
        try:
            self.journey()
        except Exception as exc:
            self.report.update(stage=self.stage, error=type(exc).__name__)
            if isinstance(exc, Refused):
                self.report.update(reason=str(exc))
            elif isinstance(exc, KeyError) and len(exc.args)==1 and type(exc.args[0]) is str and \
                    re.fullmatch('[a-zA-Z_]{1,48}',exc.args[0]):
                self.report.update(missing_field=exc.args[0])
        self.report.update(raw_getters=self.proofs, successes=sum(x.get('status')==200 for x in self.attempts),
                           responses_sha256=self.commitment.hexdigest(),
                           duration_seconds=round(time.monotonic()-self.start,6))
        return self.report


def run(port, lab, *, clients=4, seconds=120):
    """Run isolated HTTP journeys; callers must require returned ok is True."""
    if (type(port) is not int or not 1<=port<=65535 or type(clients) is not int or
            not 1<=clients<=4 or type(seconds) not in (int,float) or not 0<seconds<=120):
        raise ValueError('Invalid loopback client limits')
    start = time.monotonic()
    owners = sorted(set(lab.owners.values()))
    require(len(owners) in (1,4) and all(re.fullmatch('0x[0-9a-f]{40}',x) for x in owners),'owners')
    barrier = threading.Barrier(clients)
    jobs = [Journey(port,lab,owners[i%len(owners)],i,seconds,start,barrier) for i in range(clients)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=clients) as workers:
        outcomes = list(workers.map(Journey.execute,jobs))
    elapsed = time.monotonic()-start
    return dict(ok=all(r['ok'] for r in outcomes) and elapsed<=seconds and time.time()-lab.history.timestamp(TIP)<120,
                owners=len(owners),clients=outcomes,duration_seconds=round(elapsed,6))
