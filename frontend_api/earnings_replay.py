"""Exact indexed-earnings replay. No price estimates, writes or transaction signing."""
from collections import defaultdict
from math import gcd

from frontend_api.lineage import HandoffBoundary
from frontend_api.history import HistoryError, _topic_address
from zzz_ops.abi import decode_words, keccak256
from zzz_ops.work_budget import checkpoint

SCALE = 10**36
ZERO = '0x' + '0'*40

# Only these exact events from their pinned emitters affect accounting.
SPECS = {
 ('nft', 'Transfer(address,address,uint256)'): (3, 0),
 ('vault', 'SharesAdded(uint256,uint256,uint256,uint256)'): (2, 2),
 ('membership', 'MembershipActivated(uint256)'): (1, 0),
 ('rewards', 'PoolRewardsCredited(uint256,address,uint256,uint256)'): (2, 2),
 ('fees', 'FeesAllocated(uint256,address,uint256,uint256)'): (2, 2),
 ('fees', 'MembershipDustSettled(uint256,address,uint256)'): (2, 1),
 ('royalties', 'AssetAdded(address,uint256)'): (1, 1),
 ('royalties', 'Activated(uint256,uint256)'): (1, 1),
 ('royalties', 'RoyaltyAssetDeferred(uint256,address)'): (2, 0),
 ('royalties', 'RoyaltyEligibilityRecovered(address,uint256,uint256)'): (1, 2),
 ('royalties', 'RoyaltyCustodyExited(bytes32,address,address,uint256,bytes32)'): (3, 2),
 ('royalties', 'RoyaltyCustodyReturned(bytes32,address,uint256)'): (2, 1),
 ('royalties', 'RoyaltiesReceived(address,uint256,bool)'): (1, 2),
 ('royalties', 'RoyaltiesAllocated(address,uint256,uint256,uint256,uint256,uint256)'): (1, 5),
 ('royalties', 'UnallocatedRoyaltiesRecovered(address,uint256,uint256,uint256,bytes32)'): (1, 4),
 ('royalties', 'UnallocatedRoyaltiesAllocated(address,uint256,uint256,bytes32)'): (1, 3),
 ('royalties', 'MintEndConfigured(uint64,uint256)'): (0, 2),
 ('royalties', 'RoyaltyOpeningFinalized(uint256,uint256,uint256)'): (0, 3),
 ('royalties', 'InitialRoyaltiesAllocated(address,uint256,uint256,uint256)'): (1, 3),
 ('handoff', 'Frozen(bytes32,address)'): (2, 0),
 ('handoff', 'Aborted(bytes32)'): (1, 0),
 ('handoff', 'Retired(bytes32,address,bytes32)'): (2, 1),
 ('handoff', 'Activated(bytes32,address,bytes32)'): (2, 1),
}
TOPICS = {(role, '0x'+keccak256(sig.encode()).hex()): (sig.split('(')[0], *layout)
          for (role, sig), layout in SPECS.items()}
COLLECTION = ('lp_processed', 'lp_owner_allocated', 'lp_collective_allocated',
              'lp_compounding_allocated', 'lp_buyback_allocated', 'lp_collective_quarantined',
              'royalties_received', 'royalties_allocated', 'royalties_quarantined', 'royalties_recovered')
NFT = ('lp_individual', 'lp_collective', 'royalties')


def require(condition, message):
    if not condition:
        raise HistoryError(message)


def royalty_profile(projection):
    schema = getattr(getattr(projection, 'royalty_reporting', None), 'schema', 0)
    return {3: 2, 4: 3, 5: 4}.get(schema, 0)


def allocation_unit(weights):
    """GCD of the captured eligible weights; empty prefixes cannot allocate."""
    unit = 0
    for weight in weights:
        require(type(weight) is int and 1 <= weight <= 3, 'Invalid royalty cohort weight')
        unit = gcd(unit, weight)
    return unit


