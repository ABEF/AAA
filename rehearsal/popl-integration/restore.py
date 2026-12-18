"""Private synthetic history → offline backup → new directory → full financial reads."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from bundle import HERE, admit, sources, need, sha


def run(root, output, retained=None):
    result = admit(root)
    sys.path.append(str(HERE.parent/'v12-backend'))
    from rpc import _Lab, Fresh7API
    from run import build_prefix
    from frontend_api import history_recovery as recovery
    from frontend_api.service import Projection

    output.mkdir(exist_ok=False)
    case = unittest.TestCase()
    try:
        if retained:
            # Resume the same frozen comparison in an exclusive new directory.
            # Reconstruct only the synthetic RPC. Never retime the saved DB.
            import sqlite3
            from unittest.mock import patch
            import rpc
            pin = '66c5c201daead9138b039022fa15f0cb07d71107a0881d2b75340981b1a50c60'
            receipt = '7a50fb4b68dbcffe663e505810e8a3813df225e71c0933df76c68c9259922902'
            manifest = recovery.verify(retained/'backup',pin)
            verified = recovery.verify(retained/'restored',pin)
            need(sha(retained/'history.sqlite')=='77d28f3991b085ab564abd58a6d049f8885040dd6dfaf4b7b73633c07152ec64',
                 'Different source DB')
            db = sqlite3.connect((retained/'restored/databases/000.sqlite').as_uri()+'?mode=ro&immutable=1',uri=True)
            try:
                times = dict(db.execute('SELECT number,timestamp FROM blocks'))
            finally:
                db.close()
            with patch.object(rpc,'time') as clock:
                clock.time.return_value = times[98]+2
                lab = _Lab(output,True,Fresh7API(case),'http://127.0.0.1:1')
                clock.time.return_value = times[99]
                lab.finalize()
            base = retained
            source = recovery._materialize(json.loads((base/'backup/profile.json').read_bytes()),base/'backup')
            source['history']['database'] = str(base/'history.sqlite')
            source['earnings_history']['checkpoint']['path'] = str(base/'checkpoint.json')
            source['runtime_catalogue']['path'] = str(base/'catalogue.json')
            source['rpc_urls'] = [lab.url]
        else:
            lab = _Lab(output, True, Fresh7API(case), 'http://127.0.0.1:1')
            build_prefix(lab,output)
            lab.finalize()
            source = lab.config
            base = output
            manifest, pin = recovery.backup(source,output/'backup')
            verified, receipt = recovery.restore(output/'backup',pin,output/'restored')
        folder = base/'restored'
        cp = sha(base/'checkpoint.json')
        need(verified==manifest and sha(folder/'checkpoint.json')==cp and
             sha(folder/'restore.json')==receipt, 'Backup mismatch')
        config = recovery._materialize(json.loads((folder/'profile.json').read_bytes()),folder)
        config['rpc_urls'] = [lab.url]
        need(config['runtime_catalogue']['sha256']==sha(base/'catalogue.json'), 'Catalogue identity')
        config['runtime_catalogue']['path'] = str(base/'catalogue.json')
        print('Restore verified',flush=True)
        # Compare exactly the same synthetic snapshot. This is an offline
        # equality check, not a live freshness or timing benchmark.
        stamp = lab.history.timestamp(99)
        a,b = [Projection(c,lab.rpc,clock=lambda:stamp) for c in (source,config)]
        need(a.identity!=b.identity,'Restored paths must have a new identity')
        h = hashlib.sha256()
        owners = sorted(set(lab.owners.values()))
        need(len(owners)==4,'Four owners required')
        for owner in owners:
            for n in [-1,*range(0,66,4)]:
                def read(p):
                    return p.wallet_summary_all(owner,99) if n < 0 else p.wallet_aggregate(owner,99,n)
                lhs,rhs = read(a),read(b)
                # The only expected difference is the separately verified
                # path-bound configuration identifier.
                for response, p in ((lhs,a),(rhs,b)):
                    for section in ([response] if n<0 else [response,response['earnings']]):
                        need(section['provenance'].pop('configuration_sha256')==p.identity,
                             'Unexpected reader identity')
                need(lhs==rhs,'Restored aggregate differs '+str(n)+' '+
                     str([k for k in lhs if lhs[k]!=rhs.get(k)]))
                h.update(json.dumps(lhs,sort_keys=True,separators=(',',':')).encode())
            print('Matched wallet',flush=True)
        sources(root)
        result.update(prefix=21, suffix_tip=99, owners=4, nfts=1000, assets=66,
                      matched_summaries=4, matched_slices=68, matched_sha256=h.hexdigest(),
                      checkpoint=cp, manifest=pin, receipt=receipt)
        (output/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        print('All financial views matched')
    finally:
        case.doCleanups()


if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('release',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--retained',type=Path)
    args = cli.parse_args()
    run(args.release.resolve(),args.output.resolve(),args.retained.resolve() if args.retained else None)
