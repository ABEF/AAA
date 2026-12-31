"""Reconcile the six changed Vault paths with authenticated reference captures."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault_pair import (laboratory, screen, need, ENTRY, MAINT, checks, merge,
                        accounting, maintain, hash_rows)


def run(s):
    receipts={}
    for name in screen.GAS:
        item=s.captures[name][1]
        entry=name.startswith(('opening','growth'))
        s.state=before=item['before']
        tx=item['tx']
        _,trace=s.compare(name,tx,budget=ENTRY if entry else MAINT,saved=name)
        old,now=s.variant(before),s.variant(s.state)
        if entry:
            receipt=accounting.audit_entry(s.node,s.ctx,old,now,tx,trace,s.ids[0])
        else:
            receipt=maintain(s.node,s.ctx,old,now,trace,name=='consolidation')
        rows=checks(s.node,s.ctx,merge(s.accounts,s.state),now,entry)
        need(dict(settlement=receipt,**rows)==s.evidence['cases'][name], 'Rights or settlement '+name)
        receipts[name]=dict(rights=rows['holders']['rights_sha256'],
                            royalty=rows['royalties']['allocation_sha256'],
                            settlement=hash_rows(receipt),active=rows['holders']['active'],
                            royalty_rows=rows['royalties']['per_nft_currency_checks'])
        print('Matched',name,flush=True)
    s.results['accounting']=receipts


if __name__=='__main__':
    with laboratory() as pair:
        run(pair)