def ticket_amount(amount, supply, cursor, start, weight, *, unit=1):
    """Independent whole-unit q/r allocation, including a wrapping bonus arc."""
    require(all(type(x) is int for x in (amount, supply, cursor, start, weight)) and
            amount >= 0 and supply > 0 and 0 <= cursor < supply and
            0 <= start < supply and 1 <= weight <= 3 and start+weight <= supply,
            'Invalid exact royalty allocation geometry')
    require(type(unit) is int and 1 <= unit <= 3 and
            all(value % unit == 0 for value in (supply,cursor,start,weight)),
            'Invalid exact royalty allocation unit')
    supply, cursor, start, weight = (value//unit for value in (supply,cursor,start,weight))
    quotient, remainder = divmod(amount, supply)
    end = cursor+remainder
    def overlap(left, right):
        return max(0, min(start+weight, right)-max(start, left))
    return quotient*weight+overlap(cursor, min(end, supply))+overlap(0, max(0, end-supply))


class Replay:
    def __init__(self, timestamp, nft_id=None, *, selected=None, track_all=False,
                 wallet_ids=None, tracked_assets=None):
        # Aggregate reads have a distinct selection domain. Ordinary NFT pages
        # remain bounded to16; checkpoint track_all still has its original role.
        require(wallet_ids is None or (nft_id is None and selected is None and track_all is False and
                isinstance(wallet_ids, tuple) and len(wallet_ids) <= 1000 and
                len(set(wallet_ids)) == len(wallet_ids) and
                all(type(i) is int and 0 < i < 2**256 for i in wallet_ids)),
                'Invalid aggregate wallet earnings selection')
        require((wallet_ids is None and tracked_assets is None) or
                (wallet_ids is not None and isinstance(tracked_assets, tuple) and
                1 <= len(tracked_assets) <= 4 and len(set(tracked_assets)) == len(tracked_assets) and
                all(isinstance(a, str) and len(a) == 42 and a.startswith('0x') and
                    all(c in '0123456789abcdef' for c in a[2:]) for a in tracked_assets)),
                'Invalid aggregate earnings currencies')
        require(type(track_all) is bool and (not track_all or (nft_id is None and selected is None)),
                'Invalid checkpoint earnings selection')
        require(selected is None or (nft_id is None and isinstance(selected, tuple) and
                len(selected) <= 16 and len(set(selected)) == len(selected) and
                all(type(i) is int and 0 < i < 2**256 for i in selected)), 'Invalid earnings selection')
        self.timestamp, self.nft_id = timestamp, nft_id
        self.wallet_selection = wallet_ids is not None
        self.tracked_assets = None if tracked_assets is None else frozenset(tracked_assets)
        self.selected = (wallet_ids if wallet_ids is not None else
                         selected if selected is not None else (() if nft_id is None else (nft_id,)))
        self.group = selected is not None or track_all or self.wallet_selection
        self.track_all = track_all
        self.accounts = {i: defaultdict(int) for i in self.selected}
        self.account_totals = {i: defaultdict(int) for i in self.selected}
        self.mints = []
        self.minted = set()
        self.shares = {}
        self.supply = defaultdict(int)
        self.members = set()
        self.weights = {}
        self.activation_order = []
        self.cohorts = {}
        self.deferred = defaultdict(set)
        self.pending_recovery = {}
        self.royalty_mint_end = None
        self.royalty_opening = None
        self.initial_royalty_allocations = set()
        self.royalty_custody = {}
        self.custody_ids = set()
        self.owner_index = defaultdict(int)
        self.collective_index = defaultdict(int)
        self.royalty_index = defaultdict(int)
        self.royalty_settlement_version = 0
        self.ticket_offsets = {}  # Internal ZERO-based offsets; source ticketStart is ONE-based.
        self.royalty_cursors = defaultdict(int)
        self.pending_exact_allocations = {}
        self.fee_dust = defaultdict(int)
        self.fee_keys = set()
        self.fee_intake_version = 0
        self.pending_lp_credit = {}
        self.pending_lp_transaction = None
        self.scaled = defaultdict(int)
        self.totals = defaultdict(int)
        self.day = defaultdict(int)
        self.events = 0
        self.last_timestamp = -1
        self.frozen = self.retired = False

    def begin(self, emitters, lp_assets, royalty_assets, lower=None, *, fee_intake_version=0, royalty_settlement_version=0):
        require(type(fee_intake_version) is int and fee_intake_version in (0, 1),
                'Unsupported earnings fee-intake profile')
        require(type(royalty_settlement_version) is int and royalty_settlement_version in (0,2,3,4),
                'Unsupported earnings royalty settlement profile')
        require(not self.pending_exact_allocations, 'Previous royalty epoch left unmatched exact allocations')
        require(lower is None or (self.royalty_settlement_version == 4) == (royalty_settlement_version == 4),
                'Canonical exact royalty profile changed')
        self.royalty_settlement_version = royalty_settlement_version
        require(not self.pending_lp_credit, 'Previous earnings epoch left an unmatched LP credit')
        self.fee_intake_version = fee_intake_version
        self.fee_keys = set()
        self.roles = {value: key for key, value in emitters.items()}
        self.lp_assets, self.royalty_assets = set(lp_assets), set(royalty_assets)
        self.lower, self.started = lower, lower is None
        if lower is not None:
            require(self.retired, 'Previous earnings epoch was not retired')
            require(isinstance(lower, HandoffBoundary) and
                    0 <= lower.activated_index < lower.retired_index and
                    self.retirement == (lower.number, lower.transaction, lower.handoff, lower.root,
                                        lower.block_hash, lower.timestamp, lower.destination, lower.retired_index),
                    'Indexed retirement differs from verified receipt')
            require(all(cohort == set(self.weights) for cohort in self.cohorts.values()),
                    'Canonical royalty cutoff left deferred eligibility')
            if self.royalty_settlement_version != 4:
                # Historical imports rebuilt ordinals in NFT mint order. V8
                # preserves the actual activation order and ticket ownership.
                self.activation_order = [i for i in self.mints if i in self.weights]
                cursor = 0
                for i in self.activation_order:
                    self.ticket_offsets[i] = cursor
                    cursor += self.weights[i]
        self.frozen = self.retired = False
        self.retirement = None
        # A usable checkpoint cannot contain an in-flight transition.
        # Keep the attempt identity local to this epoch's replay.
        self.freeze_attempt = None

    def add(self, metric, asset, amount, timestamp):
        require(amount >= 0, 'Negative financial allocation')
        self.totals[metric, asset] += amount
        if self.timestamp - 86400 < timestamp <= self.timestamp:
            self.day[metric, asset] += amount

    def earning_ids(self, asset):
        """Filter account work only; every global ledger transition still runs."""
        return self.selected if self.tracked_assets is None or asset in self.tracked_assets else ()

    def earn(self, metric, asset, scaled, timestamp, identifier):
        checkpoint()
        if self.tracked_assets is not None and asset not in self.tracked_assets:
            return
        key = metric, asset
        account = self.accounts[identifier]
        old = account[key]
        account[key] += scaled
        # Attribute a whole raw unit when carried fractions first make it payable.
        earned = account[key]//SCALE - old//SCALE
        self.account_totals[identifier][key] += earned
        self.add(metric, asset, earned, timestamp)
        if not self.group:
            self.scaled[key] = account[key]

    def __call__(self, emitter, topics, data, block, block_hash, timestamp, transaction, log_index):
        checkpoint()
        role = self.roles.get(emitter)
        spec = TOPICS.get((role, topics[0].lower()))
        if spec is None:
            return
        name, indexed, words = spec
        require(len(topics) == indexed+1, 'Unexpected earnings event topics')
        values = decode_words(data)
        require(len(values) == words, 'Unexpected earnings event data')
        t = [int(x, 16) for x in topics[1:]]
        d = [int(x, 16) for x in values]
        if not self.started:
            if role == 'handoff' and name == 'Activated':
                boundary = self.lower
                require((block, transaction, topics[1].lower(), '0x'+values[0], block_hash, timestamp,
                         _topic_address(topics[2]), log_index) ==
                        (boundary.number, boundary.transaction, boundary.handoff, boundary.root,
                         boundary.block_hash, boundary.timestamp, boundary.source, boundary.activated_index),
                        'Earnings epoch activation differs from verified retirement')
                self.started = True
            # Import Transfers/backing/constructor prefunds are not new earnings.
            return
        require(not self.retired, 'Economic events follow canonical retirement')
        if self.fee_intake_version == 1 and self.pending_lp_credit:
            require(transaction == self.pending_lp_transaction,
                    'LP reward credit lacks its same-transaction fee allocation')
        require(self.last_timestamp <= timestamp <= self.timestamp, 'Earnings chronology is inconsistent')
        self.last_timestamp = timestamp
        self.events += 1
        if role == 'handoff':
            if name == 'Frozen':
                require(not self.frozen and not self.royalty_custody, 'Repeated freeze or external royalty custody')
                destination = _topic_address(topics[2])
                require(destination != ZERO, 'Missing frozen destination')
                self.freeze_attempt = (t[0], destination)
                self.frozen = True
            elif name == 'Aborted':
                require(self.frozen and not self.pending_recovery, 'Invalid canonical abort chronology')
                require(self.freeze_attempt[0] == t[0], 'Abort differs from frozen handoff')
                self.freeze_attempt = None
                self.frozen = False
            elif name == 'Retired':
                require(self.frozen and not self.pending_recovery, 'Retirement lacks settled cutoff')
                require(self.freeze_attempt == (t[0], _topic_address(topics[2])),
                        'Retirement differs from frozen handoff')
                self.retirement = (block, transaction, topics[1].lower(), '0x'+values[0],
                                   block_hash, timestamp, self.freeze_attempt[1], log_index)
                self.retired = True
            else:
                raise HistoryError('Unexpected successor activation in earnings epoch')
        elif role == 'nft':
            sender, recipient = _topic_address(topics[1]), _topic_address(topics[2])
            identifier = t[2]
            if sender == ZERO:
                require(identifier not in self.minted and len(self.mints) < 1000 and recipient != ZERO,
                        'Duplicate/invalid earnings mint')
                self.minted.add(identifier); self.mints.append(identifier)
                if self.track_all:
                    self.selected += (identifier,)
                    self.accounts[identifier] = defaultdict(int)
                    self.account_totals[identifier] = defaultdict(int)
            else:
                require(identifier in self.minted and recipient != ZERO, 'Invalid earnings transfer')
        elif role == 'membership':
            require(t[0] in self.minted and t[0] not in self.members, 'Repeated/unknown collective activation')
            self.members.add(t[0])
        elif role == 'vault':
            identifier, bucket = t
            require(identifier in self.minted and bucket != 0 and d[0] > 0 and d[1] > 0,
                    'Invalid earnings share addition')
            previous, shares = self.shares.get(identifier, (bucket, 0))
            require(previous == bucket, 'Unsupported NFT bucket reassignment')
            self.shares[identifier] = bucket, shares+d[0]
            self.supply[bucket] += d[0]
            require(len(self.supply) <= 4, 'Earnings bucket bound exceeded')
        elif role == 'rewards':
            bucket, asset = t[0], _topic_address(topics[2])
            require(asset in self.lp_assets and self.supply[bucket] > 0 and sum(d) > 0,
                    'LP allocation lacks admitted asset/shares')
            personal, collective = d
            if self.fee_intake_version == 1:
                key = bucket, asset
                require(key not in self.pending_lp_credit, 'Repeated unmatched LP reward credit')
                self.pending_lp_credit[key] = personal, collective
                self.pending_lp_transaction = transaction
            owner_delta = personal*SCALE//self.supply[bucket]
            self.owner_index[bucket, asset] += owner_delta
            self.add('lp_owner_allocated', asset, personal, timestamp)
            self.add('lp_collective_allocated' if self.members else 'lp_collective_quarantined', asset, collective, timestamp)
            shared_delta = collective*SCALE//len(self.members) if self.members else 0
            self.collective_index[asset] += shared_delta
            for identifier in self.earning_ids(asset):
                own_bucket, shares = self.shares.get(identifier, (0, 0))
                self.earn('lp_individual', asset, shares*owner_delta if own_bucket == bucket else 0, timestamp, identifier)
                self.earn('lp_collective', asset, shared_delta if identifier in self.members else 0, timestamp, identifier)
        elif role == 'fees':
            bucket, asset = t[0], _topic_address(topics[2])
            require(asset in self.lp_assets and self.supply[bucket] > 0, 'Unreviewed LP revenue currency/bucket')
            key = bucket, asset
            self.fee_keys.add(key)
            if name == 'FeesAllocated':
                distributed, dust = d
                require(distributed % 20 == 0 and dust < 20, 'Invalid fee allocation rounding')
                if self.fee_intake_version == 1:
                    self.fee_credit(key, (distributed//20*16, distributed//20*2) if distributed else None)
                self.add('lp_processed', asset, distributed+dust-self.fee_dust[key], timestamp)
                self.fee_dust[key] = dust
                self.add('lp_compounding_allocated', asset, distributed//20, timestamp)
                self.add('lp_buyback_allocated', asset, distributed//20, timestamp)
            else:
                require(d[0] == self.fee_dust[key] and 0 < d[0] < 20, 'Invalid carried fee dust')
                if self.fee_intake_version == 1:
                    self.fee_credit(key, (d[0], 0))
                self.fee_dust[key] = 0
        else:
            self.royalty(name, topics, t, d, timestamp, transaction)

    def fee_credit(self, key, expected):
        """LP-only intake emits its exact funded reward credit before the fee log.

        Unrelated logs may interleave; the bucket, currency and transaction must
        still match. A small carried-only receipt emits no reward credit.
        """
        require(self.pending_lp_credit.get(key) == expected,
                'Fee allocation differs from its funded LP reward credit')
        if expected is not None:
            del self.pending_lp_credit[key]
            if not self.pending_lp_credit:
                self.pending_lp_transaction = None

    def royalty(self, name, topics, t, d, timestamp, transaction):
        if name == 'MintEndConfigured':
            end, deadline = d
            require(not self.frozen and self.royalty_opening is None and timestamp < end < 2**64 and
                    deadline == end+3600 and (self.royalty_mint_end is None or timestamp <= self.royalty_mint_end),
                    'Invalid royalty sale closing schedule')
            self.royalty_mint_end = end
        elif name == 'RoyaltyOpeningFinalized':
            cutoff, count, weight = d
            require(self.royalty_opening is None and self.royalty_mint_end is not None and
                    cutoff == self.royalty_mint_end+3600 and timestamp >= cutoff and
                    count == len(self.activation_order) and weight == sum(self.weights.values()),
                    'Invalid initial royalty cutoff cohort')
            self.royalty_opening = (cutoff, count, weight)
        elif name == 'RoyaltiesAllocated':
            require(self.royalty_settlement_version == 4, 'Exact allocation event in a historical royalty profile')
            asset = _topic_address(topics[1])
            amount, count, supply, before, after = d
            cohort = self.cohorts.get(asset)
            unit = allocation_unit(self.weights[i] for i in cohort) if cohort is not None else 0
            require(cohort is not None and cohort == set(self.activation_order[:count]) and
                    count == len(cohort) and supply == sum(self.weights[i] for i in cohort) and
                    amount > 0 and supply > 0 and before == self.royalty_cursors[asset] and
                    unit != 0 and 0 <= before < supply and before % unit == 0 and
                    after == ((before//unit+amount % (supply//unit)) % (supply//unit))*unit and
                    asset not in self.pending_exact_allocations,
                    'Invalid exact royalty allocation or cursor')
            self.pending_exact_allocations[asset] = (amount, count, supply, transaction)
            self.royalty_cursors[asset] = after
            self.add('royalties_allocated', asset, amount, timestamp)
            for identifier in self.earning_ids(asset):
                if identifier in cohort:
                    units = ticket_amount(amount,supply,before,self.ticket_offsets[identifier],self.weights[identifier],unit=unit)
                    self.earn('royalties',asset,units*SCALE,timestamp,identifier)
        elif name == 'InitialRoyaltiesAllocated':
            asset = _topic_address(topics[1]); amount, count, weight = d
            require(asset in self.cohorts and asset not in self.initial_royalty_allocations and
                    self.royalty_opening is not None and (count,weight) == self.royalty_opening[1:],
                    'Invalid or repeated initial royalty allocation')
            cohort = set(self.activation_order[:count])
            require(self.cohorts[asset] == cohort and sum(self.weights[i] for i in cohort) == weight and
                    (weight != 0 or amount == 0), 'Initial royalty allocation has wrong cohort')
            self.initial_royalty_allocations.add(asset)
            if self.royalty_settlement_version == 4:
                if amount:
                    self.ack_exact(asset, amount, count, weight, transaction)
                else:
                    require(asset not in self.pending_exact_allocations, 'Unexpected zero initial allocation credit')
                return
            self.add('royalties_allocated', asset, amount, timestamp)
            delta = amount*SCALE//weight if weight else 0
            self.royalty_index[asset] += delta
            for identifier in self.earning_ids(asset):
                self.earn('royalties',asset,delta*self.weights[identifier] if identifier in cohort else 0,timestamp,identifier)
        elif name == 'AssetAdded':
            asset = _topic_address(topics[1])
            require(asset in self.royalty_assets and asset not in self.cohorts, 'Duplicate/unreviewed royalty admission')
            self.cohorts[asset] = set(self.weights)
            if self.royalty_opening is not None:
                self.initial_royalty_allocations.add(asset)
            # Constructor/admission prefunds are quarantined, not earned receipts.
        elif name == 'RoyaltyAssetDeferred':
            identifier, asset = t[0], _topic_address(topics[2])
            require(identifier in self.minted and identifier not in self.weights and asset in self.cohorts and
                    (asset != ZERO or asset in self.royalty_custody),
                    'Invalid deferred royalty activation')
            require(asset not in self.deferred[identifier], 'Repeated deferred asset')
            self.deferred[identifier].add(asset)
        elif name == 'Activated':
            identifier, weight = t[0], d[0]
            require(identifier in self.minted and identifier not in self.weights and 1 <= weight <= 3,
                    'Invalid royalty activation')
            deferred = self.deferred.pop(identifier, set())
            for asset, cohort in self.cohorts.items():
                if asset not in deferred:
                    require(cohort == set(self.weights), 'Healthy activation omitted royalty recovery')
                    cohort.add(identifier)
            self.ticket_offsets[identifier] = sum(self.weights.values())
            self.weights[identifier] = weight
            self.activation_order.append(identifier)
        elif name == 'RoyaltyEligibilityRecovered':
            asset = _topic_address(topics[1]); first, last = d
            require(asset in self.cohorts and asset not in self.royalty_custody and
                    first == len(self.cohorts[asset])+1 and last <= len(self.activation_order)
                    and first <= last and asset not in self.pending_recovery, 'Invalid royalty recovery prefix')
            require(self.cohorts[asset] == set(self.activation_order[:first-1]), 'Non-prefix royalty cohort')
            if self.frozen:
                # canonicalSettle emits recovery BEFORE RoyaltiesReceived, although
                # the latter used the OLD eligible weight. Normal sync reverses it.
                self.pending_recovery[asset] = transaction
            else:
                self.cohorts[asset] = set(self.activation_order[:last])
        elif name == 'UnallocatedRoyaltiesAllocated':
            asset = _topic_address(topics[1])
            amount, supply, review = d
            cohort = self.cohorts.get(asset)
            require(not self.frozen and cohort == set(self.weights) and bool(cohort) and
                    supply == sum(self.weights.values()) and amount > 0 and review != 0,
                    'Invalid original-currency royalty allocation')
            self.add('royalties_recovered',asset,amount,timestamp)
            if self.royalty_settlement_version == 4:
                self.ack_exact(asset,amount,len(cohort),supply,transaction)
                return
            self.add('royalties_allocated',asset,amount,timestamp)
            delta=amount*SCALE//supply
            self.royalty_index[asset] += delta
            for identifier in self.earning_ids(asset):
                self.earn('royalties',asset,delta*self.weights.get(identifier,0),timestamp,identifier)
        elif name == 'UnallocatedRoyaltiesRecovered':
            source = _topic_address(topics[1])
            amount, output, supply, review = d
            cohort = self.cohorts.get(ZERO)
            require(not self.frozen and cohort == set(self.weights) and bool(cohort) and
                    supply == sum(self.weights.values()) and amount > 0 and output > 0 and review != 0 and
                    (source != ZERO or amount == output), 'Invalid unallocated royalty recovery')
            # This first allocation is income at recovery, not a conversion of
            # earlier NFT earnings. Do not recount an earlier quarantined receipt.
            self.add('royalties_recovered', ZERO, output, timestamp)
            self.add('royalties_allocated', ZERO, output, timestamp)
            delta = output*SCALE//supply
            self.royalty_index[ZERO] += delta
            for identifier in self.earning_ids(ZERO):
                self.earn('royalties', ZERO, delta*self.weights.get(identifier, 0), timestamp, identifier)
        elif name == 'RoyaltyCustodyExited':
            identifier, asset, recipient = t[0], _topic_address(topics[2]), _topic_address(topics[3])
            amount, review = d
            require(not self.frozen and asset in self.cohorts and asset not in self.royalty_custody and
                    self.cohorts[asset] == set(self.weights) and identifier != 0 and identifier not in self.custody_ids and
                    recipient != ZERO and self.roles.get(recipient) != 'royalties' and
                    amount > 0 and review != 0, 'Invalid royalty custody exit')
            self.royalty_custody[asset] = identifier, amount
            self.custody_ids.add(identifier)
        elif name == 'RoyaltyCustodyReturned':
            identifier, asset = t[0], _topic_address(topics[2])
            require(not self.frozen and self.royalty_custody.get(asset) == (identifier, d[0]),
                    'Royalty custody return differs from actual full exit')
            # Returning the already-accounted principal is not royalty income.
            # Any extra receipts are allocated by a subsequent ordinary sync.
            del self.royalty_custody[asset]
        else:
            asset = _topic_address(topics[1]); amount, eligible = d
            require(asset in self.cohorts and asset not in self.royalty_custody and eligible in (0, 1),
                    'Unknown royalty currency/eligibility or external custody')
            cohort = self.cohorts[asset]
            supply = sum(self.weights[i] for i in cohort)
            window_receipt = self.royalty_mint_end is not None and asset not in self.initial_royalty_allocations
            require(bool(eligible) == bool(supply) or (not eligible and window_receipt),
                    'Royalty receipt has inconsistent cohort weight')
            self.add('royalties_received', asset, amount, timestamp)
            if self.royalty_settlement_version == 4:
                if eligible and amount:
                    self.ack_exact(asset,amount,len(cohort),supply,transaction)
                else:
                    # canonicalSettle can report zero received units without
                    # emitting a positive allocation. Never invent an income
                    # event, or let it acknowledge an unrelated positive credit.
                    require(asset not in self.pending_exact_allocations, 'Zero/held royalty receipt follows an unmatched exact credit')
                    self.add('royalties_quarantined',asset,amount,timestamp)
                if asset in self.pending_recovery:
                    require(self.pending_recovery.pop(asset) == transaction, 'Royalty cutoff recovery crossed transactions')
                    self.cohorts[asset] = set(self.weights)
                return
            self.add('royalties_allocated' if eligible else 'royalties_quarantined', asset, amount, timestamp)
            delta = amount*SCALE//supply if eligible and supply else 0
            self.royalty_index[asset] += delta
            for identifier in self.earning_ids(asset):
                self.earn('royalties', asset, delta*self.weights[identifier] if identifier in cohort else 0, timestamp, identifier)
            if asset in self.pending_recovery:
                require(self.pending_recovery.pop(asset) == transaction, 'Royalty cutoff recovery crossed transactions')
                self.cohorts[asset] = set(self.weights)

    def ack_exact(self, asset, amount, count, supply, transaction):
        require(self.pending_exact_allocations.pop(asset, None) == (amount,count,supply,transaction),
                'Exact royalty credit differs from its allocation receipt')

    def finish(self):
        require(not self.frozen or self.retired, 'Missing canonical abort or retirement')
        require(self.started and not self.deferred and not self.pending_recovery and not self.pending_lp_credit and not self.pending_exact_allocations,
                'Incomplete earnings epoch')
        require(set(self.weights) == self.members == set(self.shares), 'Activation/share/membership events are incomplete')
        require(set(self.cohorts) == self.royalty_assets, 'Royalty admission history is incomplete')

    def report(self, descriptors):
        fields = NFT if self.group or self.nft_id is not None else COLLECTION
        def period(amounts):
            return [{'asset': asset, 'symbol': d.symbol, 'decimals': d.decimals,
                     **{name+'_raw': str(amounts[name, asset]) for name in fields}}
                    for asset, d in sorted(descriptors.items())]
        return {'available': True, 'scope': 'wallet_chunk' if self.group else 'collection' if self.nft_id is None else 'nft',
                'all_time': period(self.totals), 'last_24h': period(self.day),
                'window': {'after_timestamp_exclusive': max(-1, self.timestamp-86400),
                           'through_timestamp_inclusive': self.timestamp},
                'event_count': self.events, 'clock': 'on-chain processing/allocation time',
                'rounding': ('Royalties use exact whole-unit rotating tickets; LP rewards retain scaled fraction carry.'
                             if self.royalty_settlement_version == 4 else
                             'Exact 1e36 ledger indexes; NFT whole units enter the period when carried fractions cross one raw unit.'),
                'unprocessed_revenue_included': False, 'claims_and_conversions_are_income': False}
