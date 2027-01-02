"""Reconcile RC1 holder inventory and transfer permissions across a cutover.

This is an offline comparison of separately reviewed and pinned observations.
No consent, escrow compatibility, chain finality, log completeness or funding
can be inferred from matching files. Never authorizes either transition.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from zzz_ops import holder_approvals as grants
from zzz_ops import holder_preflight as inventory

ORDER = '0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646'
MIB = 1 << 20


class Hold(ValueError):
    """Fixed labels only. Prevent errors exposing private addresses, files or IDs."""


def check(ok, code):
    if not ok:
        raise Hold(code)


def require(ok):
    if not ok:
        raise ValueError('input')


def unique(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result))
    return result


def invalid(_):
    raise ValueError('number')


def load(path, expected, remaining):
    require(type(expected) is str and re.fullmatch('[a-f0-9]{64}', expected))
    info = path.lstat()
    limit = min(2*MIB, remaining[0])
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 < info.st_size <= limit
            and path.absolute() == path.resolve(strict=True))
    with path.open('rb') as handle:
        raw = handle.read(limit+1)
    require(len(raw) == info.st_size and sha256(raw).hexdigest() == expected)
    remaining[0] -= len(raw)
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=unique, parse_float=invalid,
                       parse_constant=invalid)
    require(type(value) is dict)
    return value


def inputs(path, pin):
    manifest = load(path, pin, [2*MIB])
    seen = {path.name.casefold()}

    def item(ref, remaining):
        require(type(ref) is dict and set(ref) == {'file','sha256'})
        name = ref['file']
        require(type(name) is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,121}\.json', name)
                and name.casefold() not in seen and not re.fullmatch(
                    r'con|prn|aux|nul|com\d|lpt\d', name.split('.')[0], re.I))
        seen.add(name.casefold())
        return load(path.parent/name, ref['sha256'], remaining)

    require(set(manifest) == {'schema','operation','chain_id','source_creation','destination_creation',
            'planning_snapshot','frozen_snapshot','final_snapshot','planning','frozen','approvals',
            'history','corroborating_history'})
    require(type(manifest['schema']) is int and manifest['schema']==1 and
            manifest['operation'] in ('commit','finishAbort') and type(manifest['chain_id']) is int and
            manifest['chain_id'] in (4663,31337))
    for label in ('planning_snapshot','frozen_snapshot','final_snapshot'):
        require(re.fullmatch('[a-f0-9]{64}', manifest[label]))
    for key in ('source_creation','destination_creation'):
        inventory.integer(manifest[key],1)
    for name in ('history','corroborating_history'):
        manifest[name] = item(manifest[name],[2*MIB])
    remaining = [16*MIB]
    for name in ('planning','frozen','approvals'):
        files = manifest[name]
        require(type(files) is list and 1 <= len(files) <= 1000)
        manifest[name] = [item(ref,remaining) for ref in files]
    return manifest


def closed(kind, compare):
    try:
        return compare()
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,AttributeError):
        raise Hold(kind) from None


def indexed(pages):
    """Each scanner has independently checked completeness and uniqueness."""
    return {row['ordinal']:(row['token_id'],row['owner'],page['owners'][row['owner']])
            for page in pages for row in page['rows']}


def compare_holders(prior, latest, stage):
    check(prior.keys()==latest.keys(), stage+'_supply')
    for ordinal,(token,owner,info) in prior.items():
        new_token,new_owner,new_info = latest[ordinal]
        check(token==new_token,stage+'_token')
        check(owner==new_owner,stage+'_owner')
        check(inventory.digest(info)==inventory.digest(new_info),stage+'_owner_code')


def same_peers(prior, latest):
    check(prior['minimum_confirmations'] <= latest['minimum_confirmations'], 'weaker_depth')
    for side in ('source','destination'):
        peer = prior[side]
        if peer is not None:
            for field in ('nft','controller','coordinator','runtime_hashes','schema','deployment',
                          'artwork_order','artwork_profile'):
                check(peer[field]==latest[side][field], 'peer_changed')


def compare(m):
    aborting = m['operation']=='finishAbort'
    initial = closed('planning_inventory',lambda:inventory.summarize(m['planning']))
    frozen = closed('frozen_inventory',lambda:inventory.summarize(m['frozen']))
    check(initial['complete'] and frozen['complete'], 'missing_inventory_ordinals')
    plan, stop = initial['snapshot'],frozen['snapshot']
    end = m['approvals'][0]['inventory']['snapshot']
    for snap,key in ((plan,'planning'),(stop,'frozen'),(end,'final')):
        check(inventory.digest(snap)==m[key+'_snapshot'],key+'_snapshot')
        check(snap['chain_id']==m['chain_id'] and snap['source']['artwork_order']==ORDER,
              'chain_or_order')
    check(plan['source']['canonical_state']==0 and stop['source']['canonical_state']==1 and
          end['source']['canonical_state']==1 and stop['destination'] and end['destination'],
          'frozen_pair_required')
    check(plan['block_number'] < stop['block_number'] and plan['block_hash'] != stop['block_hash']
          and plan['timestamp']<=stop['timestamp'],'planning_order')
    same_peers(plan,stop)
    if plan['source']['preparation_active']:
        check(plan['source']['preparation_hash']==stop['source']['preparation_hash'],'changed_notice')
    earliest = min(m['source_creation'],m['destination_creation'])
    check(0 < m['source_creation'] <= plan['block_number'] and
          m['destination_creation'] <= (stop if plan['destination'] is None else plan)['block_number'],
          'creation_height')
    for key in ('history','corroborating_history'):
        record = m[key]
        check(record['first_block']==earliest,'history_start')
        closed('history_replay',lambda:grants.replay(record,end))
        created = {end[side]['nft']:m[side+'_creation'] for side in ('source','destination')}
        for row in record['events']:
            check(int(row['blockNumber'],16)>=created[row['address'].lower()],'precreation_grant')
    check(inventory.digest(m['history'])==inventory.digest(m['corroborating_history']),
          'history_disagreement')
    review = closed('approval_slices',lambda:grants.summarize(m['approvals'],m['history'],aborting=aborting))
    check(review['inventory']['complete'], 'missing_permission_ordinals')
    # A header or complete NFT scan does not prove that the destination
    # finished the import. Commit requires phase 2, even if all IDs exist.
    count = end['minted_count']
    phases = end['source']['phase'],end['destination']['phase']
    if aborting:
        check(phases==(6,7) and stop['block_number'] < end['block_number'] and
              stop['block_hash'] != end['block_hash'] and plan['block_hash']!=end['block_hash'] and
              stop['timestamp']<=end['timestamp'],'abort_sequence')
        same_peers(stop,end)
        check(stop['source']['handoff_id']==end['source']['handoff_id'] and
              stop['source']['preparation_hash']==end['source']['preparation_hash'],'changed_attempt')
        if stop['destination']['phase']==2:
            check(review['import_cursor']==count+1,'cancelled_import_regressed')
    else:
        check(phases==(1,2) and review['import_cursor']==count+1,'import_incomplete')
        check(m['final_snapshot']==m['frozen_snapshot'],'mixed_commit_anchors')
    # Only one inventory per operator part group. grants.summarize has
    # already required identical inventory and complete parts for that group.
    current = indexed([p['inventory'] for p in m['approvals'] if p['part']==1])
    locked = indexed(m['frozen'])
    compare_holders(locked,current,'after_freeze')
    compare_holders(indexed(m['planning']),locked,'before_freeze')
    holds=[]
    if not count:
        holds.append('empty_collection')
    if review['inventory']['unresolved_contract_holders']:
        holds.append('owner_release_review')
    if review['per_token']:
        holds.append('token_grants')
    if review['collection_wide']:
        holds.append('operator_grants')
    return dict(result='review_holds' if holds else 'files_match',holds=holds,operation=m['operation'],
                minted=count,imported=review['imported_nfts'],events=review['events_seen'],
                owners=len({v[1] for v in current.values()}),
                flagged_owners=len(review['inventory']['unresolved_contract_holders']),
                token_grants=len(review['per_token']),operator_grants=len(review['collection_wide']))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1,'Invalid arguments. See --help.\n')


def main():
    parser = Parser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--review',type=Path,required=True)
    parser.add_argument('--review-sha256',required=True)
    args = parser.parse_args()
    try:
        require(sys.flags.isolated and sys.flags.dont_write_bytecode)
        result = compare(inputs(args.review,args.review_sha256))
    except Hold as exc:
        result = dict(result='review_holds',holds=[str(exc)])
    except Exception:
        print('Invalid review inputs or pins. Preserve the originals.',file=sys.stderr)
        return 1
    result.update(review_sha256=args.review_sha256,offline_only=True,release_approved=False,
                  history_complete_verified=False,canonical_state_verified=False,funding_verified=False)
    print(json.dumps(result,sort_keys=True))
    return 2 if result['holds'] else 0


if __name__=='__main__':
    raise SystemExit(main())
