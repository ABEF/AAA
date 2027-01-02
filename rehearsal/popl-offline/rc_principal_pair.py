"""Capture adjacent, confirmed RC1 principal inventories for a Safe receipt.

Read-only. A pair is evidence for an independent settlement check, never a
retry decision. The old operator package and all service inputs stay intact.
"""
from argparse import ArgumentParser
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys
import time
from types import SimpleNamespace


CLEAN = '3cf57a12860d1c9293d2472f6fc2673c5980e960fe34fc06f9114b03b716691d'
PACKAGE = '2d12f292b02f870010370c3e9858b8eef57436b87fbde2d035f0d64481718dea'
PROFILE = 'static_page_arbsys_1'
FIELDS = ['mint_ordinal','token_id','current_owner','bucket_index','shares',
          'eth_wei','zzz_raw','status']


class PairHold(ValueError):
    """Only these fixed codes may be printed by the capture command."""


def require(ok, code):
    if not ok:
        raise PairHold(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(root):
    tool = Path(__file__).resolve().parents[1]/'popl-complete/clean.py'
    require(sha(tool.read_bytes()) == CLEAN, 'reviewer_changed')
    clean = runpy.run_path(str(tool))
    root = clean['check_directory'](root)
    manifest = json.loads(clean['checked'](root/'PRINCIPAL.json', PACKAGE))
    require(manifest['principal_read_profile'] == PROFILE, 'helper_identity')
    files = {'service/'+k:v for k,v in manifest['service_sha256'].items()}
    clean['verify_tree'](root, {**files, 'PRINCIPAL.json':PACKAGE})
    return root/'service'


def load(root):
    service = verify(root)
    m = runpy.run_path(str(service/'scripts/reconcile-principal.py'))
    for key, module in tuple(sys.modules.items()):
        if key.partition('.')[0] in ('frontend_api','keeper','zzz_ops'):
            require(Path(module.__file__).resolve().is_relative_to(service), 'module_origin')
    return SimpleNamespace(**m)


def page(r):
    return r.request_scope(r.Budget(seconds=r.MAX_SECONDS, calls=r.MAX_CALLS, posts=3072))


def anchors(r, p, governance, txid, inclusion):
    """Use the exact inclusion slot, not the timestamp or a head-minus-one guess."""
    for h in (txid, inclusion):
        require(re.fullmatch('0x[0-9a-f]{64}', h) and int(h,16), 'invalid_pin')
    receipt = p.rpc.call('eth_getTransactionReceipt', [txid])
    require(type(receipt) is dict and receipt['transactionHash'] == txid
            and receipt['blockHash'] == inclusion and receipt['to'] == governance
            and receipt['status'] == '0x1', 'receipt_disagrees')
    height = r.rpc_quantity(receipt['blockNumber'], 'receipt height')
    index = r.rpc_quantity(receipt['transactionIndex'], 'receipt slot')
    require(p.start < height < 1<<63 and receipt['transactionIndex'] == hex(index), 'receipt_bounds')
    raw = p.rpc.call('eth_getBlockByNumber', [hex(height), False])
    parent = r.rpc_hash(raw['parentHash'], 'parent')
    require(parent != inclusion and int(parent,16) and raw['parentHash'] == parent
            and raw['number'] == receipt['blockNumber'] == hex(height) and raw['hash'] == inclusion
            and type(raw['transactions']) is list and index < len(raw['transactions'])
            and raw['transactions'][index] == txid and raw['transactions'].count(txid) == 1,
            'receipt_ancestry')
    first = p._snapshot_at(height-1, parent)[0]
    last = p._snapshot_at(height, inclusion)[0]
    require(p._decode_header(hex(height), raw) == last and
            first['timestamp'] <= last['timestamp'], 'header_disagrees')
    return first, last, index, sha(r.serialize(receipt))


def inventory(r, p, policy, source_pin, gov, header, guard):
    """Retain the Ready ledger checks, per-page budget and full ordinal decoder."""
    def renew():
        guard()
        anchored, _, tag = p._snapshot_at(header['number'], header['hash'])
        require(anchored == header, 'anchor_changed')
        return tag

    with page(r):
        reader = r.ManagementReader(p, policy['extra_contracts'], renew())
        base = reader.ready_inventory(gov)
        require(base['governance_wallet_scope'] == 'ready_inventory_only'
                and base['governance_code'] != '0x', 'contract_governance_required')
        token = r.ex._asset(reader)
        require(token == base['fixed_zzz'], 'asset_disagrees')
        terminal, backing = r.ex._terminal(reader, 3, token)
        target = reader.targets['principal_exit']
        minted = terminal['minted_count']
        p._finish(header)
    rights = {}
    for first in range(1, minted+1, r.ex.MAX_BATCH):
        with page(r):
            require(renew() == reader.block, 'page_changed')
            end = min(first+r.ex.MAX_BATCH, minted+1)
            part = r.PrincipalPage(reader, header, first, end-first)
            for i in range(first, end):
                nft, row = r.read_ordinal(part, base, i, minted)
                require(nft not in rights, 'duplicate_token')
                rights[nft] = row
            part.finish()
            p._finish(header)
    with page(r):
        renew()
        r.reconcile_units(terminal, rights)
        index = {int(b['bucket']):i for i,b in enumerate(terminal['settlement_buckets'])}
        rows = [[item['ordinal'],str(n),item['owner'],index.get(item['bucket']),
                 str(item['shares']),*map(str,item['amounts']),item['status']] for n,item in rights.items()]
        report = dict(schema=2, kind='principal_inventory', ready_for_submission=False,
                      wallet_scope=base['governance_wallet_scope'], principal_read_profile=PROFILE,
                      chain=p.chain, block=header, valid_until=header['timestamp']+p.max_age,
                      governance=gov, migration=target, zzz=token, policy_sha256=r.digest(policy),
                      projection_sha256=p.identity, source_sha256=source_pin, terminal=terminal,
                      backing=backing, totals=dict(Counter(row[-1] for row in rows)), columns=FIELDS,
                      receipt_scope='supplied_direct_distributions_and_owner_claims_only',
                      outcome_columns=['mint_ordinal','event','recipient_at_payment'],
                      receipts=[], positions=rows)
        p._finish(header)
        report['pair_context'] = dict(nft=reader.targets['nft'], access=reader.targets['access'],
            origin=base['origin'], proxy_hash='0x'+r.keccak256(bytes.fromhex(base['governance_code'][2:])).hex())
        return report


def capture(r, p, policy, source_pin, gov, txid, inclusion, started, monotonic=time.monotonic):
    require((p.chain, p.accounting_version, p.custody_version, p.fee_intake_version) == (4663,7,5,1)
            and p.identity == policy['projection_sha256'] and 0 < p.max_age <= 120, 'projection_identity')
    roles = [v.address for v in p.contracts.values()]+[v['address'] for v in policy['extra_contracts'].values()]
    require(len(roles) == len(set(roles)), 'duplicate_role')
    with page(r):
        pair = anchors(r, p, gov, txid, inclusion)
    # Both captures share the earlier expiry. A slow read or clock reversal
    # cannot restart the window on the second ledger.
    expiry = pair[0]['timestamp'] + p.max_age
    deadline = min(started+p.max_age, monotonic()+expiry-p.clock())

    def guard():
        r.expire_at(expiry, p.clock)
        r.expire_at(deadline, monotonic)
        require(p.clock() < expiry and monotonic() < deadline, 'expired_pair')

    before, after = [inventory(r, p, policy, source_pin, gov, h, guard) for h in pair[:2]]
    require(all(before[k] == after[k] for k in ('migration','zzz','governance','principal_read_profile','pair_context'))
            and all(before['terminal'][k] == after['terminal'][k] for k in
                    ('minted_count','review_hash','settlement_buckets')), 'identity_changed')
    with page(r):
        guard()
        require(anchors(r, p, gov, txid, inclusion) == pair, 'receipt_changed')
        for header in pair[:2]:
            p._finish(header)
    return before, after, pair, guard


def save(r, folder, txid, result):
    before, after, pair, guard = result
    guard()
    folder.mkdir(mode=0o700, exist_ok=False)
    files = {}
    for name, book in (('parent.json',before),('included.json',after)):
        raw = r.serialize(book)
        r.write_exclusive(folder/name, raw)
        files[name] = sha(raw)
        require((folder/name).read_bytes() == raw, 'capture_changed')
    record = dict(schema=1, kind='principal_pair', chain=4663, inventory_sha256=files,
                  principal_package=PACKAGE, principal_read_profile=PROFILE,
                  transaction=txid, transaction_index=pair[2], rpc_receipt_sha256=pair[3],
                  parent=pair[0], inclusion=pair[1], valid_until=before['valid_until'],
                  settlement_verified=False, ready_for_submission=False)
    marker = r.serialize(record)
    guard()
    r.write_exclusive(folder/'PAIR.json', marker)
    return sha(marker)


def check_output(args):
    # Prevent a new capture from invalidating a verified assembly/package.
    dest = args.output.absolute()
    require(dest.parent.is_dir() and not dest.exists() and not dest.is_symlink()
            and dest == dest.resolve() and '.git' not in {part.lower() for part in dest.parts}
            and not any(dest.is_relative_to(root.resolve(strict=True))
                        for root in (args.package, args.fixed_artwork_source)), 'unsafe_output')


def main(args):
    check_output(args)
    r = load(args.package)
    catalog = r.offline.FixedArtworkCatalog(args.fixed_artwork_source, guarded_only=True)
    policy = r.offline.load(args.policy)
    gov, _ = r.validate_policy(policy, catalog)
    config = r.offline.load(args.read_config)
    started = time.monotonic()
    with page(r):
        p = r.Projection(config)
        r.validate_catalog_projection(p, catalog)
    result = capture(r, p, policy, catalog.source_snapshot_sha256, gov,
                     args.transaction, args.inclusion_hash, started)
    verify(args.package)
    check_output(args)
    return save(r, args.output, args.transaction, result)


if __name__ == '__main__':
    cli = ArgumentParser(allow_abbrev=False, description=__doc__)
    for name in ('package','fixed-artwork-source','read-config','policy','output'):
        cli.add_argument('--'+name, type=Path, required=True)
    cli.add_argument('--transaction', required=True)
    cli.add_argument('--inclusion-hash', required=True)
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        cli.error('Use python -I -B')
    try:
        print(json.dumps(dict(pair_sha256=main(cli.parse_args()), ready_for_submission=False)))
    except PairHold as exc:
        cli.exit(1,'No accepted pair ('+str(exc)+'). Keep partial files. No retry authorised.\n')
    except Exception:
        cli.exit(1,'No accepted pair. Preserve partial files and reconcile from reviewed evidence.\n')
