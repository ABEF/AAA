"""Reconcile confirmed original-currency balances. Never sync, sign or submit."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops import deployment_plan, operator_review as docs, royalty_backing as book
from zzz_ops.rpc import Rpc
from zzz_ops.errors import WorkLimit


class Parser(argparse.ArgumentParser):
    def error(self, _message):
        raise ValueError('Invalid arguments')


def save(path, report):
    raw = (json.dumps(report, indent=2, allow_nan=False)+'\n').encode()
    if len(raw) > docs.MAX_DOCUMENT:
        raise ValueError('Output too large')
    if os.name != 'nt':
        return deployment_plan.write_exclusive(path, raw)
    # On Windows rename atomically refuses a file created by another writer.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.royalty-', delete=False) as out:
            tmp = Path(out.name)
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.rename(tmp, path)
        tmp = None
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='mode', required=True)
    for mode in ('template', 'scan', 'summary'):
        cmd = commands.add_parser(mode, allow_abbrev=False)
        cmd.add_argument('--output', type=Path, required=True)
        if mode != 'template':
            cmd.add_argument('--config', required=True)
        if mode == 'scan':
            cmd.add_argument('--first', type=int, default=0, help='Zero-based index, ETH is 0')
            cmd.add_argument('--limit', type=int, default=book.PAGE)
            cmd.add_argument('--rpc-env', default='POPL_READ_RPC_URL')
        if mode == 'summary':
            cmd.add_argument('pages', nargs='+')
    stage = 'arguments'
    try:
        args = parser.parse_args(argv)
        if args.output.exists() or args.output.is_symlink():
            raise ValueError('Output exists')
        result, attention = book.template(), []
        if args.mode != 'template':
            stage = 'private review configuration'
            cfg = docs.load(args.config)
            _, assets = book.pins(cfg)
            if args.mode == 'scan':
                stage = 'pinned chain and ledger checks'
                rpc = Rpc([os.environ[args.rpc_env]], cfg['chain_id'], retries=2)
                result = book.page(rpc, cfg, first=args.first, limit=args.limit)
                attention = [row['index'] for row in result['rows'] if row['attention']]
            else:
                stage = 'page reconciliation'
                if len(args.pages) > len(assets):
                    raise ValueError('Too many pages')
                result = book.summarize(cfg, [docs.load(path) for path in args.pages])
                attention = result['attention_indices']
        stage = 'new output'
        save(args.output, result)
    except WorkLimit:
        print('Read budget reached. Reduce the page size and keep the same confirmed block.', file=sys.stderr)
        return 1
    except Exception:
        # Never echo an input path, private RPC endpoint or provider reply.
        print('Royalty review stopped during '+stage+'. Preserve earlier files and check inputs.', file=sys.stderr)
        return 1
    if args.mode == 'scan':
        end = args.first+len(result['rows'])
        print(f"Checked indices {args.first} through {end-1} of {result['total']} currencies.")
    if attention:
        print('Inspect the private results for indices '+', '.join(map(str,attention))+'.')
        return 2
    print('Read-only file saved. Token behavior and payment provenance require independent review.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
