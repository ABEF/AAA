"""Exercise the offline marketplace comparator with explicitly synthetic GET bodies.

Reuse only the pinned RC1 renderer output. The lab URI root is deliberately
refused. Positive controls construct separate synthetic records at the CAR
root. No exercise here qualifies that root as deployed or indexed.
"""
from argparse import ArgumentParser
import base64
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REVIEW = '59cbbc723b87b6b835d18377065fc4e8480aa1d7cdc93d7d8a0e1c7f37c01397'
CAPTURE = '8b6769f1901ab4c66b25e1d93b04303e440f88f0fee63f7c64535d011223e6cc'


def digest(b):
    return sha256(b).hexdigest()


def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def need(ok):
    if not ok:
        raise ValueError('Observation comparison')


def run(a):
    tool = HERE/'rc_market_observation.py'
    need(digest(tool.read_bytes())==REVIEW and a.capture.stat().st_size<=65536)
    raw = a.capture.read_bytes()
    need(digest(raw)==CAPTURE)
    m = runpy.run_path(str(tool))
    car = m['ROOT']/'evidence/v12-delivery-20261216/CAR.json'
    cid = m['decode'](m['pinned'](car,m['CONTENT']))['cid']
    projected, passed, held = {}, [], []
    def observation(doc, n, prepare):
        token = doc['name'].removeprefix('PoPL #')
        contract = '0x'+'31'*20
        item = deepcopy(doc)
        if prepare:
            item['image']='ipfs://'+cid+'/'+doc['image'].split('/')[-1]
        height,stamp = item['metadata_snapshot_block'],item['metadata_snapshot_timestamp']
        def frame(i):
            data=dict(item,metadata_snapshot_timestamp=stamp+2*i)
            return dict(number=height+500+i,hash='0x'+str(i+1)*64,timestamp=stamp+2*i,
                        evm_number=height,token_at_ordinal=token,mint_ordinal_of=n,
                        token_uri=m['PREFIX']+base64.b64encode(encode(data)).decode())
        return (dict(schema=2,chain_id=4663,contract=contract,identifier=token,ordinal=n,
                 path=f'/api/v2/chain/robinhood/contract/{contract}/nfts/{token}',http_status=200,
                 before=frame(0),observed_at=stamp+1,after=frame(1)),
            dict(nft=dict(contract=contract,identifier=token,token_standard='erc721',
                 is_disabled=False,is_nsfw=False,name=item['name'],
                 description=item['description'],image_url=item['image'],traits=item['attributes'][::-1])))
    def check(label,inputs,reason=None,host=None):
        try:
            verdict=m['review'](*inputs,host)
        except m['Hold'] as exc:
            need(reason and str(exc)==reason)
            held.append(label)
        except ValueError:
            need(reason=='invalid')
            held.append(label)
        else:
            need(not reason and verdict=='display_fields_match')
            passed.append(label)

    for label, blob in re.findall(r'^  ([a-z ]+): data:application/json;base64,(.+)$',raw.decode(),re.M):
        doc=m['decode'](base64.b64decode(blob,validate=True))
        n={'rare':1,'allocated':1,'legendary':18}.get(label,1000)
        if label=='activated':
            check('actual lab root',observation(doc,n,False),'root_or_filename')
        projected[label]=observation(doc,n,True)
        check(label,projected[label])
    need(len(projected)==15)
    for label,src,old,reason in (
            ('payment cached','paid','payable','stale_description'),
            ('unavailable cached','activated','unavailable','stale_description'),
            ('wrong tier','enhanced','activated','stale_traits'),
            ('sale closed','closed dormant','dormant','stale_description')):
        check(label,(projected[src][0],projected[old][1]),reason)
    rec, reply = projected['paid']
    change = dict(rec,after=projected['payable'][0]['after'])
    check('payment between reads',(change,reply),'changed_during_capture')
    check('head replacement',(dict(rec,after=dict(rec['after'],hash=rec['before']['hash'])),reply),'repeat_capture')
    check('queued',(dict(rec,http_status=202),reply),'request_failed')
    check('clock',(dict(rec,observed_at=rec['before']['timestamp']-1),reply),'repeat_capture')
    # 521, 955 and 1000 share cyan-panels-commun. Art alone cannot identify the NFT.
    check('repeated artwork',(dict(rec,ordinal=521),reply),'ordinal_binding')
    def modified(side, **fields):
        return dict(rec,**{side:dict(rec[side],**fields)}),reply
    check('forward mismatch',modified('before',token_at_ordinal='2'),'ordinal_binding')
    check('reverse mismatch',modified('after',mint_ordinal_of=955),'ordinal_binding')
    check('wrong EVM block',modified('before',evm_number=rec['before']['number']),'anchor_mismatch')
    check('same RPC block',modified('after',number=rec['before']['number']),'repeat_capture')
    wrong = dict(rec,ordinal=1)
    for side in ('before','after'):
        wrong[side]=dict(rec[side],mint_ordinal_of=1)
    check('wrong traits for ordinal',(wrong,reply),'assignment')
    def item(**fields):
        return rec,dict(nft=dict(reply['nft'],**fields))
    check('id rounded',item(identifier=int(rec['identifier'])),'wrong_nft')
    check('another collection',item(contract='0x'+'23'*20),'wrong_nft')
    check('wrong chain',item(chain='ethereum'),'wrong_network')
    unknown=deepcopy(reply)
    del unknown['nft']['is_disabled']
    check('listing unknown',(rec,unknown),'listing_unknown')
    check('listing disabled',item(is_disabled=True),'restricted_listing')
    check('duplicate',item(traits=reply['nft']['traits']*2),'invalid')
    check('missing',item(traits=reply['nft']['traits'][1:]),'stale_traits')
    gateway='gateway.invalid'
    path=reply['nft']['image_url'].replace('ipfs://',f'https://{gateway}/ipfs/')
    check('unreviewed gateway',item(image_url=path),'review_image')
    check('rewritten path',item(image_url=path+'?old=1'),'review_image',gateway)
    check('explicit gateway',item(image_url=path),host=gateway)
    a.output.mkdir(exist_ok=False)
    codes=[]
    for i,body in enumerate((encode(reply),encode(projected['payable'][1]),b'{"nft":{},"nft":{}}')):
        command=[sys.executable,'-I','-B',str(tool)]
        for field,data in (('record',encode(rec)),('response',body)):
            target=a.output/('private-'+field+str(i)+'.json')
            with target.open('xb') as f:
                f.write(data)
            command.extend(['--'+field,str(target),'--'+field+'-sha256',digest(data)])
        proc=subprocess.run(command,capture_output=True,timeout=10)
        need(proc.returncode==(0,2,1)[i])
        if i<2:
            need(json.loads(proc.stdout)['marketplace_approved'] is False)
        codes.append(proc.returncode)
    result=dict(script=digest(Path(__file__).read_bytes()),review=REVIEW,capture=CAPTURE,car=m['CONTENT'],
        order=m['ORDER'],synthetic_matches=passed,held=held,cli=codes,submitted_transactions=0,
        deployment=False,sealing=False,production_approved=False,scope='Private synthetic order and GET '
        'projections from the 15 earlier RC1 cases. Fixture root refused. Separate hypothetical CAR-root '
        'snapshots. No real API capture, address, gateway delivery or live indexing claim.')
    with (a.output/'result.json').open('xb') as handle:
        handle.write((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    print('Synthetic matches',len(passed),'held',len(held),'CLI',codes)


if __name__=='__main__':
    parser = ArgumentParser(allow_abbrev=False)
    for field in ('capture','output'):
        parser.add_argument('--'+field,required=True,type=Path)
    run(parser.parse_args())
