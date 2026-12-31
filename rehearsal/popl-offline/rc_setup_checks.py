"""Fault controls for the RC1 interruption checker on the two frozen offline plans."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rc_setup as check
import rc_preseal as gate

PINS = ('c01bffdb12d5f87cc5552a85f391137d1c3e82271d05cde0294edd215a28642d',
        '27a8970a00d2721b92e7d4ef346009802bc88801f7205fa297c1bb5d92620f6f')


def expect(condition, what):
    if not condition:
        raise ValueError(what)


def word(x):
    return '0x'+format(int(x, 16) if isinstance(x,str) and x.startswith('0x') else int(x), '064x')


def data(*values):
    return '0x'+''.join(word(x)[2:] for x in values)


def string_tail(value):
    raw = value.encode()
    return word(len(raw))[2:]+(raw + b'\0'*(-len(raw)%32)).hex()


def captures(D, plan, graph, sale):
    # Synthetic RPC projection only. Auxiliary logs are omitted, policy and
    # route IDs are placeholders. Derive fields from the individual arguments.
    from zzz_ops import v12_preseal as history, abi
    a = {k:v['address'] for k,v in (graph['contracts'] | graph['policy_plan']['contracts']).items()}
    zero = word(0)
    log = lambda addr,s,topics=(),raw='0x': dict(address=addr, topics=[history._topic(s), *map(word,topics)], data=raw)
    calls = [(a['nft'], abi.calldata('setSeaDropMint(address)', a['seadrop_mint']),
              [log(a['nft'],'SeaDropMintBound(address)',[a['seadrop_mint']])]),
             (a['access'], abi.calldata('setPaused(bool)',1),[log(a['access'],'PauseChanged(bool)',(),data(1))]),
             (a['nft'], abi.calldata('setMintPaused(bool)',1),[log(a['nft'],'MintPauseChanged(bool)',(),data(1))])]
    revision = pool = helper = 0
    for step in plan['steps'] + [plan['optional_royalty_balance_policy']]:
        for c in step['calls']:
            to, fn = c['to'], c['function']
            v = [k['value'] for k in c['arguments']]
            if fn == 'setDualFeed':
                events = [log(to,'DualPolicyActivated(address,bytes32,bytes32)',[v[0],0,len(calls)])]
            elif fn == 'configureZZZ':
                title = 'ZZZIdentityConfigured' if to == a['activation_assets'] else 'ZZZConfigured'
                events = [log(to,title+'(address,bytes32,bytes32)',v[:1],data(*v[1:]))]
            elif fn == 'addAsset':
                events = [log(to,'AssetAdded(address)',v)]
            elif fn == 'setExecutionSource':
                events = [log(to,'ExecutionSourceConfigured(address,bool,bytes32,bytes32,uint64)',
                              v[:1],data(*v[1:],1))]
            elif fn == 'configureNative':
                events = [log(to,'PoolConfigured(bytes32,address,address)',[plan['pool_ids'][pool],0,a['zzz']])]
                pool += 1
            elif fn == 'setRangeOrientation':
                revision += 1
                events = [log(a['rebalance_confirmation'],'ConfirmationInvalidated(uint64)',(),data(revision)),
                          log(to,'RangeOrientationChanged(bytes32,uint8,uint8)',v[:1],data(0,1))]
            elif fn == 'configureExecutionPools':
                events = [log(to,'ExecutionPoolsConfigured(uint64,bytes32[],bytes32)',[1,v[1]],
                              data(32,len(v[0]),*v[0]))]
            elif fn == 'addV4Route':
                events = [log(to,'V4RouteRecorded(bytes32,address,bytes32)',[42,a['zzz']],data(v[0]['reviewHash']))]
            elif fn == 'setEnabled':
                events = [log(to,'Enabled(bool)',(),data(*v))]
            elif to == a['rebalance_confirmation']:
                revision += 1
                sig = ('ConfirmationConfigured(uint32,uint32,uint64,bytes32)' if fn == 'configure' else
                       'ReferenceExitConfigured(bool,uint64,bytes32)')
                events = [log(to,sig,[v[-1]],data(*v[:-1],revision))]
            elif fn == 'setBaseURI':
                events = [log(to,'MetadataBaseChanged(string)',(),data(32)+string_tail(v[0]))]
            elif fn == 'configure':
                helper = 1
                commitment = history.mint_commitments(a,sale,helper)[0]
                events = [log(to,'MintConfigurationReviewed(uint64,bytes32,bytes32)',(),data(1,commitment,v[-1]))]
            elif fn == 'setMintEnd':
                events = [log(a['royalty_rewards'],'MintEndConfigured(uint64,uint256)',(),data(v[0],int(v[0])+3600))]
            elif fn == 'setRoyaltyBalanceGas':
                events = [log(to,'RoyaltyBalanceGasConfigured(uint32,uint64,bytes32)',(),data(v[0],2,v[1]))]
            else:
                helper += 1
                events = [log(a['seadrop_mint'],'SeaDropConfigurationChanging(uint64)',(),data(helper))]
                who = [a['nft']]
                body = '0x'
                if fn == 'updatePublicDrop':
                    sig = 'PublicDropUpdated(address,(uint80,uint48,uint48,uint16,uint16,bool))'
                    body = data(*(v[1][k] for k in ('mintPrice','startTime','endTime','maxTotalMintableByWallet',
                                                   'feeBps','restrictFeeRecipients')))
                elif fn == 'updateAllowList':
                    sig = 'AllowListUpdated(address,bytes32,bytes32,string[],string)'
                    who += [zero,v[1]['merkleRoot']]
                    expect(not v[1]['publicKeyURIs'],'unexpected fixture')
                    body = data(64,96,0)+string_tail(v[1]['allowListURI'])
                elif fn == 'updateDropURI':
                    sig = 'DropURIUpdated(address,string)'
                    body = data(32)+string_tail(v[1])
                else:
                    sig = {'updatePayer':'PayerUpdated(address,address,bool)',
                           'updateCreatorPayoutAddress':'CreatorPayoutAddressUpdated(address,address)',
                           'updateAllowedFeeRecipient':'AllowedFeeRecipientUpdated(address,address,bool)'}[fn]
                    who.extend(v[1:])
                events.append(log(D.SEADROP,sig,who,body))
            calls.append((to,c['calldata'],events))
    records = []
    for i,(to,payload,events) in enumerate(calls):
        txid = word(100+i)
        block = dict(number=hex(45+i//8),hash=word(300+i//8),timestamp=hex(45+i//8),
                     transactions=[word(100+j) for j in range(i//8*8,min(i//8*8+8,len(calls)))])
        coords = dict(blockNumber=block['number'],transactionIndex=hex(i%8),blockHash=block['hash'])
        party = {'from':plan['bootstrap'], 'to':to, 'type':'0x2'}
        tx = dict(**party, **coords,chainId=hex(4663),value='0x0',nonce=hex(43+i),hash=txid,input=payload)
        logs = [dict(ev,**coords,transactionHash=txid,logIndex=hex(i*4+j)) for j,ev in enumerate(events)]
        receipt = dict(**party, **coords,transactionHash=txid,status='0x1',contractAddress=None,logs=logs)
        records.append(dict(transaction=tx,receipt=receipt,block=block,sender_code='0x'))
    anchor = dict(chain_id=hex(4663),number=hex(50),timestamp=hex(50),hash=word(500),sender_code='0x',
                  bootstrap=plan['bootstrap'],can_configure=True,sealed=False,protocol_paused=True,
                  mint_paused=True,minted='0x0',confirmed_nonce=hex(43+len(records)),pending_nonce=hex(43+len(records)))
    return dict(schema=1,review_sha256=D.sha(D.render(plan)),anchor=anchor,records=records)


def run(home, output):
    capsule = (home/'assembled').resolve()
    D,_ = gate.load(capsule)
    output.mkdir(exist_ok=False)
    cases = []
    for folder,pin in zip(('config23b','config23c'),PINS,strict=True):
        base = home/folder
        plan, graph, sale = [D.decode((base/(k+'.json')).read_bytes(),D.MAX_OUTPUT) for k in ('plan','graph','sale')]
        expect(D.sha(D.render(plan)) == pin,'plan')
        whole = captures(D,plan,graph,sale)
        def verify(w):
            return check.verify(D,plan,graph,sale,'0',w)
        end = len(whole['records'])
        for count in range(1,end+1):
            partial = deepcopy(whole)
            partial['records'] = partial['records'][:count]
            partial['anchor'].update(confirmed_nonce=hex(43+count),pending_nonce=hex(43+count),
                                     protocol_paused=count>=2,mint_paused=count>=3)
            got = verify(partial)
            expect(got['status']==('incomplete' if count<end else 'receipts_matched') and
                   got['setup_receipts']==count-1 and got['sale_events_checked'] is (count==end)
                   and got['ready_for_submission'] is got['sealing_authorized'] is False, 'prefix')
        path = output/(folder+'.json')
        with path.open('xb') as f:
            f.write(D.render(whole))
        cases.append(dict(review=pin, captures=D.sha(path.read_bytes()),prefixes=end-1, full=got))
    refusals = {}
    def refuse(label,where,change,expected):
        candidate = deepcopy(whole)
        change(candidate, candidate['records'][where])
        try:
            verify(candidate)
        except check.Stop as e:
            expect(expected in str(e), label+' had unexpected stop '+str(e))
            refusals[label] = str(e)
        else:
            raise ValueError(label)
    refuse('stale review',0,lambda w,r:w.update(review_sha256='0'*64),'identity')
    refuse('pending',0,lambda w,r:w['anchor'].update(pending_nonce='0xff'),'pending')
    refuse('unknown send',0,lambda w,r:w['anchor'].update(confirmed_nonce='0xff'),'confirmed')
    refuse('too late',0,lambda w,r:w['anchor'].update(timestamp=hex(100)),'pre-TEAM')
    refuse('already minted',0,lambda w,r:w['anchor'].update(minted='0x1'),'pre-TEAM')
    refuse('mint running',0,lambda w,r:w['anchor'].update(mint_paused=False),'pause readback')
    refuse('missing pause',1,lambda w,r:w['records'].pop(1),'nonce')
    refuse('swapped pause event',1,lambda w,r:r['receipt']['logs'][0].update(data=data(0)),'pause result')
    refuse('missing receipt',2,lambda w,r:r.update(receipt=None),'unresolved')
    refuse('failed',4,lambda w,r:r['receipt'].update(status='0x0'),'reverted')
    refuse('different block',5,lambda w,r:r['block'].update(hash=word(800)),'slot')
    refuse('cross transaction',3,lambda w,r:r['block']['transactions'].__setitem__(1,word(909)),'conflicting')
    refuse('wrong sender',6,lambda w,r:r['transaction'].update({'from':word(9)[:42]}),'record 7')
    refuse('indirect',7,lambda w,r:r.update(sender_code='0x01'),'sender type')
    refuse('overpayment',8,lambda w,r:r['transaction'].update(value='0x1'),'value')
    refuse('network',8,lambda w,r:r['transaction'].update(chainId='0x1'),'chain')
    refuse('foreign nonce',9,lambda w,r:r['transaction'].update(nonce='0x33'),'nonce')
    refuse('wrong orientation',10,lambda w,r:r['transaction'].update(input='0x00'),'calldata')
    refuse('removed log',9,lambda w,r:r['receipt']['logs'][0].update(removed=True),'record 10')
    refuse('superseded log',10,lambda w,r:r['receipt']['logs'][0].update(data=data(7)),'strategy revision')
    refuse('wrong delay',-2,lambda w,r:r['receipt']['logs'][0].update(data=data(399,4000)),'opening')
    refuse('missing payer',-3,lambda w,r:r['receipt']['logs'].pop(),'SeaDrop')
    refuse('wrong payer',-3,lambda w,r:r['receipt']['logs'][1]['topics'].__setitem__(2,word(77)),'SeaDrop update differs')
    refuse('changed drop URI',-7,lambda w,r:r['receipt']['logs'][1].update(data=data(32,0)),'SeaDrop update differs')
    refuse('changed proof URI',-8,lambda w,r:r['receipt']['logs'][1].update(data=data(64,96,0,0)),'SeaDrop update differs')
    refuse('wrong configuration',-10,lambda w,r:r['receipt']['logs'][0].update(data=data(1,2,3)),'initial mint')
    refuse('helper revision',-4,lambda w,r:r['receipt']['logs'][0].update(data=data(6)),'upstream revision')
    refuse('repeated transaction',8,lambda w,r:r['block']['transactions'].__setitem__(1,word(102)),'across blocks')
    refuse('gas revision',-1,lambda w,r:r['receipt']['logs'][0].update(data=data(60000,1,1)),'revision')
    result = dict(script=D.sha((HERE/'rc_setup.py').read_bytes()),checker=D.sha(Path(__file__).read_bytes()),
                  cases=cases,refusals=refusals,submitted_transactions=0,deployment=False,sealing=False,
                  production_approved=False,scope='Offline synthetic envelope projections with selected log fields. '
                  'No RPC, full event coverage, construction, finality, fee, signature or permission proof.')
    with (output/'result.json').open('xb') as f:
        f.write(D.render(result))
    print(len(cases), 'complete,', sum(r['prefixes'] for r in cases), 'interrupted,',len(refusals),'refused')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--home', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    run(args.home, args.output)
