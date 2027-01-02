"""Compare a private OpenSea Get NFT body with two pinned RC1 observations.

No network, refresh, automatic matching of rewritten CDN URLs or readiness grant.
Use the operator guide for the confirmation and capture procedure.
"""
from argparse import ArgumentParser
import base64
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
ORDER = '39db3d009bcd627c96871194dccf3ccf817cc15987f207add1ddf4d7ab1560cd'
CONTENT = 'fcd205e443869eb4a94670b72a5f2602d5af40427e187d135e93efbcb1a204d1'
PREFIX = 'data:application/json;base64,'


class Hold(Exception):
    """Fixed diagnostic codes. Never echo user-controlled metadata."""


def need(ok):
    if not ok:
        raise ValueError('input')


def check(ok, reason):
    if not ok:
        raise Hold(reason)


def pinned(file, expected):
    need(file.is_file() and not file.is_symlink() and file.stat().st_nlink==1)
    with file.open('rb') as handle:
        raw = handle.read((1<<20)+1)
    need(0<len(raw)<=1<<20 and sha256(raw).hexdigest()==expected)
    return raw


def unique(pairs):
    result = dict(pairs)
    need(len(result)==len(pairs))
    return result


def decode(raw):
    def invalid(_):
        raise ValueError('nonfinite')
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=invalid)


def natural(n):
    need(type(n) is int and 0<n<1<<64)
    return n


def traits(items):
    need(type(items) is list and 1<=len(items)<=32)
    pairs = []
    for row in items:
        key, value = row['trait_type'], row['value']
        need(type(key) is str and 0<len(key)<=64 and type(value) in (str,int))
        pairs.append((key,value))
    return unique(pairs)


def address(text):
    need(type(text) is str and re.fullmatch('0x[0-9A-Fa-f]{40}',text) and int(text,16))
    return text.lower()


def expected(record, token, slot, cid):
    need(set(record)=={'number','hash','timestamp','evm_number','token_uri',
                       'token_at_ordinal','mint_ordinal_of'})
    # Some rollups return the parent block number to Solidity. Pin both independently.
    natural(record['number'])
    height = natural(record['evm_number'])
    check(record['token_at_ordinal']==token and
          natural(record['mint_ordinal_of'])==int(slot['mint_ordinal']), 'ordinal_binding')
    stamp = natural(record['timestamp'])
    need(re.fullmatch('0x[a-f0-9]{64}',record['hash']) and int(record['hash'],16))
    uri = record['token_uri']
    need(uri.startswith(PREFIX) and len(uri)<65536)
    data = decode(base64.b64decode(uri[len(PREFIX):],validate=True))
    check(type(data['metadata_schema']) is int and data['metadata_schema']==2 and
          natural(data['metadata_snapshot_block'])==height and
          natural(data['metadata_snapshot_timestamp'])==stamp,'anchor_mismatch')
    check(type(data['canonical_state']) is int and data['canonical_state']==0 and
          data['replacement_preparing'] is False and data['successor_controller'] is None and
          data['successor_nft'] is None,'review_replacement')
    need(data['name']=='PoPL #'+token and isinstance(data['description'],str) and data['description'])
    values = traits(data['attributes'])
    stage, label = values['Evolution'],values['Lifecycle']
    check(values['Rarity']==slot['rarity'] and
          values['NFT-sale royalty weight']==int(slot['royalty_weight_after_activation']),'assignment')
    need(stage in ('Dormant','Activated','Enhanced','Singularity','Valuation unavailable','LP exited'))
    suffix = 'activated' if stage in ('Valuation unavailable','LP exited') else stage.lower()
    image = cid+'/'+slot['artwork_base']+'-'+suffix+'.svg'
    check(data['image']=='ipfs://'+image,'root_or_filename')
    dormant, exited, unavailable = stage=='Dormant', stage=='LP exited', stage=='Valuation unavailable'
    phase = data['collection_exit_phase']
    need(type(phase) is int and 0<=phase<=3)
    check(data['royalty_activated'] is (not dormant) and data['lp_exited'] is exited and
          data['valuation_available'] is (not unavailable) and data['collection_lp_exit_started'] is bool(phase)
          and data['activation_closed'] is bool(phase), 'state_flags')
    if dormant:
        allowed = {'Activation closed' if phase else 'Awaiting activation'}
    elif exited:
        allowed = {'LP exited'} if phase else set()
    elif phase:
        allowed = {'LP exit in progress'} if phase==1 else set()
    else:
        allowed = {'Operating','LP parked'} if unavailable else {'Operating'}
    check(label in allowed,'lifecycle')
    mark = data['lp_value_usd_18']
    if unavailable:
        check(mark is None,'unavailable_mark')
    else:
        need(type(mark) is str and re.fullmatch(r'0|[1-9][0-9]{0,77}',mark) and int(mark)<1<<256)
        check(not (dormant or exited) or mark=='0','unexpected_mark')
    status = data['principal_return_status']
    allowed = ({'not_applicable'} if dormant else {'not_started'} if not phase else
               {'awaiting_allocation'} if phase==1 else
               {'awaiting_allocation','zero_entitlement','allocated_pending_readiness'} if phase==2 else
               {'payable','paid','zero_entitlement'})
    check(status in allowed and data['principal_paid'] is (status=='paid') and
          data['principal_allocated'] is (status in {'allocated_pending_readiness','zero_entitlement','payable','paid'}),
          'settlement')
    return (data['name'],data['description'],image,values,phase,status)


