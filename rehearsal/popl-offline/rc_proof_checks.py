"""Focused proof comparisons using the two private synthetic RC1 sale files."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys

TOOL = '75afd5b0c2bd5371207e240a8a9995049a544832f83e248133983fb22e51a737'
PINS = ['24d23ec5756690880abe490361644018c0aa667b72f396868180508eb8beda8d',
        '7ac78ff1021cac43071bc88776ba6c4d766904356278369f6cc8183304566264']


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def changed_orders(a, b, trail=''):
    if isinstance(a, dict):
        if list(a) != list(b):
            yield trail
        for key in a:
            yield from changed_orders(a[key], b[key], trail + '.' + key)
    elif isinstance(a, list):
        for i, j in zip(a, b, strict=True):
            yield from changed_orders(i, j, trail + '[]')


def exercise(home):
    capsule = home/'assembled'
    tool = Path(__file__).with_name('rc_proof.py')
    require(sha(tool) == TOOL, 'Unreviewed comparison tool')
    gate = runpy.run_path(str(tool))
    drop = gate['load'](capsule)
    paths = [home/s/'sale.json' for s in ('config23b', 'config23c')]
    raw, other = (gate['read'](s, drop.MAX_OUTPUT) for s in paths)
    require([gate['digest'](blob) for blob in (raw, other)] == PINS, 'Unexpected synthetic file')
    one, two = [drop.decode(b, drop.MAX_OUTPUT) for b in (raw, other)]
    orders = sorted(changed_orders(one, two))
    require(orders == ['.request.source_sha256', '.source_sha256'], 'Unexpected ordering difference')
    require(drop.render(one) == raw and drop.render(two) == other and
            drop.canonical(one) == drop.canonical(two), 'Different content or format')
    proc = subprocess.run([sys.executable, '-I', '-B', str(tool), '--source-capsule', str(capsule),
                           '--original', str(paths[0]), '--original-sha256', PINS[0],
                           '--candidate', str(paths[1])], capture_output=True, timeout=90)
    require(proc.returncode == 2 and not proc.stderr, 'CLI serialization status')
    cli = json.loads(proc.stdout)
    require(cli['result'] == 'serialization_only' and not cli['raw_pin_matches'] and
            cli['same_merkle_root'] and cli['same_review_hash'] and not cli['changed_request_fields']
            and not cli['production_approved'] and not cli['ready_for_submission'], 'CLI comparison')

    def compare(candidate, original=raw, pin=PINS[0]):
        return gate['compare'](drop, capsule, original, pin, candidate)

    status, identical = compare(raw)
    require(status == 0 and identical['raw_pin_matches'], 'Identical artifact')
    drift = {}
    for field in ('public_window', 'allowlist'):
        request = deepcopy(one['request'])
        if field == 'public_window':
            request[field]['end'] = str(int(request[field]['end']) + 1)
        else:
            request[field].pop()
        candidate = drop.render(drop.prepare(request, source_capsule=capsule))
        status, review = compare(candidate)
        require(status == 3 and review['same_merkle_root'] == (field == 'public_window')
                and not review['same_review_hash'] and not review['raw_pin_matches']
                and review['changed_request_fields'] == [field], 'Changed sale terms')
        drift[field] = review

    proof = deepcopy(one)
    proof['proofs'][0]['proof'][0] = '0x' + '1'*64
    sources = deepcopy(one)
    sources['request']['source_sha256']['zzz_ops/opensea_drop.py'] = '2'*64
    refusals = {
        'wrong original digest': (raw, raw, PINS[1]),
        'duplicate schema key': (b'{"schema":1,' + other[1:],),
        'tampered proof': (drop.render(proof),),
        'changed source': (drop.render(sources),),
        'boolean schema': (drop.render(dict(one, schema=True)),),
        'oversize': (b' ' * (drop.MAX_OUTPUT + 1),),
        'identical invalid pair': (b'{}', b'{}', gate['digest'](b'{}')),
    }
    for name, args in refusals.items():
        try:
            compare(*args)
        except gate['Refused'] as exc:
            expected = ('Original file differs from its reviewed SHA-256.' if name == 'wrong original digest'
                        else 'Original failed reconstruction.' if name == 'identical invalid pair'
                        else 'Candidate failed reconstruction.')
            require(str(exc) == expected, 'Unexpected refusal')
        else:
            raise ValueError('Uncaught drift')
    require([sha(p) for p in paths] == PINS and sha(tool) == TOOL, 'Inputs changed')
    return dict(schema=1, script=TOOL, checker=sha(Path(__file__)), helper=gate['HELPER'],
                manifest=sha(capsule/'release/popl.json'), producer=sha(capsule/'zzz_ops/opensea_drop.py'),
                synthetic_sources=PINS, changed_order_only=orders, comparison_statuses=[0, 3],
                cli_status=proc.returncode, refused=list(refusals), changed_reviews=drift,
                scope='Offline RC1 synthetic proof bytes and review terms only. No platform or launch authority.',
                production_approved=False, deployment=False, sealing=False, submitted_transactions=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--home', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = exercise(args.home.resolve(strict=True))
    args.output.mkdir(exist_ok=False)
    with (args.output/'result.json').open('x', encoding='ascii', newline='\n') as stream:
        stream.write(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print('RC1 offline proof comparison checks passed')
