"""Review a sealed V12 authority change. No signer, transactions or journal writes."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops import authority_turnover as audit
from zzz_ops import operator_review as docs
from zzz_ops import deployment_plan
from zzz_ops.rpc import Rpc

MAX_FILE = 2 * 1024 * 1024


def save(path, raw):
    if os.name != 'nt':
        return deployment_plan.write_exclusive(path, raw)
    # Windows rename refuses an existing destination, including one created
    # after argument validation. Some Windows workspaces disable hard links.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.turnover-', delete=False) as out:
            temporary = Path(out.name)
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.rename(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


class Parser(argparse.ArgumentParser):
    def error(self, _message):
        raise ValueError('Invalid review arguments')


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('template', 'capture', 'compare'):
        cmd = modes.add_parser(mode, allow_abbrev=False)
        cmd.add_argument('--output', type=Path, required=True)
        if mode != 'template':
            cmd.add_argument('--config', required=True)
            cmd.add_argument('--rpc-env', default='POPL_READ_RPC_URL')
        if mode == 'compare':
            cmd.add_argument('--witness', required=True)
    stage = 'arguments'
    try:
        args = parser.parse_args(argv)
        if args.output.exists() or args.output.is_symlink():
            raise ValueError('Output exists')
        result = audit.template()
        if args.mode != 'template':
            stage = 'private inputs'
            cfg = docs.load(args.config)
            audit.pins(cfg)
            witness = docs.load(args.witness, MAX_FILE) if args.mode == 'compare' else None
            if args.mode == 'compare' and type(witness) is not dict:
                raise ValueError('Witness required')
            stage = 'read-only RPC configuration'
            rpc = Rpc([os.environ[args.rpc_env]], cfg['chain_id'], retries=2)
            stage = 'pinned observations, grant or receipt checks'
            result = audit.inspect(rpc, cfg, witness)
        stage = 'new output'
        raw = (json.dumps(result, indent=2, allow_nan=False)+'\n').encode()
        if len(raw) > MAX_FILE:
            raise ValueError('Output size')
        save(args.output, raw)
    except Exception:
        # Never echo credentials, raw RPC diagnostics or private paths.
        print('Authority review stopped during '+stage+'. Preserve earlier files and check inputs.', file=sys.stderr)
        return 1
    if args.mode == 'compare' and result['attention']:
        print('Manual review required. Check attention and changes in the private output.')
        return 2
    print('Read-only file saved. Independently review wallet queues, earlier grants and provider coverage.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
