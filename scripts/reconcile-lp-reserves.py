"""Audit liquid LP reserves at one confirmed block, without a signer."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops import deployment_plan, lp_reserves, operator_review as docs
from zzz_ops.rpc import Rpc


class Parser(argparse.ArgumentParser):
    def error(self, _message):
        raise ValueError('Invalid arguments')


def write(path, data):
    raw = (json.dumps(data, indent=2, allow_nan=False)+'\n').encode()
    if len(raw) > docs.MAX_DOCUMENT:
        raise ValueError('Oversized report')
    if os.name != 'nt':
        return deployment_plan.write_exclusive(path, raw)
    # On Windows rename refuses an existing destination, even after a race.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.lp-books-', delete=False) as out:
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
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('template', 'scan'):
        sub = modes.add_parser(mode, allow_abbrev=False)
        sub.add_argument('--output', type=Path, required=True)
        if mode == 'scan':
            sub.add_argument('--config', required=True)
            sub.add_argument('--rpc-env', default='POPL_READ_RPC_URL')
    stage = 'arguments'
    try:
        args = parser.parse_args(argv)
        if args.output.exists() or args.output.is_symlink():
            raise ValueError('Existing file')
        report = lp_reserves.template()
        if args.mode == 'scan':
            stage = 'private configuration'
            cfg = docs.load(args.config)
            lp_reserves.pins(cfg)
            rpc = Rpc([os.environ[args.rpc_env]], cfg['chain_id'], retries=2)
            stage = 'canonical observation'
            report = lp_reserves.review(rpc, cfg)
        stage = 'exclusive output'
        write(args.output, report)
    except lp_reserves.Mismatch as exc:
        print(str(exc)+'. Review stopped. No usable new result.', file=sys.stderr)
        return 1
    except Exception:
        # Keep endpoints, filesystem paths, provider bodies and private inputs out of logs.
        print('LP review stopped during '+stage+'. No usable new result.', file=sys.stderr)
        return 1
    if report.get('attention'):
        print('Inspect flagged balances separately by contract and currency. No funds moved.')
        return 2
    print('Saved read-only file. No payment, burn or release approval.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
