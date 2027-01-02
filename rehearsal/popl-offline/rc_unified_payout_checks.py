"""Only new unified release payout bindings. Use retained isolated fixtures."""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
FIXTURE = HERE/'rc_principal_pair_checks.py'
SOURCE = HERE/'rc_unified_principal.py'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def need(ok):
    if not ok:
        raise AssertionError('Unified principal receipt')


def check(args):
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and not args.output.exists())
    need(sha(FIXTURE)=='7989924b51a3192fe999d072d75e124f34090af294b10e57b1a4c39074d4893e')
    need(sha(HERE/'rc_safe_settlement_checks.py')=='60ba2f49397474ee1b78c3b505ee29f4b9c45efa9e0493da191dbcdff067d4ea')
    cases = {}
    held = []
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        def synthetic(case):
            output = root/(case+'.json')
            cmd = [sys.executable,'-I','-B',str(FIXTURE),'--fixture',str(output),'--case',case,
                   '--output',str(root/'unused'),'--package',str(args.release),'--capsule',str(args.release)]
            for key in ('samples','roles','inventory','headers'):
                cmd.extend(['--'+key,str(getattr(args,key))])
            subprocess.run(cmd, check=True, capture_output=True, timeout=60)
            return json.loads(output.read_bytes())
        api = runpy.run_path(str(SOURCE))
        release = api['Release'](args.release)
        r = release.r
        fixture = runpy.run_path(str(FIXTURE))
        for label in ('ordinary-full','l2-mixed-full'):
            data = synthetic(label)
            args0, counts = fixture['simulate'](r, data)
            before, policy, _, gov, tx, block, started, monotonic = args0
            books = release.pair['capture'](r, before, policy, api['SNAPSHOT'], gov, tx, block, started, monotonic)
            need(counts['eth_call']==64)
            for book, reference in zip(books[:2],data[:2],strict=True):
                need(len(book['positions'])==1000 and all(book[k]==reference[k] for k in
                     ('positions','terminal','block','totals','backing','migration','governance','zzz')))
            folder = root/label
            digest = release.save(folder,tx,books)
            record = root/(label+'.receipt')
            record.write_bytes(r.serialize(data[2]))
            opts = SimpleNamespace(pair=folder, pair_sha256=digest, capture=record,capture_sha256=sha(record))
            report = release.review(opts)
            need(report.pop('release_tree_sha256')==release.api['TREE']
                 and report.pop('pair_sha256')==digest and report==data[5])
            cases[label] = dict(pages=counts['eth_call'], ordinals_per_block=1000, result=report['result'],
                                counts=report['counts'], remaining_unpaid=report['remaining_unpaid'])
        # Only mutate disposable copies, recomputing outer digests to test
        # semantic release rejection even with consistent file checksums.
        marker = json.loads((folder/'PAIR.json').read_bytes())
        for label in ('standalone_package','wrong_snapshot','extra_member'):
            altered = root/label
            altered.mkdir()
            pair = dict(marker,inventory_sha256=dict(marker['inventory_sha256']))
            if label=='standalone_package':
                pair['principal_package']=release.pair['PACKAGE']
            if label=='extra_member':
                (altered/'stale').touch()
            for key in pair['inventory_sha256']:
                book = json.loads((folder/key).read_bytes())
                if label=='wrong_snapshot':
                    book['source_sha256']='3'*64
                (altered/key).write_bytes(r.serialize(book))
                pair['inventory_sha256'][key]=sha(altered/key)
            (altered/'PAIR.json').write_bytes(r.serialize(pair))
            opts.pair = altered
            opts.pair_sha256 = sha(altered/'PAIR.json')
            try:
                release.review(opts)
            except ValueError as exc:
                need(str(exc)=='Principal review refused')
                held.append(label)
            else:
                raise AssertionError('Accepted unrelated scope')
        release.verify()
    outcome = dict(source_sha256=sha(SOURCE), fixture_sha256=sha(FIXTURE), checks_sha256=sha(Path(__file__)),
                   release_tree_sha256=release.api['TREE'], contract_snapshot_sha256=api['SNAPSHOT'],
                   cases=cases, rejected=held, submitted_transactions=0, production_approved=False,
                   scope='Actual release catalogue, rollup helper loading and page decoding. Scripted RPC, held anchors, synthetic projection and Safe records. No live collector, settlement or provider proof.')
    args.output.mkdir(mode=0o700, exist_ok=False)
    with (args.output/'result.json').open('xb') as f:
        f.write((json.dumps(outcome,indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(cases,sort_keys=True))


if __name__=='__main__':
    cli = ArgumentParser(allow_abbrev=False)
    for name in ('release','samples','roles','inventory','headers','output'):
        cli.add_argument('--'+name, required=True,type=Path)
    check(cli.parse_args())
