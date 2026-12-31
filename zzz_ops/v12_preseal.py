"""Read-only V12 checks for the original, configured, closed collection.

Compare independently reviewed, creation-to-anchor records. This does not
authorize a seal, certify markets, or establish that a provider is honest.
"""
from collections import defaultdict

from zzz_ops import deployment_plan as deploy, opensea_drop as drop, production_observer as chain
from zzz_ops import v12_authority as authority, v12_policy_history as policy
from zzz_ops.abi import address, calldata, decode_words, keccak256
from zzz_ops.production_v15 import configuration_hashes
from zzz_ops.preseal_plan import _canonical_type
from zzz_ops.work_budget import Budget, request_scope


def template(graph):
    return dict(schema=4, bindings_plan=graph, authority_history=authority.template(),
                module_history=dict(initial_mint_recipient=None, events=[]),
                buyback=dict(initial_maximum_usd_18=None, maximum_usd_18=None, operating_usd_18=None))


def _require(ok, label):
    if not ok:
        raise ValueError('V12 pre-seal review: ' + label)


class HistoryReader(chain.Observer):
    def request(self, method, params):
        if method in ('eth_getLogs', 'eth_getTransactionByHash', 'eth_getTransactionReceipt'):
            return self.rpc.call(method, params)
        return super().request(method, params)


def _topic(signature):
    return '0x' + keccak256(signature.encode()).hex()


def _word(value):
    return '0x' + chain._word(value)


def _account(topic):
    _require(topic[2:26] == '0'*24, 'noncanonical account')
    return address('0x' + topic[-40:])


def _values(row, count, indexed=0):
    data = decode_words(row['data'])
    _require(len(data) == count and len(row['topics']) == indexed + 1, 'event shape')
    return tuple(int(item, 16) for item in data)


def _indexed_target(row):
    _values(row, 0, 1)
    return _account(row['topics'][1])


def control_reads(plan):
    """This gate is for the initial unreserved V12 launch with sampling enabled."""
    base = plan['bindings_plan']['policy_plan']
    _require(base['mint_paused'] and base['protocol_paused'] and base['mint_end_revision'] > 0,
             'both pauses and final deadline required')
    d = plan['buyback']
    drop._keys(d, ('initial_maximum_usd_18', 'maximum_usd_18', 'operating_usd_18'))
    drop._uint(d['initial_maximum_usd_18'], 2**128-1, minimum=1)
    maximum = drop._uint(d['maximum_usd_18'], 2**128-1, minimum=1)
    operating = drop._uint(d['operating_usd_18'], maximum)
    return (('vault', 'bucketCount()', 0), ('liquidity', 'activeSecondaryCount()', 0),
            ('buyback', 'maxTradeUSD()', maximum), ('buyback', 'operatingTradeUSD()', operating),
            ('rebalance_confirmation', 'duration()', 600),
            ('rebalance_confirmation', 'maxObservationGap()', 300),
            ('rebalance_confirmation', 'requireReferenceExit()', 1),
            ('strategy', 'activeKeeperRangePolicies()', 0))


def module_queries(build, addresses, instances):
    """Use only topics from the pinned V12 ABIs. The operator supplies no filters."""
    topics = set()
    for role, name, *_ in deploy.TOP + deploy.INTERNAL:
        if role == 'access':
            continue
        for item in build.contract(name)[1]['abi']:
            if item.get('type') != 'event':
                continue
            # A user can authorize their own marketplace operator without
            # owning an NFT. Unsolicited receipts are also not protocol grants.
            if (role, item['name']) in (('nft', 'ApprovalForAll'), ('royalty_rewards', 'RoyaltiesReceived')):
                continue
            _require(not item.get('anonymous'), 'anonymous module event')
            signature = item['name'] + '(' + ','.join(map(_canonical_type, item['inputs'])) + ')'
            topics.add(_topic(signature))
    return [dict(address=[addresses[r] for r in instances if r != 'access'], topics=[sorted(topics)]),
            dict(address=deploy.SEADROP, topics=[None, _word(addresses['nft'])])]


