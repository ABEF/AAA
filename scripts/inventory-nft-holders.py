"""Bounded read-only inventory and offline summary; no wallet or signer."""
import argparse
import json
import math
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops.holder_preflight import scan_page, summarize
from zzz_ops.rpc import Rpc, RpcError
from zzz_ops.errors import WorkLimit


class _Parser(argparse.ArgumentParser):
    def error(self, _message):
        # Default argparse diagnostics echo invalid values, which could be an
        # accidentally pasted provider credential. Public --help stays standard.
        raise ValueError('Invalid inventory arguments')


def read_json(path, *, remaining=None):
    # Bound the read itself, not merely the bytes already allocated in memory.
    limit = 2 * 1024 * 1024
    if remaining is not None:
        limit = min(limit, remaining[0])
    with Path(path).open('rb') as source:
        raw = source.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('Inventory input exceeds bound')
    if remaining is not None:
        remaining[0] -= len(raw)
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate inventory JSON key')
            result[key] = value
        return result
    def reject_constant(_value):
        raise ValueError('Nonfinite inventory JSON number')
    def finite_float(value):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError('Nonfinite inventory JSON number')
        return number
    try:
        return json.loads(raw, object_pairs_hook=unique,
                          parse_constant=reject_constant, parse_float=finite_float)
    except RecursionError:
        raise ValueError('Inventory JSON parser exceeded its nesting limit') from None


def main():
    parser = _Parser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('scan', 'summarize', 'approval-history', 'approval-join', 'approvals', 'approval-summary'):
        sub = modes.add_parser(mode, allow_abbrev=False)
        sub.add_argument('--output', required=True)
        if mode in ('summarize', 'approval-summary', 'approval-join'):
            sub.add_argument('pages', nargs='+')
        if mode not in ('summarize', 'approval-summary'):
            sub.add_argument('--config', required=True)
        if mode in ('scan', 'approval-history', 'approvals'):
            sub.add_argument('--rpc-env', default='POPL_READ_RPC_URL')
        if mode in ('scan', 'approvals'):
            sub.add_argument('--first', type=int, default=1)
            sub.add_argument('--limit', type=int, default=50 if mode == 'scan' else 15)
        if mode in ('approval-history', 'approval-join'):
            sub.add_argument('--first-block', type=int, required=True)
        if mode == 'approval-history':
            sub.add_argument('--last-block', type=int, help='Produce one inclusive history segment for approval-join')
        if mode == 'approvals':
            sub.add_argument('--part', type=int, default=1)
        if mode in ('approvals', 'approval-summary'):
            sub.add_argument('--history', required=True)
            sub.add_argument('--aborting', action='store_true')
    try:
        args = parser.parse_args()
        if args.mode.startswith('approval'):
            from zzz_ops import holder_approvals as grants
        if args.mode in ('scan', 'approval-history', 'approvals'):
            cfg = read_json(args.config)
            rpc = Rpc([os.environ[args.rpc_env]], cfg['chain_id'], retries=2)
            if args.mode == 'scan':
                report = scan_page(rpc, cfg, first=args.first, limit=args.limit)
            elif args.mode == 'approval-history':
                report = grants.discover(rpc, cfg, args.first_block, last_block=args.last_block)
            else:
                report = grants.scan(rpc, cfg, read_json(args.history), first=args.first, limit=args.limit,
                                     part=args.part, aborting=args.aborting)
            status = 0
        else:
            if len(args.pages) > 1000:
                raise ValueError('Too many pages')
            if args.mode == 'summarize':
                report = summarize([read_json(p) for p in args.pages])
                status = 0 if report['complete'] and not report['unresolved_contract_holders'] else 2
            else:
                remaining = [16 * 1024 * 1024]
                pages = [read_json(p, remaining=remaining) for p in args.pages]
                if args.mode == 'approval-join':
                    report = grants.join(pages, read_json(args.config), args.first_block)
                    status = 0
                else:
                    report = grants.summarize(pages, read_json(args.history), aborting=args.aborting)
                    owners = report['inventory']
                    status = 2 if (not owners['complete'] or owners['unresolved_contract_holders'] or
                                   report['per_token'] or report['collection_wide']) else 0
        raw = json.dumps(report, indent=2) + '\n'
        if args.mode.startswith('approval') and len(raw.encode('utf-8')) > 2 * 1024 * 1024:
            raise ValueError('Approval output exceeds bound')
        # Never overwrite an older successful observation after a failed retry.
        with Path(args.output).open('x', encoding='utf-8', newline='\n') as out:
            out.write(raw)
        if args.mode == 'approvals':
            print(f"Operator part {report['part']} of {report['parts']} for this ordinal page.")
        if args.mode == 'approval-summary':
            print('Independently verify creation blocks, log completeness and current permissions.')
        print('Inventory saved. This is read-only evidence, not migration approval.')
        return status
    except (ValueError, KeyError, TypeError, OSError, RpcError, WorkLimit, RecursionError, OverflowError):
        # Provider URLs can contain credentials: do not expose exception details.
        print('Inventory failed; no new successful report. Check configuration, permissions, canonical block and RPC availability.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
