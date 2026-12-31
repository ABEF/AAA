"""Separate, paused governance branches on the same two-leg predecessor."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault_pair import laboratory, need, digest, number, hash_rows
from zzz_ops.management_custody import PARKING_TUPLE


def request(s,action,amounts):
    group=s.group_now()
    args=(s.bucket,s.pool,s.main,s.one('vault','bucketTotalShares(uint256)',s.bucket),group[4],
          s.one('migration','custodyEpoch(uint256)',s.bucket),s.one('migration','parkingNonce(uint256)',s.bucket),
          *s.legs,*amounts,s.until,number(digest(('isolated comparison '+action).encode())),
          s.one('liquidity','executionPortfolioFingerprint(uint256)',s.main))
    return s.tx(s.gov,'migration',action+'('+PARKING_TUPLE+')',*args)


def manual(s):
    s.active=999
    paused=s.captures['consolidation'][1]['before']
    s.state=paused
    need(s.one('access','paused()') and s.legs_now()==(s.main,s.residual),'Initial custody')
    prior=s.snapshot()
    quantity='getPositionLiquidity(uint256)'
    old=s.one('position_manager',quantity,s.main)
    old_rights=s.evidence['before']['holders']
    def conserved(name):
        now=s.snapshot()
        need([r[-1] for r in prior]==[r[-1] for r in now] and s.full_rights()==old_rights,
             'Principal, reserves or owner claims changed')
        s.results[name]=dict(backing=hash_rows(now),rights=old_rights['rights_sha256'])

    tx=request(s,'closeResidual',s.get('liquidity','amounts(uint256)',s.residual))
    s.compare('close residual only',tx)
    need(s.legs_now()==(s.main,) and s.one('position_manager',quantity,s.main)==old and
         s.one('position_manager',quantity,s.residual)==0 and s.one('access','paused()'),'Residual-only close')
    s.reject_pair('repeat residual close',tx,'InvalidState')
    conserved('residual')

    s.state=paused
    amounts=s.get('liquidity','portfolioAmounts(uint256)',s.main)
    need(min(amounts)>0,'Both assets required in this fixture')
    tx=request(s,'park',amounts)
    s.compare('park both legs',tx)
    need(s.group_now()[1]==0 and s.one('access','paused()') and
         all(s.one('position_manager',quantity,i)==0 for i in (s.main,s.residual)),'Unclosed legs')
    conserved('park')
    s.step('unpause',s.tx(s.gov,'access','setPaused(bool)',0))
    s.compare('guarded resume',s.tx(s.gov,'migration','resume(uint256,bytes32,uint128,uint256)',
                                    s.bucket,s.pool,1,s.until))
    need(not s.one('access','paused()') and s.group_now()[1] not in (0,s.main,s.residual) and
         all(s.one('position_manager',quantity,i)>0 and
             s.one('position_manager','ownerOf(uint256)',i)==number(s.vault) for i in s.legs_now()),
         'New custody')
    conserved('resume')


if __name__=='__main__':
    with laboratory() as pair:
        manual(pair)
