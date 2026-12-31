"""Verify the offline parts needed for a restored fixed-artwork reader."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from zzz_ops.history_restore_review import Refused, review


class Parser(argparse.ArgumentParser):
    def error(self, _message):
        raise Refused('arguments')


def main(argv=None):
    cli = Parser(description=__doc__,allow_abbrev=False)
    for key in ('restored','manifest-sha256','receipt-sha256','catalogue','vault','vault-code-hash'):
        cli.add_argument('--'+key,required=True)
    try:
        summary = review(**vars(cli.parse_args(argv)))
    except Refused as exc:
        print('Restore review stopped at '+str(exc)+'. Keep the original artifacts.',file=sys.stderr)
        return 1
    print(json.dumps(summary,sort_keys=True,allow_nan=False))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
