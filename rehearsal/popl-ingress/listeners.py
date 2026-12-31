"""Offline route generation and read/preview configuration comparison. No network or file writes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = {
    'root': ('popl-api-locations.conf', 'bb080ac7bcb92fbeedb726da0c5dd98536bd0d59c4891828eea177d647523866'),
    'prefixed': ('popl-api-prefixed-locations.conf', 'b946d6530e7d6042c83004fb8524fe7e32181e7e24956a8d0af52cc4d5ec83e9')
}
BATCH = tuple(f'wallet_{name}_batch' for name in
              ('read', 'summary', 'rpc', 'proof', 'royalty', 'binding', 'transport'))


def routes(kind):
    name, pin = TEMPLATES[kind]
    source = (ROOT / 'config/nginx' / name).read_bytes()
    if sha256(source).hexdigest() != pin:
        raise ValueError('Review the changed location template')
    text = source.decode('ascii')
    prefix = '/api' if kind == 'prefixed' else ''
    for route in ('transactions/prepare', 'claims/plan'):
        start = text.index('location = ' + prefix + '/v1/' + route + ' {')
        stop = text.index('\n}', start)
        block = text[start:stop]
        if block.count('127.0.0.1:8787') != 2 or '!= POST' not in block:
            raise ValueError('Unexpected listener')
        text = text[:start] + block.replace('127.0.0.1:8787','127.0.0.1:8789') + text[stop:]
    return text.encode('ascii')


def canonical(row):
    return json.dumps(row, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def identity(row):
    # Same public identity as Projection. Private endpoint lists are still compared below.
    return sha256(canonical({k:v for k,v in row.items() if k != 'rpc_urls'})).hexdigest()


def pair(reader, preview):
    if type(reader) is not dict or type(preview) is not dict:
        raise ValueError('Two deployments required')
    fields = dict(accounting_version=7, mint_integration_version=3, protocol_policy_version=2,
                  execution_price_version=1, mint_artwork_profile=3,
                  canonical_schema=12, **dict.fromkeys(BATCH, 1))
    if (canonical({k:reader.get(k) for k in fields}) != canonical(fields)
            or 'predecessors' in reader or not reader.get('rpc_urls')
            or type(reader.get('earnings_history')) is not dict
            or not reader['earnings_history'].get('checkpoint')):
        raise ValueError('Expected paired read-only profile')
    # No endpoint, source, chain, address, finality, feed or accounting changes.
    # A runtime catalogue binds its grouping configuration and requires
    # wallet_read_batch. Scalar previews verify live code without this cache.
    expected = {k:v for k,v in reader.items() if k not in BATCH and k != 'runtime_catalogue'}
    expected['earnings_history'] = {k:v for k,v in reader['earnings_history'].items() if k != 'checkpoint'}
    if canonical(expected) != canonical(preview):
        raise ValueError('Unexpected preparation differences')
    return dict(reader=identity(reader), projection=identity(preview))


def load(path):
    from zzz_ops.state import read_json
    if not path.is_file() or path.stat().st_size > 1048576:
        raise ValueError('Private configuration bounds')
    return read_json(path, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--routes', choices=TEMPLATES)
    modes.add_argument('--pair', nargs=2, type=Path, metavar=('READER','PREVIEW'))
    args = parser.parse_args()
    if args.routes:
        sys.stdout.buffer.write(routes(args.routes))
        return 0
    sys.path.insert(0,str(ROOT))
    try:
        result = pair(*(load(path) for path in args.pair))
    except Exception:
        print('Configuration pair refused. Check private files and allowed differences.', file=sys.stderr)
        return 1
    print(json.dumps(result,sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
