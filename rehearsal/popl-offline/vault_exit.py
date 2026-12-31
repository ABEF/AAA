"""Compare both Vault versions through collective closure and every principal allocation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault_pair import laboratory, need, rights
import terminal


def exit_calls(s):
    original=s.step
    def step(label,tx,**kwargs):
        if label in ('begin','close','allocate'):
            return s.compare(label,tx)
        need(label=='pause','Unexpected setup action')
        return original(label,tx,**kwargs)
    s.step=step
    # The sole late close failure enters the changed code. Early Migration-only
    # denials are upstream of Vault and do not belong to this differential.
    def rejection(label,tx,*errors):
        if label=='insufficient return':
            s.reject_pair(label,tx,errors[0])
        else:
            need(label in ('live start','unauthorized start','repeat start',
                           'unauthorized allocation','oversized allocation'),'New refusal')
    s.reject=rejection
    total,amounts=terminal.close(s)
    rows=terminal.allocate(s,total,amounts)
    need(len(rows)==1000 and not any(rows[s.ids[-1]]) and
         sum(1 for row in rows.values() if any(row))==999 and
         all(sum(row[i] for row in rows.values())==amounts[i] for i in range(2)),
         'Principal allocation')
    need(len(s.pairs)==34 and len(s.denials)==1,'Incomplete comparison')
    s.results['scope']='Allocation only, no distribution or transfer'
    s.results['initial_rights']=rights.check(s.accounts,s.ctx,999)['rights_sha256']


if __name__=='__main__':
    with laboratory() as pair:
        exit_calls(pair)