def mint_commitments(a, manifest, revision):
    """The last configure event and current getter can have distinct revisions."""
    return configuration_hashes(
        {'helpers': {'seadrop_mint': {'address': a['seadrop_mint']}},
         'modules': {r: {'address': a[r]} for r in ('access', 'nft')}},
        dict(mint_config=manifest['mint_config'],
             expected_mint_price_wei=int(manifest['request']['mint_price_wei']),
             sea_drop=deploy.SEADROP, sea_drop_runtime_hash=deploy.SEADROP_HASH, revision=revision,
             configuration_review_hash=manifest['review_hash']))


def _uri_data(row, *, allowlist):
    """Canonical ABI for (string) or (string[],string). Never fetch URI contents."""
    # The event has already passed authority.normalize's 8192-byte bound.
    data = bytes.fromhex(row['data'][2:])

    def number(pos):
        _require(pos + 32 <= len(data), 'truncated URI event')
        return int.from_bytes(data[pos:pos+32], 'big')

    def after_string(pos):
        size = number(pos)
        start = pos + 32
        end = start + ((size + 31) // 32) * 32
        _require(end <= len(data) and not any(data[start+size:end]), 'invalid URI length or padding')
        return end

    if allowlist:
        _require(number(0) == 64, 'URI array offset')
        count = number(64)
        cursor = 96 + 32 * count
        _require(cursor <= len(data), 'URI array length')
        for i in range(count):
            _require(number(96 + 32*i) == cursor - 96, 'URI element offset')
            cursor = after_string(cursor)
        _require(number(32) == cursor, 'allowlist URI offset')
    else:
        _require(number(0) == 32, 'drop URI offset')
        cursor = 32
    _require(after_string(cursor) == len(data), 'trailing URI data')


def _market_events(events, a, manifest):
    """Rebuild the NFT-keyed SeaDrop permissions, including later removals."""
    fees, payers = set(), set()
    fee = _topic('AllowedFeeRecipientUpdated(address,address,bool)')
    payer = _topic('PayerUpdated(address,address,bool)')
    payout = _topic('CreatorPayoutAddressUpdated(address,address)')
    allow = _topic('AllowListUpdated(address,bytes32,bytes32,string[],string)')
    public = _topic('PublicDropUpdated(address,(uint80,uint48,uint48,uint16,uint16,bool))')
    uri = _topic('DropURIUpdated(address,string)')
    root, recipient, sale = chain.ZERO_HASH, None, None
    for row in events:
        sig, nft, *args = row['topics']
        _require(nft == _word(a['nft']), 'wrong collection')
        if sig in (fee, payer):
            _values(row, 0, 3)
            who = _account(args[0])
            group = fees if sig == fee else payers
            _require(args[1] == _word(int(who not in group)), 'inconsistent SeaDrop grant')
            group.symmetric_difference_update([who])
        elif sig == payout:
            _values(row, 0, 2)
            recipient = _account(args[0])
        elif sig == allow:
            _require(len(args) == 2 and args[0] == root, 'allowlist predecessor')
            _uri_data(row, allowlist=True)
            root = args[1]
        elif sig == public:
            sale = _values(row, 6, 1)
            _require(all(v < 1 << bits for v, bits in zip(sale, (80, 48, 48, 16, 16, 1))),
                     'noncanonical public sale event')
        else:
            _require(sig == uri and not args, 'unsupported SeaDrop authority or issuance')
            _uri_data(row, allowlist=False)
    request, config = manifest['request'], manifest['mint_config']
    terms = tuple(int(v) for v in (request['mint_price_wei'], config['publicStart'], config['publicEnd'],
                                   config['publicWalletLimit'], config['feeBps'], 1))
    _require(fees == {request['fee_recipient']} and payers == set(request['allowed_payers'])
             and recipient == request['creator_payout_address'] and root == manifest['allowlist_root']
             and sale == terms, 'SeaDrop final permissions')


def _mint_events(rows, a, base, manifest):
    helper = _topic('SeaDropMintBound(address)')
    pause = _topic('MintPauseChanged(bool)')
    configure = _topic('MintConfigurationReviewed(uint64,bytes32,bytes32)')
    change = _topic('SeaDropConfigurationChanging(uint64)')
    end = _topic('MintEndConfigured(uint64,uint256)')
    bound = paused = False
    last_review = pending = last_config = None
    revision = ends = deadline = 0
    upstream = []
    for row in rows:
        sender, sig = row['address'], row['topics'][0]
        if sender == a['nft']:
            if sig == helper:
                _require(not bound and _indexed_target(row) == a['seadrop_mint'], 'mint binding')
                bound = True
            elif sig == pause:
                state, = _values(row, 1)
                _require(state in (0, 1), 'mint pause')
                paused = bool(state)
            elif sig in (_topic('Transfer(address,address,uint256)'), _topic('AllowedSeaDropUpdated(address[])')):
                raise ValueError('Unexpected pre-seal mint or singleton change')
        elif sender == a['royalty_rewards'] and sig == end:
            deadline, opening = _values(row, 2)
            _require(0 < deadline < 2**64 and opening == deadline + 3600, 'royalty opening')
            ends += 1
        elif sender == a['seadrop_mint']:
            _require(bound and pending is None, 'unbound or incomplete sale update')
            revision += 1
            if sig == configure:
                index, commitment, review = _values(row, 3)
                _require(commitment and review, 'empty mint configuration')
                last_review = _word(review)
                last_config = (index, _word(commitment))
            else:
                _require(sig == change, 'unexpected helper event')
                index, = _values(row, 1)
                pending = row['transactionHash']
            _require(index == revision, 'helper revision')
        elif sender == deploy.SEADROP:
            _require(pending == row['transactionHash'], 'unpaired upstream update')
            upstream.append(row)
            pending = None
    _require(bound and paused and pending is None and revision == base['helper_revision']
             and last_review == manifest['review_hash'] and ends == base['mint_end_revision']
             and deadline == int(manifest['mint_config']['publicEnd']), 'sale history')
    # Upstream changes increment the same revision without changing the
    # manifest. Verify the last local configure at its own event revision.
    _require(last_config is not None and
             last_config[1] == mint_commitments(a, manifest, last_config[0])[0], 'mint event commitment')
    _market_events(upstream, a, manifest)
    return len(upstream)


def royalty_inventory(events, ledger):
    """Reconstruct the append-only order, including capacity at each admission."""
    _require(isinstance(events, list) and 0 < len(events) <= authority.MAX_EVENTS, 'module event count')
    addition = _topic('AssetAdded(address,uint256)')
    increase = _topic('AssetCapacityIncreased(uint8,bytes32)')
    assets, capacity = [], 16
    for event in events:
        row = authority.normalize(event)
        if row['address'] != ledger:
            continue
        if row['topics'][0] == increase:
            new, review = _values(row, 2)
            _require(assets and capacity < new <= 64 and review, 'royalty capacity history')
            capacity = new
        elif row['topics'][0] == addition:
            _values(row, 1, 1)  # A nonzero prefund is legitimate, including at creation.
            asset = _account(row['topics'][1]) if assets else chain.ZERO
            _require(row['topics'][1] == _word(asset) and asset not in assets and
                     len(assets) <= capacity, 'royalty asset history')
            assets.append(asset)
    _require(assets, 'royalty genesis')
    return assets, capacity


def append_royalty_reads(plan, addresses, sale, links):
    """Fit up to 64 ERC-20 slots into the unused space in the two bounded passes."""
    assets, _ = royalty_inventory(plan['module_history']['events'], addresses['royalty_rewards'])
    limit = 256 - len(addresses) - 8
    for index, asset in enumerate(assets[1:], 1):
        batch = sale if len(sale) < limit else links
        _require(len(batch) < limit, 'royalty inventory pass budget')
        batch.append(('royalty_rewards', 'assets(uint256)', calldata('assets(uint256)', index), _word(asset)))
    return len(assets)


def _control_events(reader, plan, a, by_emitter):
    base = plan['bindings_plan']['policy_plan']
    token_hash = int(base['contracts']['zzz']['runtime_keccak256'], 16)
    for role, name in (('activation_assets', 'ZZZIdentityConfigured'), ('migration', 'ZZZConfigured')):
        sig = _topic(name + '(address,bytes32,bytes32)')
        rows = [r for r in by_emitter[a[role]] if r['topics'][0] == sig]
        _require(len(rows) == 1 and rows[0]['topics'][1:] == [_word(a['zzz'])], 'fixed ZZZ binding')
        pin, review = _values(rows[0], 2, 1)
        _require(pin == token_hash and review, 'fixed ZZZ code or review')
    ledger = a['royalty_rewards']
    assets, capacity = royalty_inventory(by_emitter[ledger], ledger)
    for signature, args, expected in (('assetCount()', (), len(assets)), ('assetCapacity()', (), capacity),
                                       ('assets(uint256)', (0,), 0), ('isAsset(address)', (0,), 1)):
        _require(reader.read(ledger, signature, *args) == [chain._word(expected)], 'royalty '+signature)

    # Both limits start at the constructor maximum. Zero operating size is
    # a legitimate stop, never an exception to the maximum.
    limits = plan['buyback']
    maximum = operating = int(limits['initial_maximum_usd_18'])
    for row in by_emitter[a['buyback']]:
        sig = row['topics'][0]
        if sig == _topic('MaximumTradeLimitChanged(uint256,uint256,bytes32)'):
            old, new, review = _values(row, 3)
            _require(old == maximum and 0 < new < 2**128 and operating <= new and review, 'buyback maximum')
            maximum = new
        else:
            _require(sig == _topic('OperatingTradeLimitChanged(uint256,uint256)'), 'buyback activity')
            old, new = _values(row, 2)
            _require(old == operating and new <= maximum, 'buyback operating')
            operating = new
    _require((maximum, operating) == (int(limits['maximum_usd_18']), int(limits['operating_usd_18'])),
             'buyback history')

    # Disabling and restoring corroboration or invalidating the strategy
    # advances the same revision even when the final timing is unchanged.
    controller = a['rebalance_confirmation']
    duration, gap, required, revision = 600, 0, 1, 0
    review = reference = _word(0)
    for row in by_emitter[controller]:
        sig = row['topics'][0]
        if sig == _topic('ConfirmationConfigured(uint32,uint32,uint64,bytes32)'):
            duration, gap, index = _values(row, 3, 1)
            review = row['topics'][1]
            _require(60 <= duration <= 604800 and gap <= duration//2 and int(review, 16), 'confirmation')
        elif sig == _topic('ReferenceExitConfigured(bool,uint64,bytes32)'):
            required, index = _values(row, 2, 1)
            reference = row['topics'][1]
            _require(required in (0, 1) and int(reference, 16), 'corroboration')
        else:
            _require(sig == _topic('ConfirmationInvalidated(uint64)'), 'unexpected prelaunch sampling')
            index, = _values(row, 1)
        revision += 1
        _require(index == revision, 'sampling revision')
    _require((duration, gap, required) == (600, 300, 1), 'sampling policy')
    for getter, expected in (('policyRevision()', _word(revision)), ('reviewHash()', review),
                             ('referenceReviewHash()', reference)):
        _require(reader.read(controller, getter) == [expected[2:]], 'sampling commitment')
    return revision


def _history_module_pass(reader, plan, a, manifest, queries, access):
    section = plan['module_history']
    drop._keys(section, ('initial_mint_recipient', 'events'))
    events = authority.verify_events(reader, section['events'], queries, access['access_history_start'])
    base = plan['bindings_plan']['policy_plan']
    by_emitter = defaultdict(list)
    for row in events:
        by_emitter[row['address']].append(row)
    count = policy.verify(by_emitter[a['protocol_policy']], a, base, manifest,
                          address(section['initial_mint_recipient']))
    updates = _mint_events(events, a, base, manifest)
    sampling = _control_events(reader, plan, a, by_emitter)
    bound = _topic('ConverterBound(address)')
    asset = _topic('AssetAdded(address)')
    rewards = by_emitter[a['rewards']]
    _require([r['topics'] for r in rewards if r['topics'][0] == asset] ==
             [[asset, _word(0)], [asset, _word(a['zzz'])]]
             and [_indexed_target(r) for r in rewards if r['topics'][0] == bound] == [a['lp_converter']],
             'reward or converter permission')
    return dict(module_event_count=len(events), module_history_sha256=deploy.sha(drop.canonical(events)),
                module_receipt_count=len({r['transactionHash'] for r in events}),
                policy_event_count=count, upstream_updates=updates, sampling_revision=sampling)


def _next_head(previous, current, team_start):
    _require(previous['number'] <= current['number'] and previous['timestamp'] <= current['timestamp'] < team_start
             and (previous['number'] != current['number'] or previous == current), 'head drift')


def consistent_history(access_events, module_events):
    """Two separately verified scans must still describe the same chain."""
    blocks, heights, slots, transactions, last = {}, {}, {}, {}, {}
    rows = [authority.normalize(e) for part in (access_events, module_events) for e in part]
    for row in sorted(rows, key=lambda e: (int(e['blockNumber'], 16), int(e['logIndex'], 16))):
        height, block = row['blockNumber'], row['blockHash']
        tx, index, log = row['transactionHash'], int(row['transactionIndex'], 16), int(row['logIndex'], 16)
        slot = (height, index)
        _require(blocks.setdefault(height, block) == block and heights.setdefault(block, height) == height,
                 'conflicting history block')
        _require(slots.setdefault(slot, tx) == tx and transactions.setdefault(tx, slot) == slot,
                 'conflicting history transaction')
        prior_tx, prior_log = last.get(height, (-1, -1))
        _require(prior_tx <= index and prior_log < log, 'conflicting history log order')
        last[height] = index, log


def observe(plan, manifest, rpc, build, instances, addresses, state_readers):
    """The two independent history passes must match the preceding two state passes."""
    graph = plan['bindings_plan']
    base = graph['policy_plan']
    start = int(manifest['mint_config']['teamStart'])
    anchor = dict(base['observed_block'], hash=chain._hash(base['observed_block']['hash']))
    previous = anchor
    for reader in state_readers:
        _require(reader.start == anchor, 'state anchor')
        _next_head(previous, reader.initial_head, start)
        _next_head(reader.initial_head, reader.head, start)
        previous = reader.head
    bytecode = build.contract('ZZZAccessController')[1]['evm']['bytecode']['object']
    queries = module_queries(build, addresses, instances)
    details = {}
    for step in ('access', 'modules'):
        with request_scope(Budget(seconds=60, calls=256, posts=512)):
            reader = HistoryReader(rpc, base)
            reader.anchor()
            _require(reader.start == anchor, 'history anchor')
            _next_head(previous, reader.head, start)
            if step == 'access':
                details.update(authority.observe(reader, graph, addresses, plan['authority_history'], bytecode))
            else:
                details.update(_history_module_pass(reader, plan, addresses, manifest, queries, details))
            before = reader.head
            reader.finish()
            _next_head(before, reader.head, start)
            previous = reader.head
    consistent_history(plan['authority_history']['events'], plan['module_history']['events'])
    return dict(details, final_head=previous)
