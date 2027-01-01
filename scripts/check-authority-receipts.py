"""Check consecutive offline PoPL wallet reviews and ordinary EOA receipts."""
import argparse
from pathlib import Path
import runpy
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from zzz_ops.authority_receipts import compare


def main(argv=None):
    # Reuse the queue reviewer's exclusive, bounded private output routine.
    cli = runpy.run_path(str(Path(__file__).with_name('review-authority-queue.py')))
    parser = cli['Parser'](description=__doc__,allow_abbrev=False)
    for name in ('before','after','capture','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    for name in ('before','after'):
        parser.add_argument('--'+name+'-sha256',required=True)
    stage = 'input arguments'
    try:
        args = parser.parse_args(argv)
        stage = 'pinned inventories and interval evidence'
        result = compare(args.before,args.before_sha256,args.after,args.after_sha256,args.capture)
        stage = 'exclusive output'
        cli['save'](args.output,result)
    except Exception:
        print('Stopped during '+stage+'. Preserve the original records and review privately.',file=sys.stderr)
        return 1
    if result['attention']:
        print('Stop. Inspect the outstanding actions, authority changes and receipts.')
        return 2
    print('Supplied direct nonce evidence matched. Verify wallet control, coverage and finality separately.')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
