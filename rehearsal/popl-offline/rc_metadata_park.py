"""Check real parked and resumed metadata on a disposable, offline RC1 allocation."""
import argparse
import base64
from collections import Counter
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rc_handoff import CONFIG
from rc_metadata import (ART, ENTRY, ORDER, PREFIX, ROLES, ROOT, SEED, SUPPORT, harness,
                         keccak256, need, read, sha, unique)


def capture(a):
    read(a.forge, '8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(a.solc, '537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    seed = read(a.fixture/'private-genesis.json', SEED)
    config = read(a.fixture/'foundry.toml', CONFIG)
    roles = json.loads(read(a.roles, ROLES))[0]
    template = (HERE/'rc_metadata_park.sol.inc').read_bytes()
    source = harness(roles, template).encode('ascii')
    out = a.output.resolve()
    out.mkdir(exist_ok=False)
    (out/'test').mkdir()
    (out/'src').mkdir()
    (out/'test/Parked.t.sol').write_bytes(source)
    (out/'private-genesis.json').write_bytes(seed)
    (out/'foundry.toml').write_bytes(config)
    cmd = [str(a.forge.resolve()), 'test', '--root', str(out), '--offline', '--use', str(a.solc.resolve()),
           '--threads', '1', '--isolate', '--match-test', r'^testMaximum\(\)$', '-vv']
    env = {k:v for k,v in os.environ.items()
           if k.upper() in {'TEMP','TMP','PATH','SYSTEMROOT','WINDIR','USERPROFILE','LOCALAPPDATA','APPDATA'}}
    env['NO_COLOR'] = '1'
    path = out/'private-run.txt'
    with path.open('xb') as f:
        proc = subprocess.run(cmd, cwd=out, env=env, stdin=subprocess.DEVNULL,
                              stdout=f, stderr=subprocess.STDOUT, timeout=1200)
    need(proc.returncode==0 and path.stat().st_size<=8*1024*1024, 'Inspect private metadata run')
    return dict(template=sha(template), harness=sha(source), capture=sha(path.read_bytes()))


def review(a, proof):
    packed, = re.findall(rb'bytes private constant ORDER = hex"([0-9a-f]{4000})";', read(a.art, ART))
    order = list(csv.DictReader(read(ROOT/'evidence/v12-sale-content-20261213/ORDER.csv', ORDER).decode().splitlines()))
    need(len(order)==1000, 'Catalogue')
    log = read(a.output/'private-run.txt', proof['capture']).decode()
    need(log.count('[PASS] testMaximum()')==1 and '1 passed; 0 failed; 0 skipped' in log, 'Harness')
    root, = re.findall(r'^  root: (\S+)$', log, re.M)
    rights, = re.findall(r'^  rights: 0x([a-f0-9]{64})$', log, re.M)
    digest, = re.findall(r'^  order: 0x([a-f0-9]{64})$', log, re.M)
    need(root.startswith(('ipfs://','ar://')) and digest==keccak256(bytes.fromhex(packed.decode())).hex(), 'Order')
    groups = re.split(r'^  parked: ([01])$', log, flags=re.M)
    need(len(groups)==5 and groups[1::2]==['1','0'], 'Stages')
    ids, stats = {}, {}
    for parked, chunk in zip((True, False), groups[2::2], strict=True):
        rows = re.findall(r'^  ordinal: (.+)$', chunk, re.M)
        counts, rarity = Counter(), Counter()
        gas, blocks = [], set()
        for ordinal, (line, entry) in enumerate(zip(rows, order, strict=True), 1):
            index, token, weight, mark, used, uri = line.split(' ')
            need(index==str(ordinal)==entry['mint_ordinal'] and uri.startswith(PREFIX), 'Sequence')
            need(0<int(token)<2**256 and token==ids.setdefault(ordinal,token), 'Token')
            raw = base64.b64decode(uri[len(PREFIX):], validate=True)
            data = json.loads(raw, object_pairs_hook=unique)
            attrs = unique([(v['trait_type'],v['value']) for v in data['attributes']])
            activated = ordinal!=1000
            unavailable = parked and activated
            expected_weight = int(entry['royalty_weight_after_activation'])
            need(int(weight)==(expected_weight if activated else 0) and
                 attrs['NFT-sale royalty weight']==expected_weight and attrs['Rarity']==entry['rarity'], 'Rarity')
            need(data['name']=='PoPL #'+token and data['metadata_schema']==2 and
                 data['metadata_snapshot_timestamp']==1796866085 and data['canonical_state']==0 and
                 data['replacement_preparing'] is False and data['successor_controller'] is None and
                 data['successor_nft'] is None, 'Identity')
            blocks.add(data['metadata_snapshot_block'])
            need(data['royalty_activated'] is activated and data['collection_exit_phase']==0 and
                 data['principal_return_status']==('not_started' if activated else 'not_applicable') and
                 all(data[k] is False for k in ('lp_exited','activation_closed','principal_allocated',
                     'principal_paid','collection_lp_exit_started')), 'Principal')
            need(data['valuation_available'] is (not unavailable) and
                 data['lp_value_usd_18']==(None if unavailable else mark) and
                 (int(mark)>0)==(activated and not parked), 'Value')
            stage = ('Dormant' if not activated else 'Valuation unavailable' if unavailable else
                     'Singularity' if int(mark)>=10**22 else 'Enhanced' if int(mark)>=10**21 else 'Activated')
            suffix = 'activated' if unavailable else stage.lower()
            need(attrs['Evolution']==stage and attrs['Lifecycle']==(
                     'LP parked' if unavailable else 'Operating' if activated else 'Awaiting activation')
                 and data['image']==root+entry['artwork_base']+'-'+suffix+'.svg'
                 and ('fallback' in data['description'])==unavailable, 'Artwork')
            gas.append(int(used))
            counts[stage]+=1
            rarity[entry['rarity']]+=1
        need(len(ids)==len(set(ids.values()))==1000 and len(blocks)==1 and min(blocks)>0 and min(gas)>0 and
             rarity=={'Commun':600,'Rare':300,'Legendary':100}, 'Inventory')
        stats['parked' if parked else 'resumed'] = dict(evolution=dict(counts), rarity=dict(rarity),
            maximum_observed_call_gas=max(gas), batches=20, individual_notifications=1000)
    return dict(script=sha(Path(__file__).read_bytes()), **proof, state=SEED, roles=ROLES, config=CONFIG,
                artwork_source=ART, order_csv=ORDER, support=SUPPORT, shared_inventory=ENTRY,
                order_hash=digest, root_sha256=sha(root.encode()), unchanged_rights=rights, stages=stats,
                invalid_ranges_rejected=4, automatic_metadata_events=0, public_transactions=0, deployment=False,
                sealing=False, production_approved=False, scope='Synthetic RC1. In-harness tokenURI call costs only. '
                'No cold RPC, content hosting, service or marketplace qualification.')


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('fixture','roles','art','forge','solc','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    proof = capture(args)
    receipt = review(args, proof)
    with (args.output/'result.json').open('x',encoding='utf-8',newline='\n') as f:
        json.dump(receipt,f,sort_keys=True,indent=2)
        f.write('\n')
    print('RC1 parked and resumed metadata passed.')


if __name__=='__main__':
    main()
