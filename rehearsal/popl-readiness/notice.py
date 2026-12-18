"""Separation of notices, configuration, proceeds, and holder rights on the private graph."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-continuity'))
from access_matrix import inventory
from session import run, need, number, digest, address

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
        return number(digest(('isolated review '+str(len(s.costs))).encode()))

    def code(k):
        return number(digest(bytes.fromhex(s.accounts[s.a[k]]['code'][2:])))

    old = g('vault','group(uint256)',s.bucket)
    new = address(0xa01180)
    need(new not in s.accounts and v('access','keeperAuthorized(address)',number(s.gov)),
         'Actor precondition')
    first = None
    for attempt in range(2):
        send('access','startPreparation',4663,number(new),review(),review())
        current = v('access','preparationHash()')
        need(current and v('access','preparationActive()') and not v('access','preparationReadyDestination()'),
             'Missing peer treated as ready')
        if first is None:
            first = current
            s.reject('notice not a peer',tx('canonical','freeze'),'InvalidState')
            send('access','setPaused',1)
            s.reject('roles locked',tx('access','setKeeper',number(s.gov),0),'Unauthorized')
            s.reject('nomination locked',tx('access','proposeGovernance',number(new)),'Unauthorized')
        else:
            need(first!=current,'Notice reused')
            s.reject('obsolete cancellation',tx('access','cancelPreparation',first),'InvalidConfiguration')
        send('access','cancelPreparation',current)
        need(not v('access','preparationActive()') and v('access','paused()')==1,'Cancellation resumed service')
    send('access','setKeeper',number(s.gov),0)
    need(not v('access','keeperAuthorized(address)',number(s.gov)),'Failed to revoke')
    send('access','setKeeper',number(s.gov),1)
    send('access','proposeGovernance',number(new))
    send('access','acceptGovernance',by=new)
    need(v('access','governance()')==number(new),'Authority stopped at nomination')
    send('access','proposeGovernance',number(s.gov),by=new)
    send('access','acceptGovernance')
    need(v('access','governance()')==number(s.gov) and not v('access','pendingGovernance()') and
         v('access','paused()') and v('access','keeperAuthorized(address)',number(s.gov)),
         'Authorities not restored')
    send('access','setPaused',0)
    # Genuine fixture USD feeds are neither a sequencer nor market-aware execution adapters.
    feed = 'zzz_feed_a'
    oracle = 'oracle'
    source = number(s.a[feed])
    pins = code(feed)
    need(not v(oracle,'sequencerFeed()') and not g(oracle,'executionSourcePolicies(address)',source)[0],
         'Unexpected initial feed')
    s.reject('wrong feed type',tx(oracle,'setSequencerFeed',source,pins,review()),'InvalidConfiguration')
    policy = review()
    send(oracle,'setExecutionSource',source,0,pins,policy)
    need(g(oracle,'executionSourcePolicies(address)',source)==[0,pins,policy] and
         not v(oracle,'sequencerFeed()'),'Wrong source state')
    need(not v('lp_converter','wrapper()'),'Unexpected wrapper')
    # Only genuinely unallocated units are eligible. No synthetic credit.
    ledger = 'royalty_rewards'
    admitted = [0]+[number(s.a['currency_'+str(i)]) for i in range(64)]
    rows = [(v(ledger,'orphaned(address)',coin),coin) for coin in admitted]
    orphaned,coin = max(rows)
    liability = lambda:v(ledger,'liabilities(address)',coin)
    prior = liability()
    opening = v(ledger,'openingPool(address)',coin)
    need(opening+orphaned+prior==s.cash(ledger,coin),'Previously classified backing')
    need(v(ledger,'accounted(address)',coin)==s.cash(ledger,coin),'Unexpected unsynced funds')
    s.reject('exceeds unallocated',tx(ledger,'allocateUnallocated',coin,orphaned+1,review()),
             'InvalidConfiguration')
    part = orphaned//2
    if part:
        send(ledger,'allocateUnallocated',coin,part,review())
        need(liability()==prior+opening+part,'Partial allocation')
    amount, = send(ledger,'allocateAllUnallocated',coin,review())
    print('allocation audit', prior,opening,orphaned,part,amount,liability(),s.cash(ledger,coin),
          old==g('vault','group(uint256)',s.bucket))
    need(amount==orphaned-part and not v(ledger,'orphaned(address)',coin) and
         liability()==prior+opening+orphaned==s.cash(ledger,coin) and old==g('vault','group(uint256)',s.bucket),
         'Principal or reward backing mismatch')
    s.results.update(proof=proof,actions=sorted(checked),opening=str(opening),allocatable=str(orphaned),
                     scope='Two notices cancelled before freeze. No importer. Execution-source disable only.')
