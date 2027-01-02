"""Verify the Robinhood principal reader against retained, call-only RC1 state.

The disposable VM has no ArbSys. Model a bounded reply from that one address
at the pinned local hash. The two public height observations are separate.
"""
from argparse import ArgumentParser
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
BUILDER = HERE.parent/'popl-complete/rc1_principal.py'
TOOL = 'b7f19b8359773653558824d38d94491733df39b760aaceead23f04db942c1047'
INVENTORY = '8727a83d1153853fdc954c34d88ea382dd2b56d7a08754706ec993e6fc0d6aa8'
HEIGHT = 151529973
SYSTEM = '0x'+'0'*38+'64'
ID = 'a3b1b31d'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified(args):
    if sha(BUILDER)!=TOOL:
        raise ValueError('Builder changed')
    p = subprocess.run([sys.executable,'-I','-B',str(BUILDER),'--reader',str(args.reader),
                        '--verify',str(args.package)],capture_output=True,check=True,timeout=40)
    return json.loads(p.stdout)


def reply(height, size=32):
    # Return only for arbBlockNumber() with no extra arguments.
    return ('0x'+
        '60003560e01c63'+ID+'14366004141660195760006000fd5b7f'
        +f'{height:064x}'+f'60005260{size:02x}6000f3')


def run(args):
    pins = verified(args)
    service = args.package.resolve()/'service'
    reader = runpy.run_path(str(service/'scripts/reconcile-principal.py'))
    import zzz_ops.principal_page as page
    if not Path(page.__file__).resolve().is_relative_to(service):
        raise ValueError('Reader provenance')
    sys.path.insert(0,str(HERE))
    from rc_cold_payout import PRIOR, screen, need, number
    from fixture import RPCError

    evidence = screen.load(args.inventory/'result.json',INVENTORY)
    db = screen.load(args.inventory/'private-rows.json',evidence['rows_sha256'])
    prior = screen.load(args.fixture.parent/'result.json',PRIOR)
    seed = args.fixture/'private-genesis.json'
    allocation = screen.load(seed,prior['observed']['candidate']['seed'])
    need(evidence['seed']==sha(seed) and evidence['anvil']==sha(args.anvil),'Original state')
    art = 'service/frontend_api/read_batch/WalletPrincipalBatch.json'
    legacy = json.loads((args.reader/art).read_bytes())['creation_bytecode']
    need(sha(args.package/art)==pins['helper_sha256'],'Helper bytes')
    args.output.mkdir(mode=0o700,exist_ok=False)
    with screen.lab.Lab(args.anvil.resolve(),seed.resolve(),args.output.resolve()/'node',
                        number(allocation['timestamp'])) as node:
        node.reconstruct = False
        head = node.head()
        block = dict(blockHash=head['hash'],requireCanonical=True)
        need(node.call('eth_getCode',SYSTEM,'latest')=='0x','ArbSys stub collision')
        use = {SYSTEM:{'code':reply(HEIGHT)}}
        def call(method, params):
            need(method=='eth_call' and params[1]==block and params[0]['gas']==hex(24000000),'Request')
            return node.call(method,*params,use)
        held = []
        def refused(label, tx, overrides):
            try:
                node.call('eth_call',tx,block,overrides)
            except RPCError as e:
                need(e.args==('eth_call',3),'Unexpected refusal '+str(e.args))
                held.append(label)
            else:
                raise ValueError('Unexpected acceptance '+label)
        provider = SimpleNamespace(call=call)
        targets = dict(nft=db['nft'],vault=db['origin']['vault'],principal_exit=db['migration'])
        header = dict(hash=head['hash'],number=HEIGHT)
        context = SimpleNamespace(block=block,targets=targets,p=SimpleNamespace(chain=4663,rpc=provider))
        need(node.call('eth_call',dict(to=SYSTEM,data='0x'+ID),block,use)=='0x'+f'{HEIGHT:064x}',
             'Stub height')
        args0 = ''.join(f'{v:064x}' for v in [*(int(t,16) for t in targets.values()),1,32,HEIGHT])
        tx = dict(data='0x'+page.program().hex()+args0,gas=hex(24000000))
        refused('old_number_check',dict(tx,data=legacy+args0),use)
        refused('no_precompile',tx,{})
        for label,code in [('wrong_height',reply(HEIGHT-1)),('short',reply(HEIGHT,31)),
                           ('long',reply(HEIGHT,33)),('revert','0x60006000fd')]:
            refused(label,tx,{SYSTEM:{'code':code}})
        outcome = {}
        buckets = {int(row['bucket']):i for i,row in enumerate(db['terminal']['settlement_buckets'])}
        for first in range(1,1001,32):
            count = min(32,1001-first)
            batch = reader['PrincipalPage'](context,header,first,count)
            for i in range(first,first+count):
                token,row = reader['read_ordinal'](batch,db,i,1000)
                need([i,str(token),row['owner'],buckets[row['bucket']],str(row['shares']),
                      *map(str,row['amounts']),row['status']]==db['positions'][i-1],'Changed row')
                outcome[token] = row
            batch.finish()
        reader['reconcile_units'](db['terminal'],outcome)
        need(node.head()==head and not node.reconstruct and len(outcome)==1000,'Final state')
        calls=node.calls
    need(pins==verified(args),'Reader drift')
    result = dict(script=sha(Path(__file__)),builder=TOOL,inventory=INVENTORY,pins=pins,
        chain=4663,original_height=number(head['number']),modeled_rollup_height=HEIGHT,
        pages=32,positions=1000,held=held,calls=calls,gas_limit=24000000,submitted_transactions=0,
        production_approved=False,sealing=False,deployment=False,
        scope='Synthetic local hash and height mapping with only ArbSys overridden. Exact prior RC1 '
              'Ready inventory and balances. No deployed PoPL, external static helper or timing acceptance.')
    with (args.output/'result.json').open('xb') as f:
        f.write((json.dumps(result,indent=2,sort_keys=True)+'\n').encode())
    print('Matched 1000 positions,',len(held),'refusals,',calls,'calls.')


if __name__=='__main__':
    cli = ArgumentParser(allow_abbrev=False)
    for name in ('anvil','fixture','reader','package','inventory','output'):
        cli.add_argument('--'+name,required=True,type=Path)
    if not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        cli.error('Use python -I -B')
    run(cli.parse_args())
