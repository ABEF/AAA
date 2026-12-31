"""Archive and reconcile one direct V12 metadata refresh. No watcher state writes."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import runpy
import sys
import time

HERE = Path(__file__).resolve().parent
RECEIPT = HERE / 'watcher_receipt.py'
RECEIPT_PIN = 'b6f77eddec9efa57795e6b6a9f865bc050be6d8ff9cae8a9a2b8d813bd062dc6'


class Stop(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Stop(reason)


def request(p, release, observation, sender, transaction):
    """Keep only one reviewed lifecycle2 payload, never the keeper's other state."""
    from keeper.monitor import Keeper, rpc_hash
    from zzz_ops.abi import address

    require((p.chain, p.mint_integration_version, p.accounting_version, p.custody_version)
            == (4663, 3, 7, 5) and p.max_age <= 120, 'profile')
    require(set(observation) == {'identity', 'first_ordinal', 'last_ordinal', 'maximum_age',
                                'observed_number', 'observed_hash', 'records'}, 'observation')
    ident = observation['identity']
    identity = dict(chain_id=p.chain, controller=p.contracts['access'].address,
                    nft=p.contracts['nft'].address, metadata_lifecycle_version=2,
                    renderer=address(ident['renderer']),
                    renderer_code_hash=rpc_hash(ident['renderer_code_hash'], 'renderer'))
    require(ident == identity and type(ident['metadata_lifecycle_version']) is int
            and type(ident['chain_id']) is int, 'watcher_identity')
    # Borrow only pure schema validation, never initialize a writer or its journal.
    class Schema:
        accounting_version = 7
        metadata_lifecycle_version = 2
        state = {'metadata_refresh': {'identity': identity}}
        _metadata_hash = staticmethod(Keeper._metadata_hash)
        _validate_metadata_record = Keeper._validate_metadata_record

    Keeper._validate_metadata_payload(Schema(), observation)
    require(observation['observed_number'] >= p.start and
            rpc_hash(observation['observed_hash'], 'observation') == observation['observed_hash'],
            'observation_anchor')
    for row in observation['records']:
        require(set(row) == {'ordinal', 'token_id', 'available', 'traits_ready', 'stage',
                             'lifecycle_fingerprint'} and row['traits_ready'], 'record')
    return dict(schema=1, kind='saved_direct_refresh', manifest_sha256=release,
                read_config_sha256=p.identity, sender=address(sender),
                transaction=rpc_hash(transaction, 'transaction'), observation=observation)


def fingerprints(p, identity, block_hash, token_ids):
    """Read the exact immutable renderer at a canonical hash, without a latest fallback."""
    from zzz_ops.abi import keccak256

    tag = dict(blockHash=block_hash, requireCanonical=True)
    nft = identity['nft']
    renderer = identity['renderer']
    for target, expected in ((nft, p.contracts['nft'].code_hash),
                             (renderer, identity['renderer_code_hash'])):
        code = p.rpc.call('eth_getCode', [target, tag])
        require(isinstance(code, str) and len(code) <= 49154 and
                re.fullmatch('0x(?:[a-fA-F0-9]{2})+', code) and
                '0x' + keccak256(bytes.fromhex(code[2:])).hex() == expected, 'runtime')

    def word(target, sig, *args):
        return int(p._call(target, sig, *args, block=tag)[0], 16)

    require(word(nft, 'metadataRenderer()') == int(renderer, 16) and
            word(renderer, 'access()') == int(identity['controller'], 16) and
            word(renderer, 'METADATA_LIFECYCLE_VERSION()') == 2, 'renderer_binding')
    return [f'0x{word(renderer, "metadataLifecycleFingerprint(uint256)", int(t)):064x}'
            for t in token_ids]


