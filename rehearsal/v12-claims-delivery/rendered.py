"""Only view calls to the existing renderer with the candidate IPFS root as an argument."""
from pathlib import Path
import hashlib
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'v12-sale-content'))
from render import PREVIEW, metadata, data, check, screen, content, need, record

CID='bafybeih6opdesrpb6hvle5ccui6ojfyaxgwawgfwi6mft4t2hopji6cxwy'
ROOT='ipfs://'+CID+'/'


def run(args):
    out=args.output
    out.mkdir(exist_ok=False)
    ctx,info,_,node=screen.restart(args,out)
    catalog=content.catalogue()
    packed=content._order()
    suffix=ROOT.encode().hex()
    suffix+='0'*(-len(suffix)%64)
    prices=[0,100*10**18,1000*10**18,10000*10**18,0]
    rows=out/'private-rendered.jsonl'
    with node as local, rows.open('x',encoding='utf-8',newline='\n') as stream:
        screen.verify(local,ctx,info)
        head=local.head()
        for ordinal,(nft,base,art) in enumerate(zip(ctx['ids'],catalog['ordinalBaseNames'],packed,strict=True),1):
            rarity,palette,pattern=art>>11,(art>>5)&63,(art>>3)&3
            for stage in range(5):
                payload=data(PREVIEW,32,nft,rarity,palette,pattern,stage,1,1,prices[stage],
                             rarity+1 if stage else 0,320,len(ROOT))+suffix
                raw=local.call('eth_call',dict(to=ctx['contracts']['metadata_renderer'],
                                              data=payload,gas=hex(4_000_000)),'latest')
                result=metadata(raw)
                check(result,ROOT,nft,base,stage,stage!=0,True,prices[stage])
                stream.write(json.dumps([ordinal,stage,str(nft),result],sort_keys=True)+'\n')
            if ordinal%250==0:
                print('Verified CID renderer inputs through ordinal',ordinal,flush=True)
        need(ordinal==1000 and local.head()==head,'Incomplete delivery inputs')
    record(out/'rendered.json',dict(cid=CID,rows_sha256=hashlib.sha256(rows.read_bytes()).hexdigest(),
           profile=screen.GRAPH_SHA,stages=4000,exited=1000,submitted=0,production_approved=False,
           scope='Pure renderer calls with a candidate root. No change to collection configuration or live tokenURIs.'))


if __name__=='__main__':
    run(screen.parser().parse_args())
