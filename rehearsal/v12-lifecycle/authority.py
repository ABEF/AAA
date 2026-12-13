"""Exercise distinct governance, guardian and keeper keys with real V12 bytecode."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session import run, need, address, number, hash_rows

CONFIGURE = 'configureNative(((address,address,uint24,int24,address),bool,bool,uint16,uint16,uint16,uint16,uint32,uint256,uint256))'


def check(s):
    v, g, gov, outsider = s.one,s.get,s.gov,s.other
    keeper, guardian, successor = [address(0xa01100+i) for i in range(3)]
    before = [v('access','keepers(address)',number(k)) for k in (gov,keeper,guardian)]
    need(before==[1,0,0] and all(addr not in s.accounts for addr in [keeper,guardian,successor]),
         'Unexpected initial keys')
    def access(who,fn,*args):
        return s.tx(who,'access',fn,*args)
    pause = lambda who,on: access(who,'setPaused(bool)',on)
    replace = lambda who,user,enabled: access(who,'setKeeper(address,bool)',number(user),enabled)
    compound = lambda who: s.tx(who,'compounder','compound(uint256,uint128,uint256)',s.bucket,1,s.until)
    setting = lambda who,on: s.tx(who,'nft','setMintPaused(bool)',on)
    s.reject('unapproved keeper',compound(keeper),'Unauthorized')
    s.reject('outsider pause',pause(outsider,1),'Unauthorized')
    s.step('guardian grant',access(gov,'setGuardian(address,bool)',number(guardian),1))
    s.step('guardian pause',pause(guardian,1))
    s.reject('guardian resume',pause(guardian,0),'Unauthorized')
    s.reject('guardian key grant',replace(guardian,keeper,1),'Unauthorized')
    s.reject('guardian mint pause',setting(guardian,1),'Unauthorized')
    s.step('keeper revocation',replace(gov,gov,0))
    need(v('access','keeperAuthorized(address)',number(gov))==0,'Old keeper authorized')
    s.step('new keeper',replace(gov,keeper,1))
    s.reject('paused compound',compound(keeper),'Paused')
    s.step('unpause',pause(gov,0))
    s.reject('revoked keeper live',compound(gov),'Unauthorized')
    s.reject('keeper governance',replace(keeper,gov,1),'Unauthorized')
    s.step('mint-only stop',setting(gov,1))
    need(v('nft','mintPaused()')==1 and not v('access','paused()'),'Stop scope')
    s.step('replacement keeper compound',compound(keeper))
    need(g('vault','group(uint256)',s.bucket)[:2]==[s.pool,s.main] and
         v('liquidity','secondaryId(uint256)',s.main)==s.residual,'Replaced LP')
    s.step('mint flag off',setting(gov,0))
    need(not v('nft','mintPaused()') and v('royalties','mintEnd()')<s.until-300,'Sale clock')
    previous = g('pools','accounting(bytes32)',s.pool)
    disable = lambda who,deps,ops: s.tx(who,'pools','disablePool(bytes32,bool,bool)',s.pool,deps,ops)
    s.reject('keeper pool stop',disable(keeper,1,1),'Unauthorized')
    s.step('deposits only stop',disable(gov,1,0))
    need(g('pools','accounting(bytes32)',s.pool)[5:7]==[0,1] and
         not v('pools','contributionPool()'),'Deposit lock')
    s.step('independent harvest',s.tx(outsider,'vault','collectFees(uint256,uint256)',s.bucket,s.until))
    s.step('operations stop',disable(gov,0,1))
    need(g('pools','accounting(bytes32)',s.pool)[5:7]==[0,0],'Stop flags')
    bad = previous[:]
    bad[10] = 0
    s.reject('invalid settings',s.tx(gov,'pools',CONFIGURE,*bad),'InvalidConfiguration')
    s.step('revalidate venue',s.tx(gov,'pools',CONFIGURE,*previous))
    need(g('pools','accounting(bytes32)',s.pool)==previous and v('pools','contributionPool()')==s.pool,
         'Reapproval changed terms')
    s.step('revoke guardian',access(gov,'setGuardian(address,bool)',number(guardian),0))
    s.reject('revoked guardian pause',pause(guardian,1),'Unauthorized')
    propose = 'proposeGovernance(address)'
    accept = 'acceptGovernance()'
    s.step('propose',access(gov,propose,number(successor)))
    s.reject('proposal cannot configure',pause(successor,1),'Unauthorized')
    s.step('cancel',access(gov,propose,0))
    s.reject('cancelled acceptance',access(successor,accept),'Unauthorized')
    s.step('fresh proposal',access(gov,propose,number(successor)))
    s.step('accept',access(successor,accept))
    s.reject('old governance',pause(gov,1),'Unauthorized')
    s.step('next governance pause',pause(successor,1))
    need(v('access','governance()')==number(successor) and not v('access','pendingGovernance()') and
         v('access','keeperAuthorized(address)',number(keeper))==v('access','paused()')==1 and
         not v('access','keepers(address)',number(successor)), 'Unexpected privilege carryover')
    s.results.update(post_seal_simulation=True,distinct_replacement_keys=3,pool_settings_sha256=hash_rows(previous),
                     unchanged_physical_ids=True,real_signatures=False,production_history=False)


if __name__=='__main__':
    with run() as s:
        check(s)