def reconcile(config, p, saved, pin, *, rpc=None, clock=time.time):
    from zzz_ops.work_budget import request_scope

    require(hashlib.sha256(RECEIPT.read_bytes()).hexdigest() == RECEIPT_PIN, 'receipt_checker')
    verify = runpy.run_path(str(RECEIPT))['verify']
    o = saved['observation']
    with request_scope():
        receipt = verify(config, saved['transaction'], saved['sender'], o['first_ordinal'],
                         o['last_ordinal'], rpc=rpc, clock=clock)
        anchor, head, _ = p._snapshot()
        observed = o['observed_number']
        require(receipt['read_config_sha256'] == p.identity and
                observed <= receipt['block'] <= anchor['number'] and
                anchor['number'] >= receipt['confirmed_anchor']['number'], 'anchor_order')
        ids = receipt['token_ids']
        require(ids == [r['token_id'] for r in o['records']], 'changed_inventory')
        samples = {}
        for block_hash in (o['observed_hash'], receipt['block_hash'], anchor['hash']):
            if block_hash not in samples:
                samples[block_hash] = fingerprints(p, o['identity'], block_hash, ids)
        before, at_event, current = (samples[h] for h in
                                     (o['observed_hash'], receipt['block_hash'], anchor['hash']))
        require(before == [r['lifecycle_fingerprint'] for r in o['records']], 'observation_mismatch')
        for number, expected in ((observed, o['observed_hash']),
                                 (receipt['block'], receipt['block_hash'])):
            require(p._header(hex(number))['hash'] == expected, 'canonical_anchor')
        p._finish(receipt['confirmed_anchor'])
        from keeper.monitor import rpc_quantity
        head = max(head, rpc_quantity(p.rpc.call('eth_blockNumber', []), 'head'))
        p._finish(anchor)
        changed = lambda left, right: [i for i, (a, b) in
                                       enumerate(zip(left, right, strict=True), o['first_ordinal']) if a != b]
        expired = head - observed > o['maximum_age']
        after = changed(at_event, current)
        return dict(schema=1, kind='direct_refresh_review', saved_sha256=pin,
                    manifest_sha256=saved['manifest_sha256'], receipt=receipt,
                    review_anchor=anchor, age_checked_head=head, observation_expired=expired,
                    at_event=at_event, at_review=current, changed_by_event=changed(before, at_event),
                    rescan_ordinals=list(range(o['first_ordinal'], o['last_ordinal']+1)) if expired else after,
                    changed_after_event=after, marketplace_verified=False,
                    checkpoint_authorized=False, ready_for_submission=False)


def execute(args, *, rpc=None, clock=time.time):
    sys.path.insert(0, str(HERE.parent / 'popl-integration'))
    import bundle
    version = bundle.admit(args.capsule)
    from frontend_api.service import Projection
    from zzz_ops import operator_review as offline
    from zzz_ops.manual_lp_review import write_exclusive

    require(not os.path.lexists(args.output), 'existing_output')
    config = offline.load(args.read_config)
    p = Projection(config, rpc=rpc, clock=clock)
    if args.action == 'save':
        result = request(p, version['release'], offline.load(args.observation), args.sender, args.tx)
    else:
        with args.saved.open('rb') as f:
            raw = f.read(offline.MAX_DOCUMENT + 1)
        require(offline.digest(raw) == args.saved_sha256, 'saved_digest')
        saved = offline.decode(raw)
        expected = request(p, version['release'], saved['observation'], saved['sender'], saved['transaction'])
        require(raw == offline.canonical(expected) + b'\n', 'saved_identity')
        result = reconcile(config, p, saved, args.saved_sha256, rpc=rpc, clock=clock)
    bundle.sources(args.capsule)
    raw = offline.canonical(result) + b'\n'
    require(len(raw) <= offline.MAX_DOCUMENT, 'document_size')
    write_exclusive(args.output, raw)
    return offline.digest(raw)


def main():
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    actions = cli.add_subparsers(dest='action', required=True)
    save = actions.add_parser('save', allow_abbrev=False)
    recover = actions.add_parser('recover', allow_abbrev=False)
    for sub in (save, recover):
        for name in ('capsule', 'read-config', 'output'):
            sub.add_argument('--'+name, type=Path, required=True)
    save.add_argument('--observation', type=Path, required=True)
    save.add_argument('--sender', required=True)
    save.add_argument('--tx', required=True)
    recover.add_argument('--saved', type=Path, required=True)
    recover.add_argument('--saved-sha256', required=True)
    try:
        print(execute(cli.parse_args()))
    except Exception as exc:
        print(str(exc) if isinstance(exc, Stop) else 'incomplete_review', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
