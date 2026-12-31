"""Offline RC1 lifecycle metadata and ERC-4906 checks. No networking or keys."""
import argparse
import base64
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE),str(ROOT)]
from rc_handoff import ROLES, need, read, runner, sha
from rc_native import SEED, SUPPORT, ENTRY
from zzz_ops.abi import keccak256

ORDER = '39db3d009bcd627c96871194dccf3ccf817cc15987f207add1ddf4d7ab1560cd'
ART = 'ed069ee864701930b2f90aaaf7044258ab51db439f03a3b5594eb857607760d8'
PREFIX = 'data:application/json;base64,'


def harness(roles,template):
    keys = dict(vault='vault',access='access',nft='nft',liquidity='liquidity',royalty='royalty_rewards',
                pools='pools',control='access',policy='protocol_policy',entry='activation_entry',
                renderer='metadata_renderer',exit='migration')
    base = read(HERE/'rc_wallet_move.sol.inc',SUPPORT).decode('ascii')
    entry = read(HERE/'rc_entry.sol.inc',ENTRY).decode('ascii')
    interfaces = (base[base.index('struct Key'):base.index('contract WalletCutover')] +
                  entry[entry.index('struct Terms'):entry.index('contract EntryReview')])
    constants = []
    for k,v in keys.items():
        name = 'Extra' if k in ('policy','control','entry') else 'Info' if k in ('exit','renderer') else 'Read'
        constants.append(f'{name} constant {k}={name}(address(uint160(0x00{roles[v][2:]})));')
    return template.decode('ascii').replace('ADDRESS_CONSTANTS','\n    '.join(constants)).replace('INTERFACES',interfaces)


def unique(items):
    result = dict(items)
    need(len(result)==len(items),'duplicate field')
    return result


