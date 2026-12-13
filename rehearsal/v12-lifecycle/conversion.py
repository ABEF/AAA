"""Actual V12 LP conversion after an independent lab trade, without relaxing the floor."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from session import run, need, number, screen, hash_rows, digest, WORDS, rights
from fixture import PLAN

ADD = 'addV4Route((address,address,(address,address,uint24,int24,address),address,address,bytes32,bytes32,bytes32,bytes32,bytes32))'


def check(s):
    v,g=s.one,s.get
    a=s.a
    zzz=s.legs[1]
    ids=sorted(s.ids[:4])
    def code(k):
        return number(digest(bytes.fromhex(s.accounts[a[k]]['code'][2:])))
    key=g('pools','accounting(bytes32)',s.pool)[:5]
    need(key==[0,zzz,10020,200,0] and v('rewards','converter()')==number(a['lp_converter']) and
         v('lp_converter','conversionLossBps()')==100 and not v('lp_converter','enabled()'),'Conversion profile')
    policy=[zzz,0,*key,number(a['pool_manager']),number(a['state_view']),code('zzz'),
            number(digest(b'ZZZ_NATIVE_ETH_V1')),code('pool_manager'),code('state_view'),
            number(digest(b'isolated V12 converter validation'))]
    s.reject('invalid review',s.tx(s.gov,'lp_converter',ADD,*policy[:-1],0),'InvalidConfiguration')
    result,_=s.step('add route',s.tx(s.gov,'lp_converter',ADD,*policy))
    route,=result
    need(route==rights._key(number(digest(b'ZZZ_TYPED_V4_ROUTE_V1')),4663,number(a['lp_v4_executor']),
                           number(a['lp_converter']),*policy),'Typed route ID')
    def convert(amount,keys=ids):
        return s.tx(s.gov,'rewards','convertBatch(address,uint256[],bytes32,uint256,uint256)',
                    zzz,160,route,amount,s.until,len(keys),*keys)
    def credits(asset):
        return [g('rewards','claimableComponents(uint256,address)',id_,asset) for id_ in ids]
    prior=[credits(x) for x in s.legs]
    total=sum(map(sum,prior[1]))
    quote=v('oracle','quote(address,address,uint256)',zzz,0,total)
    floor=(quote*99+99)//100
    need(floor>1 and all(min(row)>0 for row in prior[1]),'Nonempty LP rights')
    s.reject('disabled converter',convert(floor),'Unauthorized')
    s.step('enable converter',s.tx(s.gov,'lp_converter','setEnabled(bool)',1))
    s.reject('duplicate ID',convert(floor,ids[:1]*2),'InvalidConfiguration')
    s.reject('no headroom at aligned spot',convert(floor),'Slippage')
    need([credits(x) for x in s.legs]==prior,'Credit loss after failed quote')
    # Reuse an existing third-party fixture trade, unsigned and call-only.
    plan=screen.load(Path('cache-q03-fullgraph-20261203/RECONSTRUCTION_PLAN_PRIVATE.json'),PLAN)
    row,=[r for r in plan['actions'] if r['number']==1367]
    tx={k:row['row']['submitted'][k] for k in ('from','to','data','value')}
    need(tx['to']==a['external_actor'] and tx['data'].startswith('0x1db050a0') and
         WORDS('0x'+tx['data'][10:])==[1,10**18,4295128740,1] and number(tx['value'])==10**18,
         'External trade scope')
    price=g('state_view','getSlot0(bytes32)',s.pool)[0]
    s.step('independent test swap',tx)
    need(g('state_view','getSlot0(bytes32)',s.pool)[0]<price and
         v('oracle','quote(address,address,uint256)',zzz,0,total)==quote,'Changed reference')
    s.reject('stronger caller floor',convert(quote),'Slippage')
    before = [s.cash('rewards',a_) for a_ in s.legs]
    (out,),tr=s.step('convert',convert(floor))
    need(floor<=out<quote and credits(zzz)==[[0,0]]*len(ids),'Floor or remaining ZZZ')
    new=credits(0)
    cumulative=assigned=0
    expected=[]
    for i,id_ in enumerate(ids):
        row=[]
        for j,value in enumerate(prior[1][i]):
            cumulative+=value
            amount=out*cumulative//total-assigned
            assigned+=amount
            row.append(amount)
            need(new[i][j]==prior[0][i][j]+amount,'Conversion split')
        expected.append([id_,zzz,*prior[1][i],*row])
    logs=s.events(tr,'rewards','LPRewardsConverted(uint256,address,uint256,uint256,uint256,uint256)')
    need(expected==logs and assigned==out and total==cumulative,'Credited output')
    for i,asset in enumerate(s.legs):
        need(s.cash('rewards',asset)==before[i]+(out if i==0 else -total)==v('rewards','liabilities(address)',asset)
             and not s.cash('lp_converter',asset) and not s.cash('lp_v4_executor',asset),'Conversion backing')
    for source,dest in [('rewards','lp_converter'),('lp_converter','lp_v4_executor')]:
        need(not v('zzz','allowance(address,address)',number(a[source]),number(a[dest])),'Residual allowance')
    who=s.gov
    amount=sum(new[0])
    balance=s.cash(who,0)
    value,_=s.step('converted ETH claim',s.tx(who,'rewards','claim(uint256,address)',ids[0],0),claim=True)
    need(value==[amount] and s.cash(who,0)==balance+amount and not sum(credits(0)[0]) and
         s.cash('rewards',0)==v('rewards','liabilities(address)',0),'Conversion claim')
    s.results['conversion']=dict(ids=len(ids),credit_sha256=hash_rows(expected),total_input_raw=str(total),
        oracle_wei=quote,minimum_wei=floor,output_wei=out,paid_wei=amount,fixture_fee_millionths=key[2],
        loss_bps=100,changing_spot=True,production_route=False)


if __name__=='__main__':
    with run() as s:
        check(s)
