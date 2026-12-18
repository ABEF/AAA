"""Configuration boundaries limited by sale time, capacity and installed dependencies."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-continuity'))
from access_matrix import inventory
from session import run, need, number, digest, address, rights
from audit import merge

proof, found = inventory(Path(sys.argv.pop()).resolve(strict=True))
methods = {(role,sig.split('(')[0]):sig for (_,sig),(role,tag,_,_) in found.items()}
with run() as s:
    g,v = s.get,s.one
    def tx(role,name,*args,by=None):
        return s.tx(by or s.gov,role,methods[role,name],*args)

    checked = set()
    def send(role,name,*args,by=None):
        out,tr = s.step(role+'.'+name,tx(role,name,*args,by=by))
        checked.add(role+'.'+name)
        return out

    def review():
        return number(digest(('isolated control '+str(len(s.costs))).encode()))

    def code(k):
        return number(digest(bytes.fromhex(s.accounts[s.a[k]]['code'][2:])))

    z = s.legs[1]
    pool = s.pool
    nft = number(s.a['nft'])
    converter = 'lp_converter'
    route = [z,0,*g('pools','accounting(bytes32)',pool)[:5],
             number(s.a['pool_manager']),number(s.a['state_view']),code('zzz'),
             number(digest(b'ZZZ_NATIVE_ETH_V1')),code('pool_manager'),code('state_view'),review()]
    rid, = send(converter,'addV4Route',*route)
    need(g(converter,'v4Route(bytes32)',rid)==route,'Route admission')
    for enabled in (0,1,0):
        send(converter,'setRouteEnabled',rid,enabled)
        need(v(converter,'routeEnabled(bytes32)',rid)==enabled,'Wrong conversion state')
    need(not v(converter,'enabled()'),'Global conversion switch changed')
    s.reject('route replay',tx(converter,'addV4Route',*route),'InvalidConfiguration')
    send('vault','reservePool',pool,s.bucket)
    s.reject('pool alias conflict',tx('vault','reservePool',pool,s.bucket+1),'InvalidState')
    need(v('vault','poolBucket(bytes32)',pool)==s.bucket,'Wrong bucket')

    # No new asset or mint-end change is permitted in this completed sale.
    end = v('royalty_rewards','mintEnd()')
    need(end<number(s.head['timestamp']) and v('royalty_rewards','assetCapacity()')==64,'Sale context')
    s.reject('reopen closed sale',tx('nft','setMintEnd',s.until),'InvalidState')
    s.reject('capacity 65',tx('nft','increaseRoyaltyAssetCapacity',65,review()),'InvalidConfiguration')
    s.reject('extra royalty asset',tx('nft','addRoyaltyAsset',z),'InvalidConfiguration')
    signer = address(0xa01180)
    for role,fn in [('access','setGuardian'),('access','setKeeper')]:
        getter = 'keeperAuthorized(address)' if fn=='setKeeper' else 'guardians(address)'
        need(not v(role,getter,number(signer)),'Not a spare lab address')
        for enabled in (1,0):
            send(role,fn,number(signer),enabled)
            need(v(role,getter,number(signer))==enabled,'Role drift')
    for flag in (1,0):
        send('access','setPaused',flag)
        need(v('access','paused()')==flag,'Pause mismatch')

    helper,drop = 'seadrop_mint',number(s.a['seadrop'])
    policy = 'protocol_policy'
    price,recipient,pending,_ = g(policy,'salePolicy()')
    original = g(helper,'mintConfig()')
    totals = [v(helper,'phaseMinted(uint8)',n) for n in (1,2,3)]
    need(not pending and v(helper,'totalMinted()')==sum(totals)==1000,'Completed sale')
    changed = original[:]
    changed[4] = 2 if original[4]==1 else 1
    for target in (changed,original):
        send(helper,'configure',*target,price,review())
        need(g(helper,'mintConfig()')==target and v(helper,'currentPhase()')==0,'Phase reopened')
    expected = g(helper,'expectedPublicDrop()')
    need(g('seadrop','getPublicDrop(address)',nft)==expected,'Missing matched drop')
    # Public settlement cannot silently keep using stale advertised terms.
    send(policy,'setMintPrice',price+1,review())
    s.reject('price changed without review',s.tx(s.gov,helper,'expectedPublicDrop()'),'InvalidConfiguration')
    send(policy,'setMintPrice',price,review())
    need(g(helper,'expectedPublicDrop()')==expected,'Price mismatch')
    changed = expected[:]
    changed[0] += 1
    for terms in (changed,expected):
        send('nft','updatePublicDrop',drop,*terms)
        need(g('seadrop','getPublicDrop(address)',nft)==terms,'Public stage mismatch')

    for destination in (number(signer),recipient):
        send(policy,'proposeMintRecipient',destination,review())
        send(policy,'acceptMintRecipient',by=address(destination))
        send('nft','updateCreatorPayoutAddress',drop,destination)
        need(v('seadrop','getCreatorPayoutAddress(address)',nft)==destination and
             g(policy,'salePolicy()')[:3]==[price,destination,0],'Payout mismatch')

    for method,read in [('updateAllowedFeeRecipient','getFeeRecipientIsAllowed'),('updatePayer','getPayerIsAllowed')]:
        for enabled in (1,0):
            send('nft',method,drop,number(signer),enabled)
            need(v('seadrop',read+'(address,address)',nft,number(signer))==enabled,'Drop permission mismatch')
    for merkle in (review(),original[12]):
        # (bytes32,string[],string) with empty lab metadata.
        send('nft','updateAllowList',drop,64,merkle,96,128,0,0)
        need(v('seadrop','getAllowListMerkleRoot(address)',nft)==merkle,'Merkle mismatch')
    uri = b'ipfs://lab'
    rev = v(helper,'revision()')
    send('nft','updateDropURI',drop,64,len(uri),int.from_bytes(uri.ljust(32,b'\0'),'big'))
    need(v(helper,'revision()')==rev+1,'Missing URI revision')
    old = rights.check(s.accounts,s.ctx,999)
    book = s.accounts.copy()
    # Only the two synthetic nominees can introduce a nonce-only account.
    for who in s.state.keys()-book.keys():
        need(who in (signer,address(recipient)) and set(s.state[who])=={'nonce'},
             'Unexpected overlay account')
        book[who] = dict(storage={},nonce=0,balance='0x0')
    need(v('royalty_rewards','mintEnd()')==end and totals==[v(helper,'phaseMinted(uint8)',n) for n in (1,2,3)]
         and v(helper,'totalMinted()')==1000 and old==rights.check(merge(book,s.state),s.ctx,999),
         'Edited existing rights or mint counts')
    s.results.update(proof=proof,actions=sorted(checked),rights=old,
                     scope='Local dependency fixture only. No live checkout or settlement. URI call has no getter.')
