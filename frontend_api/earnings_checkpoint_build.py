"""Read-only checkpoint construction; no automatic approval, pruning or signing."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace

from frontend_api.earnings_checkpoint import Checkpoint, SHARED, COLLECTION, decode, encode, identity, source_identity, schema, MAX_BYTES
from frontend_api.earnings_replay import Replay, require, royalty_profile
from frontend_api.history import conversion_report
from zzz_ops.work_budget import Budget, checkpoint, request_scope


class BuildBudget(Budget):
    """Explicit offline limits; HTTP request budgets are never increased."""
    def __init__(self, seconds=60, calls=4096, posts=8192):
        if type(seconds) is not int or not 1<=seconds<=3600:
            raise ValueError('Checkpoint build seconds must be1..3600')
        if any(type(v) is not int or not 1<=v<=65536 for v in (calls,posts)):
            raise ValueError('Checkpoint RPC limits must be1..65536')
        self.clock=time.monotonic;self.deadline=self.clock()+seconds
        self.calls,self.posts=calls,posts;self.expiries=[]


def build(engine, number, *, budget=None):
    with request_scope(budget or BuildBudget()):
        if getattr(engine.p, 'wallet_read_batch', 0) == 1:
            from frontend_api.canonical_cache import require_independent_scope
            # A build verifies up to1,000NFTs/all admitted currencies. Its
            # account groups release raw replies between groups rather than
            # retaining the whole financial book inside an HTTP-size cache.
            # The existing outer BuildBudget still bounds the complete job.
            require_independent_scope()
        return _build(engine,number)


def _build(engine, number):
    """Build/advance one operating fresh deployment, reconciling every NFT.

    The caller must budget this explicit maintenance job, not expose it as HTTP.
    No artifact is written until all historical RPC/state checks have passed.
    """
    p=engine.p
    if p.lineage is not None:
        from frontend_api.earnings_checkpoint_v3 import build as build_lineage
        return build_lineage(engine,number)
    bound=identity(engine)
    require(type(number) is int and p.start<=number<1<<63, 'Invalid checkpoint block')
    version=schema(engine)
    sources=source_identity(version)
    safe=confirmed_head(p)
    require(number<=safe['number'], 'Checkpoint block is not confirmed')
    header=p._header(hex(number));at={'blockHash':header['hash'],'requireCanonical':True}
    life=p._verify_deployment(at)
    require(life['predecessor_controller'] is None, 'Checkpoint requires original deployment history')
    lp,royalties=p._admitted(at);emitters=engine.check_profile(p,at)
    if version==2:
        from frontend_api.earnings_exact_lp import ExactReplay
        model=ExactReplay(header['timestamp'],track_all=True)
    else:model=Replay(header['timestamp'],track_all=True)
    model.begin(emitters,lp,royalties,fee_intake_version=p.fee_intake_version,royalty_settlement_version=royalty_profile(p))
    history=engine.history_snapshot(p,header,at,lp,royalties,consumer=model,extra_emitters=tuple(emitters.values()))
    model.finish()
    require(not model.frozen and not model.retired and not model.royalty_custody and not model.custody_ids,
            'Canonical or historical external-custody checkpoint is unsupported')
    engine.reconcile(p,model,at,lp,royalties,history.provenance['minted_count'], life)
    reconcile_accounts(engine,p,model,at,lp,royalties,history)
    # Historical blocks need canonical/depth checks, not the live UI max-age rule.
    require(p._header(hex(number))==header,'Checkpoint anchor changed during construction')
    final=confirmed_head(p)
    require(number<=final['number'],'Checkpoint confirmation depth retreated')
    engine.finish_checkpoint()
    state=dict(shared={name:getattr(model,name) for name in SHARED},
        accounts=model.accounts,
        collection={k:v for k,v in model.totals.items() if k[0] in COLLECTION},
        emitters=emitters,lp_assets=sorted(lp),royalty_assets=sorted(royalties),
        history=dict(owners=dict(history.owners),claims=dict(history.claims),
            conversions={k:(*v[:3],dict(v[3])) for k,v in history.conversions.items()},
            lp_conversions={k:(*v[:3],dict(v[3])) for k,v in history.lp_conversions.items()},
            provenance=dict(history.provenance)))
    if version==2:
        from frontend_api.earnings_checkpoint_v2 import capture
        state['exact_lp']=capture(model)
    encoded=encode(state)
    # Apply the reader's exact grammar/node/depth limits before publication.
    # Successful economic replay alone must not produce an unreadable artifact.
    Checkpoint._validate(decode(encoded),header,engine)
    require(source_identity(version)==sources, 'Checkpoint semantic source changed during construction')
    payload=dict(schema=version,sources=sources,identity=encode(bound),anchor=encode(header),
                 state=encoded,previous_sha256=None if engine.checkpoint is None else engine.checkpoint.digest)
    raw=(json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode('utf-8')
    require(len(raw)<=MAX_BYTES,'Checkpoint exceeds the reviewed artifact size bound')
    return raw



def reconcile_accounts(engine,p,model,at,lp,royalties,history,*,paid_history=None):
    """Reconcile every NFT; an explicit lineage book includes each local payout once."""
    if p.accounting_version == 7 and getattr(p, 'wallet_read_batch', 0) == 1:
        from frontend_api.canonical_cache import require_independent_scope, scope
        from frontend_api.earnings import _PaidRoyalties
        from frontend_api.read_batch import ACCOUNTS_PER_BATCH, MAX_IDS, MAX_ROYALTY_ASSETS, prefetch_accounts
        require_independent_scope()
        chunk_size = MAX_IDS // ACCOUNTS_PER_BATCH * ACCOUNTS_PER_BATCH
        currencies = tuple(sorted(royalties))
        for offset in range(0, len(model.mints), chunk_size):
            checkpoint()
            selected = tuple(enumerate(model.mints[offset:offset+chunk_size], offset+1))
            identifiers = tuple(sorted(i for _, i in selected))
            with scope(p):
                # Each constructor still has at most3NFTs/four currencies and
                #24M gas. A complete15NFT/all-currency group stays well inside
                # the existing8MiB cache; scope exit frees only finished work.
                for start in range(0, max(1, len(currencies)), MAX_ROYALTY_ASSETS):
                    prefetch_accounts(p, at, identifiers, lp, currencies[start:start+MAX_ROYALTY_ASSETS])
                context = _PaidRoyalties(p, model, at)
                _reconcile_accounts(engine,p,model,at,lp,royalties,history,paid_history=paid_history,
                                    selected=selected,royalty_context=context)
        return
    _reconcile_accounts(engine,p,model,at,lp,royalties,history,paid_history=paid_history)


def _reconcile_accounts(engine,p,model,at,lp,royalties,history,*,paid_history=None,
                        selected=None,royalty_context=None):
    """Original per-NFT assertions, optionally fed by one finite raw group."""
    paid_history=history if paid_history is None else paid_history
    for ordinal,i in (enumerate(model.mints,1) if selected is None else selected):
        checkpoint()
        require(p._addr('nft','ownerOf(uint256)',i,block=at)==history.owners[i] and
                p._uint('nft','mintOrdinalOf(uint256)',i,block=at)==ordinal and
                p._uint('nft','tokenAtOrdinal(uint256)',ordinal,block=at)==i,
                'Checkpoint NFT identity or ownership differs from chain')
        if getattr(p, 'mint_integration_version', 1) == 3:
            from frontend_api.fixed_artwork import verify_traits
            verify_traits(p, i, ordinal, at)
        bucket,shares=model.shares.get(i,(0,0))
        require(p._uint('vault','sharesOf(uint256)',i,block=at)==shares and
                p._uint('vault','nftBucket(uint256)',i,block=at)==bucket and
                p._uint('royalties','weightOf(uint256)',i,block=at)==model.weights.get(i,0),
                'Checkpoint NFT rights differ from chain')
        if p.accounting_version==7:
            require(p._uint('rewards','rewardBucket(uint256)',i,block=at)==bucket,
                    'Checkpoint exact NFT LP bucket differs from chain')
            for asset in lp:
                actual=tuple(int(w,16) for w in p._call(p.contracts['rewards'].address,
                    'claimableComponents(uint256,address)',i,asset,block=at,words=2))
                require(actual==model.components(i,asset),'Checkpoint exact NFT LP components differ from chain')
        if royalty_profile(p) == 4:
            require(p._uint('royalties','ticketStart(uint256)',i,block=at)==(model.ticket_offsets[i]+1 if i in model.weights else 0),
                    'Checkpoint exact NFT tickets differ from chain')
        financial=dict(previously_claimed={'assets':paid_history.claimed(i,set(engine.descriptors))},
            lp_conversions=conversion_report(paid_history.lp_conversions,i,engine.descriptors,{}),
            royalty_conversions=conversion_report(paid_history.conversions,i,engine.descriptors,{}))
        account=SimpleNamespace(nft_id=i,totals=model.account_totals[i],scaled=model.accounts[i],
                                cohorts=model.cohorts,weights=model.weights,
                                activation_order=model.activation_order,royalty_opening=model.royalty_opening,
                                initial_royalty_allocations=model.initial_royalty_allocations,
                                ticket_offsets=model.ticket_offsets,royalty_cursors=model.royalty_cursors)
        if royalty_context is None:
            engine.check_paid(p,account,financial,at,lp,royalties)
        else:
            engine.check_paid(p,account,financial,at,lp,royalties,royalty_context=royalty_context)


def confirmed_head(p):
    # A historical construction is not a live user quote. Use fresh head/depth
    # checks without installing the HTTP UI snapshot expiry on this offline job.
    # The explicit build budget (or any stricter outer budget) still applies.
    from frontend_api.service import _quantity
    require(p.rpc.call('eth_chainId',[])==p.chain, 'Checkpoint RPC chain changed')
    safe=_quantity(p.rpc.call('eth_blockNumber',[]))-p.confirmations+1
    require(safe>=p.start and p._header(hex(p.start))['hash']==p.start_hash,
            'Checkpoint deployment anchor/depth changed')
    header=p._header(hex(safe))
    require(header['number']==safe, 'Checkpoint confirmed header is misnumbered')
    p._fresh(header)
    return header


def publish_candidate(path, raw):
    """Atomic exclusive hard-link publication; an existing artifact is never replaced."""
    target=Path(path)
    fd,name=tempfile.mkstemp(prefix='.'+target.name+'.',suffix='.partial',dir=target.parent)
    temporary=Path(name)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        os.link(temporary,target)  # Atomic create-if-absent on supported filesystems.
        if hasattr(os,'O_DIRECTORY'):
            directory=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(directory)
            finally:os.close(directory)
    finally:
        temporary.unlink(missing_ok=True)
    return hashlib.sha256(raw).hexdigest()