def verify(log,order,packed):
    fields = unique(re.findall(r'^  ([a-zA-Z ]+): (.+)$',log,re.M))
    need(fields['order']=='0x'+keccak256(packed).hex(),'order')
    root = fields['root']
    need(root.startswith(('ipfs://','ar://')),'fixture base')
    # Order, royalty trait and artwork names are checked against the separate CSV.
    cases = {
        'dormant':(1000,0,'Awaiting activation',0,'not_applicable'),
        'rare':(1,None,'Operating',0,'not_started'),
        'legendary':(18,None,'Operating',0,'not_started'),
        'closed dormant':(1000,0,'Activation closed',1,'not_applicable'),
        'activated':(1000,1,'Operating',0,'not_started'),
        'enhanced':(1000,2,'Operating',0,'not_started'),
        'singularity':(1000,3,'Operating',0,'not_started'),
        'unavailable':(1000,-1,'Operating',0,'not_started'),
        'transferred':(1000,3,'Operating',0,'not_started'),
        'paused':(1000,3,'Operating',0,'not_started'),
        'closing':(1000,3,'LP exit in progress',1,'awaiting_allocation'),
        'closed':(1000,4,'LP exited',2,'awaiting_allocation'),
        'allocated':(1,4,'LP exited',2,'allocated_pending_readiness'),
        'payable':(1000,4,'LP exited',3,'payable'),
        'paid':(1000,4,'LP exited',3,'paid'),
    }
    names = {0:'Dormant',1:'Activated',2:'Enhanced',3:'Singularity',4:'LP exited',-1:'Valuation unavailable'}
    images = ['dormant','activated','enhanced','singularity','activated']
    ids,metadata = {},{}
    for k,(ordinal,tier,lifecycle,phase,payment) in cases.items():
        uri = fields[k]
        need(uri.startswith(PREFIX),'encoding')
        raw = base64.b64decode(uri[len(PREFIX):],validate=True)
        j = json.loads(raw,object_pairs_hook=unique)
        metadata[k] = j
        attrs = unique([(a['trait_type'],a['value']) for a in j['attributes']])
        item = order[ordinal-1]
        if k+' ID' in fields:
            need(ids.setdefault(ordinal,fields[k+' ID'])==fields[k+' ID'],'ordinal stable')
        need(j['name']=='PoPL #'+ids[ordinal],'name')
        need(j['metadata_schema']==2 and j['canonical_state']==0 and j['replacement_preparing'] is False
             and j['successor_controller'] is None and j['successor_nft'] is None,'identity')
        expected_time = 1796866085+(365*86400 if k=='unavailable' else 0)
        need(j['metadata_snapshot_timestamp']==expected_time and j['metadata_snapshot_block']>0,'time')
        need(j['collection_lp_exit_started'] is bool(phase) and j['activation_closed'] is bool(phase)
             and j['collection_exit_phase']==phase and j['principal_return_status']==payment
             and j['principal_allocated'] is (payment in ('allocated_pending_readiness','payable','paid'))
             and j['principal_paid'] is (payment=='paid'),k+' settlement')
        if tier is None:
            v = int(fields[k+' mark'])
            tier = 3 if v>=10**22 else 2 if v>=10**21 else 1
        need(j['lp_exited'] is (tier==4) and j['royalty_activated'] is (tier!=0)
             and j['valuation_available'] is (tier!=-1) and j['lp_value_usd_18']==(
                 None if tier==-1 else fields.get(k+' mark','0')),k+' availability')
        need(attrs['Evolution']==names[tier] and attrs['Lifecycle']==lifecycle and
             attrs['Rarity']==item['rarity'] and attrs['NFT-sale royalty weight']==int(item['royalty_weight_after_activation']),k+' traits')
        path = item['artwork_base']+'-'+images[tier]+'.svg'
        need(j['image']==root+path,k+' image')
    need(len(set(ids.values()))==3,'distinct ids')
    need('no principal remains payable' in metadata['paid']['description'] and
         'Unpaid ETH/ZZZ principal' in metadata['payable']['description'] and
         'never activated' in metadata['closed dormant']['description'] and
         'fallback' in metadata['unavailable']['description'],'description')
    return dict(order_hash=fields['order'], base_sha256=sha(root.encode()), decoded=len(cases), ordinals=[1,18,1000],
                cases=list(cases),images=len({m['image'] for m in metadata.values()}),
                metadata_sha256=sha(json.dumps(metadata,sort_keys=True,separators=(',',':')).encode()))


def main(a):
    read(a.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json',SEED)
    roles = json.loads(read(a.roles,ROLES))[0]
    table = read(a.art,ART)
    literal, = re.findall(rb'bytes private constant ORDER = hex"([0-9a-f]{4000})";',table)
    order = list(csv.DictReader(read(ROOT/'evidence/v12-sale-content-20261213/ORDER.csv',ORDER).decode().splitlines()))
    need(len(order)==1000 and all(int(v['mint_ordinal'])==i for i,v in enumerate(order,1)),'catalogue')
    template = (HERE/'rc_metadata.sol.inc').read_bytes()
    source = harness(roles,template)
    a.output.mkdir(exist_ok=False)
    log = runner(a,'metadata',seed,source)
    observed = verify(log,order,bytes.fromhex(literal.decode()))
    result = dict(script=sha(Path(__file__).read_bytes()),roles=ROLES,state=SEED,template=sha(template),
                  harness=sha(source.encode('ascii')),support=SUPPORT,shared_inventory=ENTRY,order_csv=ORDER,
                  artwork_source=ART,receipt=sha((a.output/'metadata/private-run.txt').read_bytes()),
                  observed=observed,submitted_transactions=0,deployment=False,sealing=False,production_approved=False,
                  scope='Captured synthetic RC1. Local URI outputs and events only. No live base, hosting, marketplace pickup or gas qualification.')
    with (a.output/'result.json').open('x') as out:
        json.dump(result,out,sort_keys=True,indent=2)
    print('RC1 metadata checks passed.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('fixture','roles','art','forge','solc','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    main(parser.parse_args())