def review(record, reply, gateway=None):
    if gateway is not None:
        need(len(gateway)<=253 and '.' in gateway and all(re.fullmatch(
            '[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',part) for part in gateway.split('.')))
    need(set(record)=={'schema','chain_id','contract','identifier','ordinal','path','http_status',
                       'observed_at','before','after'})
    need(natural(record['schema'])==2 and natural(record['chain_id'])==4663)
    addr = address(record['contract'])
    token = record['identifier']
    need(re.fullmatch('[1-9][0-9]{0,77}',token) and int(token)<1<<256)
    n = natural(record['ordinal'])
    need(n<=1000 and record['path']==f'/api/v2/chain/robinhood/contract/{addr}/nfts/{token}')
    check(natural(record['http_status'])==200,'request_failed')
    before, after = record['before'],record['after']
    order = pinned(ROOT/'evidence/v12-sale-content-20261213/ORDER.csv',ORDER)
    slot = list(csv.DictReader(order.decode('ascii').splitlines()))[n-1]
    need(slot['mint_ordinal']==str(n))
    cid = decode(pinned(ROOT/'evidence/v12-delivery-20261216/CAR.json',CONTENT))['cid']
    left = expected(before,token,slot,cid)
    right = expected(after,token,slot,cid)
    check(before['evm_number']<=after['evm_number'] and
          before['number']<after['number'] and before['hash']!=after['hash'] and
          before['timestamp']<=natural(record['observed_at'])<=after['timestamp'],'repeat_capture')
    check(left==right,'changed_during_capture')
    name, description, file, attributes, _, _ = left
    nft = reply['nft']
    check(address(nft['contract'])==addr and nft['identifier']==token and
          nft['token_standard']=='erc721','wrong_nft')
    for obj in (nft,reply):
        if 'chain' in obj:
            check(obj['chain']=='robinhood','wrong_network')
    check({'is_disabled','is_nsfw'}<=nft.keys(),'listing_unknown')
    check(nft['is_disabled'] is False and nft['is_nsfw'] is False, 'restricted_listing')
    check(nft['name']==name and nft['description']==description,'stale_description')
    check(traits(nft['traits'])==attributes,'stale_traits')
    url = nft['image_url']
    # Compare exact source paths only. No fetching, redirects, escapes or guessed CDN aliases.
    check(isinstance(url,str) and (url=='ipfs://'+file or
          gateway is not None and url==f'https://{gateway}/ipfs/{file}'), 'review_image')
    return 'display_fields_match'


class Parser(ArgumentParser):
    def error(self, message):
        self.exit(1,'Invalid arguments. See --help.\n')


def main():
    parser = Parser(description=__doc__,allow_abbrev=False)
    for name in ('record','response'):
        parser.add_argument('--'+name,required=True,type=Path)
        parser.add_argument('--'+name+'-sha256',required=True)
    parser.add_argument('--gateway',help='Optional independently reviewed HTTPS hostname for /ipfs/ paths')
    a = parser.parse_args()
    try:
        record = decode(pinned(a.record,a.record_sha256))
        raw = pinned(a.response,a.response_sha256)
        need(a.response_sha256!=a.record_sha256)
        status = review(record,decode(raw),a.gateway)
    except Hold as hold:
        status = str(hold)
    except Exception:
        print('Invalid pins, JSON, snapshot or unsupported response. Preserve the capture.',file=sys.stderr)
        return 1
    print(json.dumps(dict(result=status,offline_only=True,origin_verified=False,
                          image_bytes_verified=False,marketplace_approved=False),sort_keys=True))
    return 0 if status=='display_fields_match' else 2


if __name__=='__main__':
    raise SystemExit(main())
