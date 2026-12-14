"""Integer v4 history replay. No RPC, executable dependencies, wallets or writes.

ETH is currency0. ZZZ is currency1. Prices are sqrt(ZZZ/ETH) in Q96.
Quotes use only the reconstructed historical liquidity, never the trial LP.
The historical path is fixed. Any trial fee credit is a conditional model.
"""
from functools import lru_cache
from math import isqrt
import re

Q96 = 1 << 96
PPM = 1_000_000
U256 = 1 << 256
MAX_TICK = 887272
MAX_EVENTS = 100_000
MAX_STEPS = 9000
# Q128.128 inverse square-root powers from the pinned v4-core TickMath.
POWERS = (
    0xfffcb933bd6fad37aa2d162d1a594001, 0xfff97272373d413259a46990580e213a,
    0xfff2e50f5f656932ef12357cf3c7fdcc, 0xffe5caca7e10e4e61c3624eaa0941cd0,
    0xffcb9843d60f6159c9db58835c926644, 0xff973b41fa98c081472e6896dfb254c0,
    0xff2ea16466c96a3843ec78b326b52861, 0xfe5dee046a99a2a811c461f1969c3053,
    0xfcbe86c7900a88aedcffc83b479aa3a4, 0xf987a7253ac413176f2b074cf7815e54,
    0xf3392b0822b70005940c7a398e4b70f3, 0xe7159475a2c29b7443b29c7fa6e889d9,
    0xd097f3bdfd2022b8845ad8f792aa5825, 0xa9f746462d870fdf8a65dc1f90e061e5,
    0x70d869a156d2a1b890bb3df62baf32f7, 0x31be135f97d08fd981231505542fcfa6,
    0x9aa508b5b7a84e1c677de54f3e99bc9, 0x5d6af8dedb81196699c329225ee604,
    0x2216e584f5fa1ea926041bedfe98, 0x48a170391f7dc42444e8fa2,
)


class Unavailable(ValueError):
    """No complete quote under these limits."""


def _check(test, reason):
    if not test:
        raise ValueError(reason)


def ceil_div(n, d):
    return (n+d-1)//d


@lru_cache(maxsize=16384)
def sqrt(tick):
    _check(type(tick) is int and abs(tick)<=MAX_TICK, 'Invalid tick')
    value=1<<128
    for bit,factor in enumerate(POWERS):
        if abs(tick)&(1<<bit):
            value=value*factor>>128
    if tick>0:
        value=(U256-1)//value
    return ceil_div(value,1<<32)


@lru_cache(maxsize=16384)
def tick_at(price):
    _check(type(price) is int and sqrt(-MAX_TICK)<=price<sqrt(MAX_TICK),'Invalid square root')
    low,high=-MAX_TICK,MAX_TICK
    while low+1<high:
        mid=(low+high)//2
        if sqrt(mid)<=price:
            low=mid
        else:
            high=mid
    return low


def _signed(x,bits):
    x=x-U256 if x>=U256//2 else x
    _check(-(1<<(bits-1))<=x<(1<<(bits-1)), 'Wrong signed ABI width')
    return x


def _amounts(begin,end,L,down):
    lo,hi=sorted((begin,end))
    scaled=L*(hi-lo)
    if down:
        return ceil_div(scaled*Q96,hi*lo),scaled//Q96
    return ceil_div(scaled,Q96),scaled*Q96//(hi*lo)


