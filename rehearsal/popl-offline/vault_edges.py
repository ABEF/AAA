"""Paired Vault refusals and activation when a royalty reader is unavailable."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault_pair import (laboratory, need, checks, merge, walk, accounting, digest, ENTRY, MAINT, screen,
                        data, project, number, hx, rights)
from refusals import word

FAULTS='122a37bae67d4799ac7ae2673c1749725c2d3d1fd9d47e1dd7f076fa8c3174aa'


def refusals(s):
    for name in screen.GAS[:4]:
        tx=s.captures[name][1]['tx']
        s.state=s.captures[name][1]['before']
        amount=int(s.evidence['cases'][name]['settlement']['added_liquidity'])
        full=dict(tx,gas=hex(ENTRY[0]))
        s.reject_pair(name+' excess minimum',word(full,4,amount+1),'Slippage',late=True)
    s.state={}
    tx=dict(s.captures['opening-ETH'][1]['tx'],gas=hex(ENTRY[0]))
    s.reject_pair('changed policy',word(tx,8,1),'InvalidState')
    s.reject_pair('wrong owner',{**tx,'from':s.gov},'Unauthorized')
    comp=dict(s.captures['compound'][1]['tx'],gas=hex(MAINT[0]))
    s.reject_pair('unapproved keeper',{**comp,'from':s.other},'Unauthorized')
    s.reject_pair('unauthorized canonical write',s.tx(s.other,'vault','canonicalWrite(uint8,bytes)',0,64,32,1),
                  'Unauthorized')
    s.reject_pair('unsolicited ERC721',s.tx(s.other,'vault',
                  'onERC721Received(address,address,uint256,bytes)',0,0,1,128,0),'Unauthorized')
    s.reject_pair('unsolicited ETH',{'from':s.other,'to':s.vault,'gas':hex(400000),'value':'0x1','data':'0x'},
                  'Unauthorized')
    row=s.captures['consolidation'][1]
    full=dict(row['tx'],gas=hex(MAINT[0]))
    s.reject_pair('unpaused consolidation',full,'InvalidConfiguration')
    s.state=row['before']
    s.reject_pair('unauthorized consolidation',{**full,'from':s.other},'Unauthorized')
    s.reject_pair('stale custody',word(full,1,1),'InvalidConfiguration')
    s.reject_pair('changed checks',word(full,2,0),'InvalidConfiguration')
    print('Matched refusals',len(s.denials),flush=True)


def faults(s):
    ref=screen.load(Path(__file__).resolve().parents[2]/'evidence/v12-guard-graph-20261213/FAULTS.json',FAULTS)
    currencies=[s.a['currency_'+str(i)] for i in range(64)]
    ros=s.a['royalties']
    for case in ref['results']:
        count=case['failed_assets']
        failed=currencies[-count:]
        toggle={'stateDiff':{hx(5):hx(number(ros))}}
        s.state={k:toggle for k in failed}
        for entry in case['entry']:
            name=entry['name']
            tx=s.captures[name][1]['tx']
            before=s.state
            _,tr=s.compare(str(count)+' unavailable '+name,tx,budget=ENTRY)
            costs=s.pairs[-1]['baseline']
            need(all(entry[k]==v for k,v in costs.items()),'Reference gas drift')
            events=[l['topics'][1:] for f in walk(tr) for l in f.get('logs',[])
                    if l['address']==ros and l['topics'][0]==digest(b'RoyaltyAssetDeferred(uint256,address)')]
            need(events==([] if name.startswith('growth') else [[hx(s.ids[-1]),hx(number(k))] for k in failed]),
                 'Eligibility change')
            receipt=accounting.audit_entry(s.node,s.ctx,s.variant(before),s.variant(s.state),tx,tr,s.ids[0])
            actual=merge(s.accounts,s.state)
            prior=s.evidence['cases'][name]
            need(receipt==prior['settlement'] and rights.check(actual,s.ctx,1000)==prior['holders'],
                 'Rights or settlement changed')
            slots=actual[ros]['storage']
            for addr in ['0x0']+currencies:
                k=number(addr)
                held=2996 if addr in failed else 0
                need(rights._get(slots,17,k)==held and rights._get(slots,23,k)==2996-held and
                     rights._get(slots,24,k)==0 and
                     rights._get(slots,16,k)&65535==(999 if held else 1000),'Lost receipt or enrollment')
        clean=dict(s.state)
        for k in failed:
            need(clean.pop(k)==toggle,'Unexpected token delta')
        # Restore only synthetic readers. Reconcile recovered rights on the new projected state.
        ov=s.variant(clean)
        _,_,delta=s.measure(s.tx(s.gov,'royalties','syncAll()'),ov,MAINT)
        after=project(s.node,ov,delta)
        raw={**after}
        raw[s.vault]=dict(after[s.vault])
        need(raw[s.vault].pop('code')==s.new,'Missing override')
        result=checks(s.node,s.ctx,merge(s.accounts,raw),after,True)
        need(result['royalties']==prior['royalties'] and result['holders']==prior['holders'] and
             result['royalties']['allocation_sha256']==case['opening_rights_sha256'] and
             result['holders']['rights_sha256']==case['rights_sha256'], 'Different recovered allocation')
        s.results[str(count)]=dict(faulty_currencies=count,opening_rights=case['opening_rights_sha256'],
                                   holder_rights=case['rights_sha256'],matched_after_sync=True)


if __name__=='__main__':
    with laboratory() as pair:
        refusals(pair)
        faults(pair)
