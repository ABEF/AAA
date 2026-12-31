"""Join private wallet queues to an independently pinned authority comparison. Offline only."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops import authority_queue as queue, deployment_plan, operator_review as docs


def save(path, result):
    raw = (json.dumps(result, indent=2, allow_nan=False)+'\n').encode('ascii')
    if len(raw) > queue.LIMIT:
        raise ValueError('output limit')
    if os.name != 'nt':
        return deployment_plan.write_exclusive(path, raw)
    # Windows rename will not replace a competing destination.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.queue-', delete=False) as out:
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
        raise ValueError('arguments')


def main(argv=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument('mode', choices=('template', 'check'))
    parser.add_argument('--config', required=True)
    parser.add_argument('--comparison', required=True, type=Path)
    parser.add_argument('--comparison-sha256', required=True)
    parser.add_argument('--inventory')
    parser.add_argument('--output', type=Path, required=True)
    stage = 'arguments'
    try:
        args = parser.parse_args(argv)
        if (args.inventory is not None) != (args.mode == 'check'):
            raise ValueError('inventory')
        stage = 'private comparison and config'
        cfg = docs.load(args.config)
        with args.comparison.open('rb') as stream:
            raw = stream.read(queue.LIMIT+1)
        if args.mode == 'template':
            result = queue.template(cfg, raw, args.comparison_sha256)
        else:
            stage = 'wallet inventory and comparison'
            inventory = docs.load(args.inventory, queue.LIMIT)
            result = queue.review(cfg, raw, args.comparison_sha256, inventory)
        stage = 'exclusive output'
        save(args.output, result)
    except Exception:
        print('Queue review stopped during '+stage+'. Preserve earlier files and check inputs.', file=sys.stderr)
        return 1
    if result.get('attention'):
        print('Stop and reconcile the flagged operations and authority history privately.')
        return 2
    print('Offline file saved. Wallet coverage, signatures and live execution remain unverified.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
