"""Verify the complete file set of a receipt-pinned principal capture offline.

The operator supplies the independently reviewed Safe record and both digests.
No signing, live calls, submission permission or automatic retry.
"""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
REVIEW = HERE/'rc_safe_settlement.py'
PIN = 'ffa6948a710c2802b7575435ce7cb3da59b94fcae3391d9358f655f3a21cba91'
CAPTURE = HERE/'rc_principal_pair.py'
PRODUCER = '7f139d8082d4827fbe3fbce910278d8dd8d4ada6f2d09de6f02450e450e1ac0e'


def check(ok):
    if not ok:
        raise ValueError('Unverified principal pair')


def bind(api, offline, pair, before, after, capture):
    check(set(pair) == {'schema','kind','chain','inventory_sha256','principal_package',
                        'principal_read_profile','transaction','transaction_index','rpc_receipt_sha256',
                        'parent','inclusion','valid_until','settlement_verified','ready_for_submission'})
    check(type(pair['schema']) is int and pair['schema'] == 1 and pair['kind'] == 'principal_pair'
          and pair['chain'] == 4663 and pair['settlement_verified'] is False
          and pair['ready_for_submission'] is False and pair['principal_package'] == api['PACKAGE']
          and pair['principal_read_profile'] == api['PROFILE'])
    receipt = capture['receipt']
    raw = json.dumps(receipt, separators=(',',':'), sort_keys=True, allow_nan=False).encode()+b'\n'
    check(api['sha'](raw) == pair['rpc_receipt_sha256'] and pair['transaction'] == receipt['transactionHash']
          and type(pair['transaction_index']) is int and pair['transaction_index'] >= 0
          and hex(pair['transaction_index']) == receipt['transactionIndex'])
    context = {k:capture[k] for k in ('nft','access','origin','proxy_hash')}
    for book, anchor in ((before,'parent'),(after,'inclusion')):
        check(book['principal_read_profile'] == api['PROFILE'] and book['block'] == pair[anchor]
              and book['pair_context'] == context and type(book['valid_until']) is int
              and 1 <= book['valid_until']-book['block']['timestamp'] <= 120)
    check(pair['valid_until'] == before['valid_until']
          and before['valid_until']-before['block']['timestamp'] ==
          after['valid_until']-after['block']['timestamp'])
    # No wall-clock extension or authorisation. Only reconstruct this past event.
    return offline['review'](before, after, capture)


def run(args):
    check(hashlib.sha256(REVIEW.read_bytes()).hexdigest() == PIN)
    check(hashlib.sha256(CAPTURE.read_bytes()).hexdigest() == PRODUCER)
    api, offline = runpy.run_path(str(CAPTURE)), runpy.run_path(str(REVIEW))
    pinned = offline['pinned']
    folder = args.pair
    check(folder.is_dir() and folder.absolute() == folder.resolve(strict=True))
    pair = pinned(folder/'PAIR.json', args.pair_sha256)
    pins = pair['inventory_sha256']
    check(set(pins) == {'parent.json','included.json'})
    books = [pinned(folder/name, pins[name]) for name in ('parent.json','included.json')]
    return bind(api, offline, pair, *books, pinned(args.capture,args.capture_sha256))


if __name__ == '__main__':
    cli = ArgumentParser(allow_abbrev=False, description=__doc__)
    for key in ('pair','capture'):
        cli.add_argument('--'+key, type=Path, required=True)
        cli.add_argument('--'+key+'-sha256', required=True)
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        cli.error('Use python -I -B')
    try:
        report = run(cli.parse_args())
    except Exception:
        cli.exit(1,'Unverified pair or Safe evidence. Reconcile manually. No retry authorised.\n')
    print(json.dumps(report, sort_keys=True))
    raise SystemExit(0 if report['result'] == 'selection_paid' else 2)
