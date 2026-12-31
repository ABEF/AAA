"""Fresh, private, simulated RC1 history and separate runtime-catalogue restore."""
from pathlib import Path
import argparse
import hashlib
import json
import runpy
import shutil
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = ROOT/'cache-popl-release-pub16/vault-rc1'
CAPSULE = LAB/'assembled'
FIXTURES = ROOT/'rehearsal/v12-backend'
MANIFEST = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
SEED = '97b86c679521ca88a28d020366a17902e060ff2c2a2204f3250bac6f5fc0ef03'
ROLES = '1ef4ea9dd7c7e468e6b7eae346aca42fe40cb4d42e1dd6cc83561ae35dd8326d'
VAULT = '0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d'
SUPPORT = {'history.py':'96007f71e6a8e00e59607247c68ad1619bfedb598cf6207a7bf649f0a5bd3c9c',
           'run.py':'b4294015b5e8ec2a5e32497f603f91321d5fb72847e10a070747a653ded01e19',
           'rpc.py':'c0c788c6055bb1a0dabee5484b80e8acbe0d642b2fbbc1c7a1f0c45768f71316'}


def need(ok, label):
    if not ok:
        raise ValueError(label)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, data):
    with p.open('xb') as f:
        f.write((json.dumps(data,sort_keys=True,indent=2)+'\n').encode())


def main(out):
    need(sys.flags.isolated and sys.dont_write_bytecode and out.parent==LAB, 'isolated scratch only')
    loader = HERE/'vault_rc_review.py'
    need(sha(loader)=='1affee5f57d773928dc3fac70de60fc034fd1be1d954128ea6045d27f47b791b','loader')
    need(sha(CAPSULE/'release/popl.json')==sha(ROOT/'release/vault-rc1/popl.json')==MANIFEST,'RC1')
    runpy.run_path(str(loader))['load'](CAPSULE)
    for name,pin in SUPPORT.items():
        need(sha(FIXTURES/name)==pin,'synthetic helper')
    sys.path.extend((str(FIXTURES),str(ROOT)))
    from rpc import _Lab, Fresh7API
    from run import build_prefix
    from frontend_api import history_recovery as recovery, runtime_catalogue as catalogue
    from frontend_api.service import Projection
    from zzz_ops.abi import keccak256
    roles = LAB/'handoff/private-roles.json'
    seed = LAB/'walletmove23a/cutover/private-genesis.json'
    need(sha(seed)==SEED and sha(roles)==ROLES,'fixture')
    code = json.loads(seed.read_bytes())['alloc'][json.loads(roles.read_bytes())[0]['vault']]['code']
    need('0x'+keccak256(bytes.fromhex(code[2:])).hex()==VAULT,'actual vault code')
    out.mkdir(exist_ok=False)
    case = unittest.TestCase()
    try:
        # Keep the mock graph and chain explicit. The captured Vault is used
        # only for eth_getCode and identity admission, never as an EVM here.
        lab = _Lab(out,True,Fresh7API(case),'http://127.0.0.1:1')
        config = lab.config
        vault = config['contracts']['vault']
        need(vault['address']==lab.c['vault'] and vault['code_hash']!=VAULT,'synthetic target')
        vault['code_hash'] = VAULT
        lab.rpc.codes[vault['address']] = code
        build_prefix(lab,out)
        lab.finalize()
        backup, restored = out/'backup',out/'restored'
        manifest, pin = recovery.backup(config,backup)
        verified, receipt = recovery.restore(backup,pin,restored)
        need(verified==manifest and receipt==sha(restored/'restore.json'),'receipt')
        cp = manifest['checkpoint']
        need(cp['sha256']==sha(out/'checkpoint.json')==sha(restored/'checkpoint.json'),'checkpoint')
        # Independently retain the exact static runtime index and bodies.
        copy = out/'separate'
        copy.mkdir()
        original = out/'catalogue.json'
        external = copy/'rc1.json'
        shutil.copyfile(original,external)
        shutil.copytree(catalogue.body_directory(original),catalogue.body_directory(external))
        recovered = recovery._materialize(recovery.load_config(restored/'profile.json'),restored)
        need(not Path(recovered['runtime_catalogue']['path']).exists(),'unexpected embedded catalogue')
        recovered['runtime_catalogue']['path'] = str(external)
        check = catalogue.check(recovered,external,config['runtime_catalogue']['sha256'])
        need(check['all_ethereum_keccak_recomputed'],'catalogue')
        stamp = lab.history.timestamp(99)
        need(stamp>=cp['earliest_served_timestamp'],'short window')
        details = dict(release=MANIFEST,script=sha(Path(__file__)),support=SUPPORT,seed=SEED,roles=ROLES,
                       vault_runtime=VAULT,manifest=pin,receipt=receipt,catalogue=sha(external),
                       runtime_count=check['runtime_count'],checkpoint=cp['sha256'],anchor=cp['anchor']['number'],
                       tip=99,covered_seconds=stamp-cp['anchor']['timestamp'],assets=66,nfts=1000)
        write(out/'prepared.json',details)
        print('Isolated restore ready',flush=True)
        recovered['rpc_urls'] = [lab.url]
        a,b = [Projection(x,lab.rpc,clock=lambda:stamp) for x in (config,recovered)]
        need(a.identity!=b.identity,'location identity')
        owners = sorted(set(lab.owners.values()))
        need(len(owners)==4,'ownership')
        digest = hashlib.sha256()
        for owner in owners:
            for page in [-1,*range(0,66,4)]:
                def view(p):
                    result = p.wallet_summary_all(owner,99) if page < 0 else p.wallet_aggregate(owner,99,page)
                    for item in ([result] if page<0 else [result,result['earnings']]):
                        need(item['provenance'].pop('configuration_sha256')==p.identity,'wrong reader')
                    return json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
                expected = view(a)
                need(expected==view(b),'restored wallet differs')
                digest.update(expected)
            print('Matched full wallet',flush=True)
        for k,m in list(sys.modules.items()):
            if k.split('.')[0] in ('frontend_api','keeper','indexer','zzz_ops') and getattr(m,'__file__',None):
                need(Path(m.__file__).resolve().is_relative_to(CAPSULE),'unexpected source')
        need(recovery.verify(restored,pin)==manifest and receipt==sha(restored/'restore.json'),'post-read drift')
        details.update(wallets=4,earnings_pages=68,matched_sha256=digest.hexdigest(),
                       submitted_transactions=0,deployment=False,sealing=False,production_approved=False,
                       scope='Isolated synthetic addresses, code responses, logs, prices, getter and helper replies. Exact RC1 Vault runtime bytes for identity. No chain, real-provider performance, canonical completeness or host adoption.')
        write(out/'result.json',details)
    finally:
        case.doCleanups()


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--output',type=Path,required=True)
    main(parser.parse_args().output.resolve())
