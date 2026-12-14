"""Verify the new E18 rehearsal log against independent V12 schema counts, offline."""
from pathlib import Path
import argparse
import json
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from plan import need, plan, SLOTS



def verify(log):
    need(log.count('[PASS] testMaximum()')==1 and '1 passed; 0 failed; 0 skipped' in log, 'Replay result')
    def item(name, digest=False):
        values=re.findall(r'^  '+re.escape(name)+r': (.+)$',log,re.M)
        need(len(values)==1,'Expected single '+name)
        v=values[0]
        if digest:
            need(re.fullmatch(r'0x[0-9a-f]{64}',v) and int(v,16)>0,'Digest')
            return v
        need(v.isdecimal() and int(v)>0, 'Positive count')
        return int(v)
    # URI length has no effect on row counts. No calldata size claim.
    direct=plan(1000,1,1,65,40)
    records=[direct['domains'][name]['rows'] for name in SLOTS]
    grouped=[]
    for widths in [(64,)*6,(32,32,32,16,64,32)]:
        grouped.append(sum((r+w-1)//w for r,w in zip(records,widths,strict=True)))
    need(item('records')==sum(records) and item('funding legs')==direct['funding_legs'] and
         item('positive funding legs')==direct['funding_legs'],'Dimensions')
    pages=direct['export_calls']+direct['import_calls']
    need(item('original page calls')==pages and item('outer groups')==sum(grouped),'Coordinator counts')
    rights=[item(phase+' rights',True) for phase in ('frozen','successor','restored')]
    need(len(set(rights))==1 and item('effective owner payouts')==8,'Holder rights')
    paths={}
    for path in ('commit','funded_abort'):
        calls=direct[path]['calls']
        paths[path]=dict(direct=calls, modeled_grouped=calls-pages+sum(grouped))
    return dict(records_by_domain=dict(zip(SLOTS,records,strict=True)),frozen_rights=rights[0],
                successor_rights=rights[1],restored_rights=rights[2],state_root=item('shared state root',True),
                parked_eth_zzz_raw=[str(item('parked '+t)) for t in ('ETH','ZZZ')],
                legs=item('funding legs'),positive_legs=item('positive funding legs'),
                classified_backing=item('backing',True),observed_payouts=item('effective owner payouts'),
                page_calls=pages,export_groups=grouped[0],import_groups=grouped[1],counts=paths,
                test_gasleft_deltas={k:item(k+' group high') for k in ('export','import')})


def verify_probe(log, full):
    need(log.count('[PASS] testImportBoundary()')==1 and
         '1 passed; 0 failed; 0 skipped' in log,'Probe result')
    def numbers(name):
        return [int(v) for v in re.findall(r'^  '+re.escape(name)+r': ([0-9]+)$',log,re.M)]
    for label,expected in [('records',sum(full['records_by_domain'].values())),
                           ('funding legs',full['legs']),('refused domain',3),('cursor',0),
                           ('end exclusive',64),('error bytes',0)]:
        need(numbers(label)==[expected],label)
    for symbol,raw in zip(('ETH','ZZZ'),full['parked_eth_zzz_raw'],strict=True):
        need(numbers('parked '+symbol)==[int(raw)],'Starting principal')
    failed=numbers('refused gas delta')
    smaller=numbers('smaller group')
    need(len(failed)==1 and len(smaller)==4 and
         0<min(smaller)<=max(smaller)<failed[0]<19_000_000<sum(smaller)
         and numbers('split gas delta')==[sum(smaller)],'Split control')
    return dict(domain=3,first=0,end_exclusive=64,refused_gas_delta=failed[0],
                revert_data_bytes=0,split_group_deltas=smaller,split_total=sum(smaller),
                stale_cursor_rejected=True,unchanged_after_refusal=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('log',type=Path)
    cli.add_argument('probe',type=Path)
    opt=cli.parse_args()
    full=verify(opt.log.read_text(encoding='ascii'))
    full['probe']=verify_probe(opt.probe.read_text(encoding='ascii'),full)
    print(json.dumps(full,indent=2))
