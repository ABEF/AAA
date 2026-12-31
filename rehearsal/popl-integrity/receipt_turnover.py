"""Only an isolated child Anvil. Reconcile payouts across a change of direct governance."""
from pathlib import Path
import gzip
import json
import runpy

HERE = Path(__file__).resolve().parent
# The existing fixture loader admits the last argument as an assembled, pinned PoPL release.
setup = runpy.run_path(str(HERE.parent/'popl-complete/settle.py'))
(screen, need, Tape, PIN, sha, release, selector, address, number, calculate, backing, capsule,
 claim_config, offline, EXTRAS, digest, Projection, tool, clock, anchored, Rpc, record) = (
    setup[k] for k in ('screen need Tape PIN sha release selector address number calculate backing capsule '
                       'claim_config offline EXTRAS digest Projection tool clock anchored Rpc record').split())
from bundle import sources
from zzz_ops.management_base import ManagementBlocked

SOURCE = 'bb6ecce4865cca98b0e7bf1b7c722f7806a4b11c6ffbe2224f486af419bb023b'


def run(args):
    ctx, _, genesis, _ = screen.state(args)
    cut = args.dense/'term1/private-paid384.gz'
    need(sha(cut) == PIN and cut.stat().st_size < 16 << 20, 'Seed digest')
    with gzip.open(cut) as f:
        raw = f.read((64 << 20)+1)
    need(len(raw) < 64 << 20, 'Seed size')
    seed = json.loads(raw)
    need(seed['release']['release'] == SOURCE and
         seed['release']['compiler_output'] == release['compiler_output'], 'Seed identity')
    stamp = seed['stamp']
    genesis.update(alloc={k:dict(row,nonce=hex(row['nonce'])) for k,row in seed['accounts'].items()},
                   timestamp=hex(stamp), baseFeePerGas='0x7')
    args.output.mkdir(exist_ok=False)
    initial = args.output/'private-genesis.json'
    record(initial, genesis)
    with screen.lab.Lab(args.anvil, initial, args.output/'node', stamp) as child:
        s = Tape.__new__(Tape)
        s.node, s.folder, s.a, s.ids = child, args.output, ctx['contracts'], ctx['ids']
        s.accounts, s.book, s.state = seed['accounts'], seed['book'], {}
        s.stamp, s.until, s.head, s.txs, s.blocks = stamp, stamp+300, child.head(), [], []
        s.legs = 0, number(s.a['zzz'])
        s.gov, s.other = address(s.one('access','governance()')), ctx['extra']['entrant']
        s.advance_to(stamp+1)
        need(s.gov != s.other and s.one('migration','exitPhase()') == 3 and
             calculate(s)[0] == s.book['due'] and s.book['paid'] == list(range(1,385)), 'Seed ledger')
        for who in [s.gov,s.other]:
            need(child.call('eth_getCode',who,'latest') == '0x','Expected direct wallet')
            child.call('anvil_impersonateAccount',who)
        s.allowed = {s.a['migration']:{tool['SELECTOR'],tool['CLAIM']},
                     s.a['access']:{selector('proposeGovernance(address)'),selector('acceptGovernance()')},
                     s.a['nft']:{selector('transferFrom(address,address,uint256)')}}
        config, fee = claim_config(s)
        catalog = offline.FixedArtworkCatalog(capsule,guarded_only=True)
        extras = {k:dict(address=s.a[k], code_hash=digest(bytes.fromhex(s.accounts[s.a[k]]['code'][2:])))
                  for k in sorted(EXTRAS)}
        ident = Projection(config,anchored(s),clock=clock(s)).identity
        policy = dict(schema=1, projection_sha256=ident, reference_sha256=catalog.reference_sha256,
                      source_snapshot_sha256=catalog.source_snapshot_sha256, extra_contracts=extras,
                      governance=s.gov, fee_policy=fee)
        sources(capsule)
        due = s.book['due']
        original = backing(s)
        old, new = s.gov, s.other
        one, two, three = s.ids[384:387]
        for token in (one, two, three):
            need(s.one('nft','ownerOf(uint256)',token) == number(old), 'Initial recipient')
        push = 'distributePrincipal(uint256[])'
        def send(label, *spec):
            s.send(label,s.tx(*spec),12_000_000,125,spec[2] == push)
            return s.txs[-1]['receipt']['transactionHash']

        first = send('original wallet',old,'migration',push,32,1,one)
        send('transfer paid NFT',old,'nft','transferFrom(address,address,uint256)',number(old),number(new),one)
        send('nominate',old,'access','proposeGovernance(address)',number(new))
        send('accept',new,'access','acceptGovernance()')
        before = [s.cash(new,k) for k in s.legs]
        fallback = send('holder fallback',old,'migration','claimPrincipal(uint256,address)',two,number(new))
        need([s.cash(new,k)-b for k,b in zip(s.legs,before)] == due['386'], 'Fallback pair')
        last = send('new wallet',new,'migration',push,32,3,one,two,three)
        s.book['paid'].extend([385,386,387])
        left = backing(s)
        delta = [sum(due[str(n)][i] for n in range(385,388)) for i in range(2)]
        need([x-y for x,y in zip(original,left)] == delta, 'Payment total')
        rpc = anchored(s)
        live = rpc.call
        archive = Rpc(['http://127.0.0.1:'+str(child.port)],4663)
        def local(method,params=None):
            if method in ('eth_call','eth_getCode') and params[1]['blockHash'] != s.head['hash']:
                need(child.head() == s.head and params[1]['requireCanonical'] is True, 'Historical read')
                return archive.call(method,params)
            return live(method,params)
        rpc.call = local
        def read(current):
            return tool['reconcile'](config,dict(policy,governance=current),catalog,[last,first],
                owner_claims=[fallback],batch_reads=True,clock=clock(s),rpc=rpc)
        try:
            read(old)
        except ManagementBlocked as e:
            need(e.code == 'governance_changed', 'Wrong old-wallet refusal')
        else:
            raise ValueError('Old policy accepted')
        report = read(new)
        a,b,c = report['receipts']
        need([r['sender'] for r in (a,b,c)] == [new,old,old] and
             b['outcomes'] == [[385,'paid',old]] and c['outcomes'] == [[386,'paid',new]] and
             a['outcomes'] == [[385,'no_event',None],[386,'no_event',None],[387,'paid',old]] and
             report['totals'] == dict(paid=387,unpaid=613) and report['positions'][384][2] == new,
             'Payment or ownership history')
        for n,token,who,bucket,shares,eth,zzz,status in report['positions']:
            k,q = s.book['entries'][str(n)]
            expected = s.book['owners'].get(str(n),new if n==1000 else old) if n != 385 else new
            need(token == str(s.ids[n-1]) and expected == who and int(shares) == q and
                 int(report['terminal']['settlement_buckets'][bucket]['bucket']) == s.book['keys'][k] and
                 [int(eth),int(zzz)] == due[str(n)] and status == ('paid' if n<=387 else 'unpaid'), 'Rights')
        need(report['for_fresh_review'] == dict(standard=[list(map(str,s.ids[i:i+32])) for i in range(387,1000,32)],
                                                  previously_deferred=[]) and not report['ready_for_submission']
             and len(report['positions']) == 1000 and child.head() == s.head, 'Queue')
        sources(capsule)
        print(json.dumps(dict(receipts=len(report['receipts']),size=len(tool['serialize'](report)),
                         totals=report['totals'],principal_delta=delta,remaining=left,release=release['release'])))


if __name__ == '__main__':
    parser = screen.parser()
    parser.add_argument('--dense',type=Path,required=True)
    run(parser.parse_args())
