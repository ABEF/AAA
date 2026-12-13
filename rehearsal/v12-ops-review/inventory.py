"""Inventory or verify exact V12 keeper review files without importing candidate code.

The reviewed SHA-256 must come from a trusted source independent of the copy being checked.
Never pass this inventory to a scheduler, backup writer or signer.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[2]
START = ('keeper/monitor.py', 'keeper/ops.py', 'keeper/operation_review.py',
         'scripts/keeper-recovery.py', 'scripts/keeper-alerts.py',
         'scripts/keeper-schedule.py', 'scripts/keeper-sidecar-recovery.py')
UNITS = tuple('keeper/zzz-keeper'+suffix for suffix in (
    '.service','-backup.service','-backup.timer','-observer.service','-observer.timer'))
RECORD = 'evidence/v12-ops-review-20261213/'
LAB = 'rehearsal/v12-ops-review/'
GRAPH = 'evidence/v12-guard-graph-20261213/'
LAYER = ('decision.json','recovery.json')
LIMIT = 1 << 20


def need(ok):
    if not ok:
        raise ValueError('Keeper source comparison refused')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    before = path.lstat()
    need(stat.S_ISREG(before.st_mode) and before.st_size <= LIMIT and path.resolve()==path)
    with path.open('rb') as f:
        data = f.read(LIMIT+1)
    after = path.lstat()
    need(len(data)==before.st_size and (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==
         (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns))
    return data


def local_imports(tree):
    for node in ast.walk(tree):
        if isinstance(node,ast.Call):
            need(not (isinstance(node.func, ast.Name) and node.func.id in ('__import__','exec','eval'))
                 and not (isinstance(node.func,ast.Attribute) and node.func.attr=='import_module'))
        if isinstance(node,ast.Import):
            modules = [v.name for v in node.names]
        elif isinstance(node,ast.ImportFrom):
            need(not node.level and bool(node.module))
            modules = [node.module]
            if node.module in ('keeper','zzz_ops'):
                modules.extend(node.module+'.'+v.name for v in node.names)
        else:
            continue
        for name in modules:
            base, *rest = name.split('.')
            if base in sys.stdlib_module_names or base=='__future__':
                continue
            need(base in ('keeper','zzz_ops') and len(rest)<=1)
            yield base+'/__init__.py'
            if rest:
                need(rest[0].isidentifier())
                yield base+'/'+rest[0]+'.py'


def tuple_literal(tree, field):
    values = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
              and any(isinstance(t,ast.Name) and t.id==field for t in node.targets)]
    need(len(values)==1 and type(values[0]) is tuple and all(type(x) is str for x in values[0]))
    return values[0]


def manifest():
    files, trees = {}, {}
    pending = list(START)
    while pending:
        path = pending.pop()
        if path in files:
            continue
        raw = read(ROOT/path)
        files[path] = sha(raw)
        tree = ast.parse(raw, filename=path)
        trees[path] = tree
        pending.extend(local_imports(tree))
        need(len(files)<=100)
    thirteen = tuple_literal(trees['keeper/health.py'],'SOURCE_FILES')
    need(thirteen==tuple_literal(trees['keeper/recovery_bundle.py'],'SOURCE_FILES'))
    need(len(set(thirteen))==len(thirteen)==13 and set(thirteen)<=set(files))
    nineteen = set(thirteen) | set(tuple_literal(trees['keeper/recovery_bundle.py'],'PRODUCER_FILES')) | {
        'keeper/alerts.py','scripts/keeper-alerts.py','keeper/scheduling.py','scripts/keeper-schedule.py'}
    need(len(nineteen)==19 and nineteen<=set(files))
    # The 19-file scheduler and the 13-file heartbeat retain their original
    # memberships. Check cold dependencies used only during recovery as well.
    extras = sorted(set(files)-nineteen)
    need({'zzz_ops/ethereum_fees.py','keeper/watchdog.py','keeper/operation_review.py',
          'keeper/sidecar_recovery.py','zzz_ops/physical_portfolio.py'} <= set(extras))
    aux = [*UNITS, LAB+'graph.py', LAB+'receipts.py', LAB+'inventory.py',
           GRAPH+'INDEX.json', GRAPH+'GAS.json', GRAPH+'POPULATION.json',
           *(RECORD+f for f in LAYER)]
    # Include the exact rehearsal inputs and source references previously admitted
    # for the guarded graph, never a path controlled by a runtime config.
    graph_raw = read(ROOT/GRAPH/'INDEX.json')
    need(sha(graph_raw)=='b367a306cf2dd011fe874212772ab60040baaeb69c9c6b03eb6a216c4c6ce456')
    pins = json.loads(graph_raw)['source_and_receipt_sha256']
    for name,pin in pins.items():
        need(sha(read(ROOT/name))==pin)
    return dict(schema=1,kind='offline_v12_keeper_review', keeper_service_approved=False,
                production_approved=False, signing=False, journal_adoption=False,
                review_scope='Exact project Python imports for listed entry points, five unit templates and rehearsal records. No runtime, signer, provider or installation attestation.',
                roots=START, python_files_sha256=files, additional_to_legacy_19=extras,
                review_inputs_sha256={k:sha(read(ROOT/k)) for k in aux})


def encode(data):
    return (json.dumps(data,sort_keys=True,indent=2)+'\n').encode()


def verify(expected, trusted_pin, actual):
    need(type(trusted_pin) is str and re.fullmatch('[0-9a-f]{64}',trusted_pin) and
         sha(expected)==trusted_pin and expected==encode(actual))


def run():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', metavar='REVIEWED_SHA256')
    mode.add_argument('--output', type=Path)
    opt = cli.parse_args()
    current = manifest()
    if opt.check is not None:
        verify(read(ROOT/RECORD/'INDEX.json'),opt.check,current)
    else:
        with opt.output.open('xb') as f:
            f.write(encode(current))
    print('Offline V12 review only:', len(current['python_files_sha256']),
          'Python files,', len(current['additional_to_legacy_19']),'additional files')


if __name__=='__main__':
    try:
        run()
    except (OSError,ValueError,TypeError,SyntaxError,KeyError):
        raise SystemExit('Keeper source comparison refused. Preserve the reviewed copy.') from None
