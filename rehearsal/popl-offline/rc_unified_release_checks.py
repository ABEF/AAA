"""Unsigned joined release review on pinned synthetic bindings.

Run from the nominated private lab using python -I -B SCRIPT BUILDER_SHA256 a.
The final letter names a new work46/admit* directory. No operating inputs.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[2]
BUILDER = ROOT/'rehearsal/popl-complete/rc1_unified_release.py'
LAB = ROOT/'cache-popl-release-pub16/vault-rc1'
WORK = LAB/'work46'
GUARDED = LAB/'krel45a/candidate'
READER = LAB/'release40/candidate'
PRINCIPAL = LAB/'work43/reader'
JOINED = WORK/'joined'
ORIGINAL = '439dbdc24eddd351650c0b093823007803cf4cdf09ccf9bf45ff3d861ecfaebe'
TREE = '6b5d79a6b7b6b527ee83b713624d579e04e406983cafa9bb0e467a9dfcf9359b'
KEEPER = '35f6c7713968126099ba6d1b88ccdeb427b548249137d1b2474073033d609895'
GRAPH = '496c8f23f0b07b920409358f6e6bc6d702caacd950238ab2742677b0b82ba026'
SALE = '7ac78ff1021cac43071bc88776ba6c4d766904356278369f6cc8183304566264'
CATALOGUE = 'frontend_api/runtime_catalogue.py'
CHANGED = (CATALOGUE, 'frontend_api/read_batch/WalletPrincipalBatch.sol',
           'frontend_api/read_batch/WalletPrincipalBatch.json',
           'zzz_ops/principal_page.py', 'scripts/reconcile-principal.py')
COMPANION = 'scripts/check-v12-construction.py'
CONSUMER = 'scripts/check-guarded-v12-consumers.py'
MANIFEST = 'release/popl.json'


def need(value, stage):
    if not value:
        raise ValueError(stage)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inventory(folder, pin):
    need(folder.resolve(strict=True) == folder, 'path')
    files = {}
    for here, dirs, names in os.walk(folder):
        for name in dirs + names:
            path = Path(here)/name
            need(path.resolve(strict=True) == path and not path.is_symlink(), 'indirect')
        for name in names:
            path = Path(here)/name
            meta = path.stat()
            need(path.is_file() and meta.st_nlink == 1 and meta.st_size <= 32<<20, 'member')
            files[path.relative_to(folder).as_posix()] = digest(path)
    need(len(files) == 2466 and sha256(json.dumps(files,sort_keys=True).encode()).hexdigest() == pin, 'tree')
    return files


def synthetic(name, pin):
    path = LAB/'config23c'/name
    need(path.resolve(strict=True) == path and path.is_file() and path.stat().st_size <= 1<<20, 'fixture')
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == pin, 'fixture_pin')
    return json.loads(raw)


def refuse(fn, cause):
    try:
        fn()
    except ValueError as exc:
        need(cause in str(exc), 'unexpected_refusal')
    else:
        raise ValueError('missed_refusal')


def offline(event, args):
    if event.startswith('socket.'):
        raise RuntimeError('No network during draft validation')


def graph_check(report):
    # The approved fixture supplies only a synthetic graph and sale. Construct
    # both drafts in memory and leave service paths unopened.
    graph, sale = synthetic('graph.json',GRAPH), synthetic('sale.json',SALE)
    admission = runpy.run_path(str(JOINED/COMPANION))
    admission['load_release'](JOINED)
    consumer = runpy.run_path(str(JOINED/CONSUMER))
    from frontend_api import service, portfolio_v6, runtime_catalogue
    worker = consumer['keeper']
    D = consumer['D']
    need(D.ROOT == JOINED and consumer['RELEASE'] == KEEPER and
         Path(runtime_catalogue.__file__).resolve() == JOINED/CATALOGUE, 'import')
    base = graph['policy_plan']
    records = {**base['contracts'], **graph['contracts'],
               'seadrop':dict(address=D.SEADROP, runtime_keccak256=D.SEADROP_HASH)}

    def role(name):
        return records[consumer['ROLE'].get(name,name)]

    def binding(name):
        return dict(address=role(name)['address'],code_hash=role(name)['runtime_keccak256'])

    api_roles = service.ROLES + ('principal_exit','rewards_canonical','seadrop_mint','seadrop') + portfolio_v6.ROLES
    api = dict(schema=2, chain_id=4663, deployment_block=40, deployment_block_hash='0x'+'22'*32,
               confirmations=12, max_block_age_seconds=120, rpc_urls=['http://127.0.0.1:1'],
               mint_integration_version=3, mint_artwork_profile=3, canonical_schema=12,
               accounting_version=7, execution_price_version=1, protocol_policy_version=2,
               fee_intake_version=1, custody_version=5, royalty_reporting=dict(schema=5, converter=None),
               contracts={k:binding(k) for k in api_roles},
               assets=[dict(address=D.ZERO,code_hash=None,decimals=18,symbol='ETH'),
                       dict(binding('zzz'),decimals=18,symbol='ZZZ')])
    keeper = dict(worker.REQUIRED,chain_id=4663, confirmations=12, sender=base['lp_rewards']['keeper'],
                  state_path='unused',lock_path='unused-lock',health_path='unused-health',
                  reviewed_for_live_use=False,contracts={k:role(k)['address'] for k in worker.ROLES},
                  code_hashes={k:role(k)['runtime_keccak256'] for k in (*worker.ROLES,'idle_compounding_budget')},
                  idle_compounding_budget=role('idle_compounding_budget')['address'])
    result = consumer['check'](graph,sale,api,keeper,JOINED)
    need(result['keeper_sources_sha256']==KEEPER and result['source_capsule_checked'] is True and
         (result['backend_contracts'],result['keeper_contracts'],result['projected_contracts'],
          result['immutable_words'])==(26,22,39,1141) and
         all(result[k] is False for k in ('production_approved','configuration_adopted','deployment_verified',
             'deployment_anchor_verified','operational_policy_verified','history_verified','rpc_performed',
             'transaction_submitted')), 'consumer')
    need(result['keeper_identity']==worker.keeper_identity(keeper), 'identity')
    check = consumer['check_consumers']
    for draft, account in ((dict(api,confirmations=11),keeper),(api,dict(keeper,confirmations=11)),
                           (api,dict(keeper,sender=base['governance']))):
        refuse(lambda:check(graph,records,draft,account),'Guarded consumer mismatch')
    for key, module in tuple(sys.modules.items()):
        if key.split('.')[0] in ('frontend_api','keeper','zzz_ops','indexer'):
            need(Path(module.__file__).resolve().is_relative_to(JOINED),'mixed_import')
    report.update(consumer=result, fixture_sha256=dict(graph=GRAPH,sale=SALE),
                  refused_drafts=['backend_depth','keeper_depth','keeper_sender'])
    return admission['load_release']


def exercise(scratch, report):
    codes = report['exit_codes']

    def cli(case, expected, *args):
        result = subprocess.run([sys.executable,'-I','-B',str(BUILDER),*map(str,args)],
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=210)
        codes[case] = result.returncode
        need(result.returncode == expected, 'cli')
        if not expected:
            need(not result.stderr, 'cli_stderr')
            return json.loads(result.stdout)
        need(not result.stdout and b'Traceback' not in result.stderr and
             (b'refused' in result.stderr.lower() if expected == 1 else b'usage:' in result.stderr), 'wrong_error')

    check = cli('joined',0,'--verify',JOINED)
    need(check['mode']=='verified' and check['corrected_reader_included'] is True and
         check['principal_read_profile']=='static_page_arbsys_1' and check['tree_sha256']==TREE and
         check['keeper_sha256']==KEEPER and check['production_approved'] is False, 'profile')
    old, new = inventory(GUARDED,ORIGINAL), inventory(JOINED,TREE)
    changed = sorted(name for name in old if old[name]!=new[name])
    need(changed==sorted((*CHANGED, MANIFEST, COMPANION, 'POPL.json')) and
         check['manifest_sha256']==new[MANIFEST], 'change_scope')
    before, after = [json.loads((root/MANIFEST).read_bytes()) for root in (GUARDED,JOINED)]
    services = {n:new[n] for n in before['service_sha256']}
    need(len(services)==176 and after==dict(before,service_sha256=services) and
         new[CATALOGUE]==digest(READER/'service'/CATALOGUE) and
         all(new[n]==digest(PRINCIPAL/'service'/n) for n in CHANGED) and
         (JOINED/'web/v12/release.js').read_bytes().strip().endswith(b'export const RELEASE = null;'),
         'composition')
    report.update(tree_sha256=TREE, guarded_input_sha256=ORIGINAL, changed=changed,
                  unchanged=len(new)-len(changed), service_files=len(services))
    sys.addaudithook(offline)
    load_release = graph_check(report)
    cli('keeper_only',1,'--verify',GUARDED)
    cli('reader_only',1,'--verify',READER)
    cli('principal_only',1,'--verify',PRINCIPAL)
    base = ('--guarded',GUARDED,'--reader',READER)
    out = scratch/'candidate'
    cli('missing_principal',2,*base,'--output',out)
    cli('reader_as_principal',1,*base,'--principal',READER,'--output',out)
    need(not out.exists(), 'partial')
    built = cli('reproduced',0,*base,'--principal',PRINCIPAL,'--output',out)
    need(built==dict(check,mode='built') and inventory(out,TREE)==new,'reproduction')
    # Only the disposable reconstruction changes. Never import altered code.
    old_load = runpy.run_path(str(GUARDED/COMPANION))['load_release']
    refuse(lambda:old_load(out),'release identity')
    refuse(lambda:load_release(GUARDED),'release identity')
    refused = []
    for name in (*CHANGED,'keeper/monitor.py',MANIFEST,COMPANION,'POPL.json'):
        trial = out/name
        # The reader source has the pre-guard monitor. Other prior bytes
        # come from the guarded assembly without the reader corrections.
        previous = READER/'service'/name if name=='keeper/monitor.py' else GUARDED/name
        need(digest(previous)!=new[name],'control')
        trial.write_bytes(previous.read_bytes())
        if name in services:
            refuse(lambda:load_release(out),'service source pin')
            refused.append(name)
        cli('substitute_'+name,1,'--verify',out)
        trial.write_bytes((JOINED/name).read_bytes())
    need(len(refused)==6 and cli('restored',0,'--verify',out)==check and digest(BUILDER)==sys.argv[1],
         'final')
    report.update(companion_service_refusals=refused, companion_release_refusals=2,
                  cli_refusals=sum(v!=0 for v in codes.values()), result='verified_offline')


def main():
    need(sys.flags.isolated and sys.flags.dont_write_bytecode and len(sys.argv)==3 and
         re.fullmatch('[a-z]',sys.argv[2]) and WORK.resolve(strict=True)==WORK and
         BUILDER.resolve(strict=True)==BUILDER and digest(BUILDER)==sys.argv[1], 'arguments')
    scratch = WORK/('admit'+sys.argv[2])
    scratch.mkdir(mode=0o700)
    report = dict(result='incomplete', builder_sha256=sys.argv[1], checks_sha256=digest(Path(__file__)),
                  exit_codes={}, production_approved=False, configuration_adopted=False,
                  scope='Offline release assembly, companion source admission and guarded consumer projection '
                        'using pinned synthetic graph and sale. No RPC, operating journal or contract execution.')
    try:
        exercise(scratch,report)
    except Exception as exc:
        report['failure_type'] = type(exc).__name__
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        report['failure_line'] = tb.tb_lineno
        report['failure_file'] = Path(tb.tb_frame.f_code.co_filename).name
    with (scratch/'result.json').open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(report,stream,sort_keys=True,indent=2)
        stream.write('\n')
    print(report['result'])
    return int(report['result']!='verified_offline')


if __name__=='__main__':
    sys.exit(main())