def _next_input(s,L,net,down):
    if not down:
        return s+net*Q96//L
    n=L*Q96
    if s*net+n<U256:
        return ceil_div(n*s,n+s*net)
    return ceil_div(n,n//s+net)


def _next_output(s,L,amount,down):
    if down:
        return s-ceil_div(amount*Q96,L)
    n=L*Q96
    _check(n>amount*s,'Insufficient virtual currency0')
    return ceil_div(n*s,n-amount*s)


def _side(value,down):
    return (value,0) if down else (0,value)


def _attribute(start,end,L,lp_fee,legs,paid):
    """Keep actual external tick-step fees. Split by exact net-input distance
    at trial boundaries, then credit only diluted Q128 fee growth. Floor per
    interval and leg. No fractional carry and no income from unsupported gaps.
    """
    if not legs or not L or not lp_fee or start==end:
        return
    lo,hi=sorted((start,end))
    marks=sorted({lo,hi}|{x for a,b,_ in legs for x in (a,b) if lo<x<hi})
    for left,right in zip(marks,marks[1:]):
        weights=[q if a<=left and right<=b else 0 for a,b,q in legs]
        if not any(weights):
            continue
        num,den=right-left,hi-lo
        if start>end:
            num*=lo*hi
            den*=left*right
        local=lp_fee*num//den
        total=L+sum(weights)
        _check(total<1<<128,'Hypothetical liquidity overflow')
        growth=(local<<128)//total
        for i,weight in enumerate(weights):
            paid[i]+=(growth*weight)>>128


class Market:
    def __init__(self,spacing=200,lp_fee=10020,protocol_fee=0):
        _check(type(spacing) is int and spacing==200 and type(lp_fee) is int and lp_fee==10020,
               'This study requires the selected static 200-spacing pool')
        self.spacing,self.lp_fee=spacing,lp_fee
        self._protocol(protocol_fee)
        self.sqrt_x96=self.tick=self.liquidity=0
        self.gross,self.net,self.words,self.positions={},{},{},{}
        self.last=(-1,-1)
        self.time=self.count=0
        self.max_per_tick=((1<<128)-1)//(MAX_TICK//spacing-(-MAX_TICK//spacing)+1)

    def _protocol(self,value):
        _check(type(value) is int and value>=0 and value>>12<=1000 and (value&4095)<=1000,
               'Bad packed protocol fee')
        self.protocol_fee=value

    def _rate(self,down):
        return (self.protocol_fee&4095) if down else self.protocol_fee>>12

    def fee(self,zero_for_one):
        p=self._rate(zero_for_one)
        return p+self.lp_fee-p*self.lp_fee//PPM

    def _edge(self,tick,down):
        # Include uninitialized word boundaries: each v4 step rounds independently.
        cursor=tick//self.spacing+(0 if down else 1)
        word,bit=divmod(cursor,256)
        bitmap=self.words.get(word,0)
        if down:
            mask=bitmap&((1<<(bit+1))-1)
            offset=mask.bit_length()-1 if mask else 0
        else:
            mask=bitmap&~((1<<bit)-1)
            offset=(mask&-mask).bit_length()-1 if mask else 255
        return min(MAX_TICK,max(-MAX_TICK,((word<<8)+offset)*self.spacing))

    def _cross(self,t,L,down):
        updated=L+(-1 if down else 1)*self.net.get(t,0)
        _check(0<=updated<1<<128,'Bad liquidity crossing')
        return t-int(down),updated

    def _modify(self,words,topics):
        lower,upper,delta,salt=words
        lo,hi=_signed(lower,24),_signed(upper,24)
        delta=_signed(delta,128)
        _check(-MAX_TICK<=lo<hi<=MAX_TICK and lo%self.spacing==hi%self.spacing==0,
               'Invalid range')
        sender=topics[2] if topics else None
        if sender is not None:
            _check(int(sender,16)<1<<160,'Invalid sender')
        key=(sender,lo,hi,salt)
        size=self.positions.get(key,0)+delta
        _check(0<=size<1<<128,'Negative or overflowing position')
        _check(delta or size,'Cannot collect an empty position')
        active=self.liquidity+(delta if lo<=self.tick<hi else 0)
        _check(0<=active<1<<128,'Invalid active liquidity')
        for t in (lo,hi):
            _check(0<=self.gross.get(t,0)+delta<=self.max_per_tick,'Invalid tick capacity')
        for t,n in ((lo,delta),(hi,-delta)):
            word,bit=divmod(t//self.spacing,256)
            gross=self.gross.get(t,0)+delta
            net=self.net.get(t,0)+n
            if gross:
                self.gross[t],self.net[t]=gross,net
                self.words[word]=self.words.get(word,0)|(1<<bit)
            else:
                self.gross.pop(t,None)
                self.net.pop(t,None)
                self.words[word]=self.words.get(word,0)&~(1<<bit)
        if size:
            self.positions[key]=size
        else:
            self.positions.pop(key,None)
        self.liquidity=active

    def _route(self,down,amount,target):
        """One of exact gross input or a target price must be supplied."""
        if not self.sqrt_x96 or self.liquidity==0:
            raise Unavailable('No active historical depth')
        remaining=amount
        s,t,L=self.sqrt_x96,self.tick,self.liquidity
        rate,proto=self.fee(down),self._rate(down)
        lower,upper=sqrt(-MAX_TICK)+1,sqrt(MAX_TICK)-1
        limit=(lower if down else upper) if target is None else target
        if not lower<=limit<=upper or not (limit<s if down else limit>s):
            raise Unavailable('Invalid price limit')
        gross=out=fee=protocol=crossings=0
        for _ in range(MAX_STEPS):
            tick=self._edge(t,down)
            edge=sqrt(tick)
            stop=max(edge,limit) if down else min(edge,limit)
            if L==0 and stop!=s:
                raise Unavailable('Insufficient continuous depth')
            net,produced=_amounts(s,stop,L,down)
            cost=ceil_div(net*PPM,PPM-rate)
            if remaining is not None and remaining<cost:
                cost=remaining
                net=cost*(PPM-rate)//PPM
                stop=_next_input(s,L,net,down)
                produced=_amounts(s,stop,L,down)[1]
            gross+=cost
            out+=produced
            fee+=cost-net
            protocol+=cost*proto//PPM
            if remaining is not None:
                remaining-=cost
            if edge==stop:
                t,L=self._cross(tick,L,down)
                crossings+=int(tick in self.gross)
            elif stop!=s:
                t=tick_at(stop)
            s=stop
            if remaining==0 or s==limit:
                break
        else:
            raise Unavailable('Traversal bound')
        if remaining or out==0 or max(gross,out)>=1<<127:
            raise Unavailable('Unfilled, zero or oversized swap')
        return dict(amount_in=gross,amount_out=out,fee=fee,lp_fee=fee-protocol,
                    protocol_fee=protocol,sqrt_x96=s,tick=t,liquidity=L,
                    crossings=crossings,fee_ppm=rate)

    def quote(self,zero_for_one,amount_in):
        if type(zero_for_one) is not bool or type(amount_in) is not int or not 0<amount_in<1<<127:
            raise Unavailable('Invalid quote input')
        return self._route(zero_for_one,amount_in,None)

    def depth(self):
        # Gross inputs to move ZZZ-in-ETH +1% with ETH or -1% with ZZZ.
        square=self.sqrt_x96**2*100
        lower=isqrt(square//101)
        upper=isqrt(square//99)
        if upper**2*99<square:
            upper+=1
        amounts=[]
        for down,target in ((True,lower),(False,upper)):
            try:
                amounts.append(self._route(down,None,target)['amount_in'])
            except Unavailable:
                amounts.append(None)
        return dict(eth_in=amounts[0],zzz_in=amounts[1],
                    active_token1_virtual=self.liquidity*self.sqrt_x96//Q96)

    def _swap(self,words,legs):
        x,y,end,finalL,finalTick,rate=words
        x,y=_signed(x,128),_signed(y,128)
        finalTick=_signed(finalTick,24)
        _check(x*y<0 or (x*y==0 and max(x,y)==0),'Bad swap signs')
        _check(sqrt(-MAX_TICK)<end<sqrt(MAX_TICK),'Bad swap price')
        if x or y:
            down=x<0
        elif end!=self.sqrt_x96:
            down=end<self.sqrt_x96
        else:
            down=finalTick<self.tick or rate==self.fee(True)
        _check(rate==self.fee(down),'Unexpected combined fee')
        gross,out=(-x,y) if down else (-y,x)
        proto=self._rate(down)
        s,t,L=self.sqrt_x96,self.tick,self.liquidity
        _check(end<=s if down else end>=s,'Inconsistent direction')
        left,due=gross,out
        fees=protocol=crossings=gaps=0
        awarded=[0]*len(legs)
        for count in range(1,MAX_STEPS+1):
            tick=self._edge(t,down)
            edge=sqrt(tick)
            stop=max(end,edge) if down else min(end,edge)
            net,produced=_amounts(s,stop,L,down)
            cost=ceil_div(net*PPM,PPM-rate)
            gaps+=int(not L and s!=stop)
            last=stop==end
            # At the final step the swap log may reflect a partially consumed
            # exact-input budget, an exact-output order, or a price limit.
            if last and stop!=edge and L and (cost!=left or produced!=due):
                exact_net=left*(PPM-rate)//PPM
                if _next_input(s,L,exact_net,down)==end and produced==due:
                    cost,net=left,exact_net
                elif cost==left and produced>=due and _next_output(s,L,due,down)==end:
                    produced=due
                else:
                    raise ValueError('Unexplained terminal swap amount')
            _check(0<=cost<=left and 0<=produced<=due,'Historical segment overdraw')
            left-=cost
            due-=produced
            charge=cost*proto//PPM
            income=cost-net-charge
            _check(income>=0,'Invalid fee split')
            fees+=income
            protocol+=charge
            self.steps.append((s,stop,L,income,down))
            _attribute(s,stop,L,income,legs,awarded)
            if stop==edge and (s!=stop or finalTick!=t or not last):
                t,L=self._cross(tick,L,down)
                crossings+=int(tick in self.gross)
            elif stop!=s:
                t=tick_at(stop)
            s=stop
            if last:
                # A final input fragment after a tick crossing can buy no
                # price movement. Charge it, but never invent trial earnings.
                if left and not due and L and stop==edge:
                    tiny=left*(PPM-rate)//PPM
                    _check(_next_input(s,L,tiny,down)==s,'Unexplained tail')
                    charge=left*proto//PPM
                    protocol+=charge
                    fees+=left-tiny-charge
                    left=0
                break
        else:
            raise ValueError('Historical traversal bound')
        _check(not left and not due and L==finalL and t==finalTick,'Swap reconstruction mismatch')
        _check(0<=sum(awarded)<=fees and fees+protocol<=gross,'Fee conservation')
        self.sqrt_x96,self.tick,self.liquidity=end,finalTick,finalL
        return dict(funded=_side(sum(awarded),down),per_leg=[_side(a,down) for a in awarded],
                    lp_fees=_side(fees,down),protocol_fees=_side(protocol,down),
                    inputs=_side(gross,down),outputs=_side(out,not down),
                    segments=count,crossings=crossings,gaps=gaps)

    def apply(self,record,legs=()):
        """Apply one ordered event, with previously active trial legs supplied by the caller."""
        self.steps=[]
        kind=record['kind']
        order=(record['block'],record['index'])
        stamp=record['time']
        words=record['words']
        expected={'init':5,'modify':4,'protocol':1,'swap':6}
        _check(self.count<MAX_EVENTS and all(type(x) is int and 0<=x<1<<64 for x in (*order,stamp))
               and order>self.last and stamp>=self.time,'Event order or capacity')
        _check(kind in expected and len(words)==expected[kind] and
               all(type(x) is int and 0<=x<U256 for x in words),'Invalid raw ABI words')
        topics=record.get('topics',[])
        if topics:
            _check(len(topics)=={'init':4,'modify':3,'protocol':2,'swap':3}[kind] and
                   all(type(h) is str and re.fullmatch('0x[0-9a-fA-F]{64}',h) for h in topics),
                   'Unexpected topics')
        _check((kind=='init')==(self.count==0),'Missing or duplicate initialization')
        _check(len(legs)<=2,'Too many hypothetical positions')
        ranges=[]
        trial_gross={}
        for lo,hi,L in legs:
            _check(all(type(v) is int for v in (lo,hi,L)) and -MAX_TICK<=lo<hi<=MAX_TICK and
                   lo%self.spacing==hi%self.spacing==0 and 0<L<=self.max_per_tick,'Invalid trial liquidity')
            for t in (lo,hi):
                trial_gross[t]=trial_gross.get(t,self.gross.get(t,0))+L
                _check(trial_gross[t]<=self.max_per_tick,'Hypothetical tick overflow')
            ranges.append((sqrt(lo),sqrt(hi),L))
        result=dict(funded=(0,0),inputs=(0,0),outputs=(0,0),lp_fees=(0,0),protocol_fees=(0,0),
                    per_leg=[(0,0)]*len(ranges),segments=0,crossings=0,gaps=0)
        if kind=='init':
            fee,spacing,hooks,s,t=words
            _check((fee,spacing,hooks)==(self.lp_fee,self.spacing,0) and tick_at(s)==_signed(t,24),
                   'Unexpected initialization')
            self.sqrt_x96,self.tick=s,_signed(t,24)
        elif kind=='modify':
            self._modify(words,topics)
        elif kind=='protocol':
            self._protocol(words[0])
        else:
            result=self._swap(words,ranges)
        self.count+=1
        self.last=order
        self.time=stamp
        return result
