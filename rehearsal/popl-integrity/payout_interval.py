"""Only an isolated, imported Ready inventory. Verify independent direct payout logs."""
from pathlib import Path
import gzip
import json
import runpy
import sys
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE))
from receipt_turnover import (
    screen, need, Tape, PIN, sha, release, selector, address, number, calculate, backing, capsule,
    claim_config, offline, EXTRAS, digest, Projection, tool, clock, anchored, Rpc, record, SOURCE, sources)


def run(args):
    need(sha(capsule/'scripts/reconcile-principal.py') == sha(ROOT/'scripts/reconcile-principal.py'),
         'Mismatched reader')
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
        need(child.call('eth_getCode',s.gov,'latest') == '0x','Expected direct wallet')
        child.call('anvil_impersonateAccount',s.gov)
        s.allowed = {s.a['migration']:{tool['SELECTOR'],tool['CLAIM']},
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
        before = tool['reconcile'](config,policy,catalog,[],inventory_only=True,
                                   batch_reads=True,clock=clock(s),rpc=anchored(s))
        original = backing(s)
        old, new = s.gov, s.other
        one, two, three, four = s.ids[384:388]
        for token in (one, two, three, four):
            need(s.one('nft','ownerOf(uint256)',token) == number(old), 'Initial recipient')
        push = 'distributePrincipal(uint256[])'
        def send(label, role, sig, *values):
            s.send(label,s.tx(old,role,sig,*values),12_000_000,125,sig == push)
            return s.txs[-1]['receipt']['transactionHash']

        send('rejecting holder','nft','transferFrom(address,address,uint256)',number(old),number(s.a['access']),two)
        paid = send('mixed result','migration',push,32,2,one,two)
        send('after payment transfer','nft','transferFrom(address,address,uint256)',number(old),number(new),one)
        silent = send('already paid','migration',push,32,1,one)
        fallback = send('holder fallback','migration','claimPrincipal(uint256,address)',three,number(new))
        last = send('later result','migration',push,32,4,one,two,three,four)
        s.book['paid'].extend([385,387,388])
        delta = [sum(s.book['due'][str(n)][i] for n in (385,387,388)) for i in range(2)]
        need([x-y for x,y in zip(original,backing(s))] == delta, 'Payment total')
        rpc = anchored(s)
        live = rpc.call
        archive = Rpc(['http://127.0.0.1:'+str(child.port)],4663)
        def local(method,params=None):
            if method in ('eth_call','eth_getCode') and params[1]['blockHash'] != s.head['hash']:
                need(child.head() == s.head and params[1]['requireCanonical'] is True, 'Historical read')
                return archive.call(method,params)
            return live(method,params)
        rpc.call = local
        after = tool['reconcile'](config,policy,catalog,[last,silent,paid],owner_claims=[fallback],
                                  batch_reads=True,clock=clock(s),rpc=rpc)
        need(before['totals']==dict(paid=384,unpaid=616) and after['totals']==dict(paid=387,unpaid=613) and
             after['positions'][384][2]==new and after['positions'][385][2]==s.a['access'] and
             after['for_fresh_review']['previously_deferred']==[[str(two)]],'Inventory')
        capture = args.output/'private-history'
        capture.mkdir(exist_ok=False)
        for n in range(before['block']['number']+1,after['block']['number']+1):
            full = child.call('eth_getBlockByNumber',hex(n),True)
            header = archive.call('eth_getBlockByNumber',[hex(n),False])
            logs = archive.call('eth_getLogs',[dict(blockHash=header['hash'],address=s.a['migration'],
                                 topics=[[tool['PAID'],tool['DEFERRED']]])])
            for kind, body in [('block',full),('header',header),('logs',logs)]:
                record(capture/f'{n}.{kind}.json',body)
        for txid in [paid,silent,fallback,last]:
            record(capture/(txid+'.json'),archive.call('eth_getTransactionReceipt',[txid]))
        need(child.head()==s.head,'Mixed capture')
        sources(capsule)

    def verify(tag, ending, reason=None):
        target = args.output/('private-'+tag+'.json')
        tool['write_exclusive'](target,tool['serialize'](ending))
        result = subprocess.run([sys.executable,'-I','-B',str(ROOT/'scripts/check-principal-interval.py'),
                        '--before',str(start),'--after',str(target),'--history',str(capture)],
                        capture_output=True,timeout=20,check=False)
        summary = json.loads(result.stdout)
        need(result.returncode == (2 if reason else 0) and summary.get('blocked') == reason and
             summary['ready_for_submission'] is False, 'Interval checker: '+str(summary.get('blocked')))
        return summary
    start = args.output/'private-start.json'
    tool['write_exclusive'](start,tool['serialize'](before))
    summary = verify('end',after)
    need(summary['outstanding']==613 and summary['blocks']==summary['transactions']==6 and
         summary['direct_outcomes']==dict(distribution=3,owner_claim=1,paid=3,deferred=2,no_event=3),
         'Outcome counts')
    for n,h in enumerate((paid,silent,fallback,last)):
        verify('omit'+str(n),dict(after,receipts=[r for r in after['receipts'] if r['transaction']!=h]),
               'omitted_direct_call')
    summary.update(release=release['release'],delta=delta,omitted_direct_refusals=4)
    record(args.output/'result.json',summary)
    print(json.dumps(summary,sort_keys=True))


if __name__ == '__main__':
    parser = screen.parser()
    parser.add_argument('--dense',type=Path,required=True)
    run(parser.parse_args())
