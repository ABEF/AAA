"""Only new local Anvil, imported 384-paid state. No signer, CREATE or configuration."""
from pathlib import Path
import gzip
import io
import json
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'popl-return'))
from operations import (tool,capsule,claim_config,digest,EXTRAS,offline,Projection,planner,
                        PIN,snapshot,owner,restore,screen,record,need,number,sha)
from receipts import Tape,selector,address,release
from four import hash_rows
from allocate import calculate
from exit4 import backing
from pay import WALLET
from holder_exit import COMPILER
from zzz_ops.rpc import Rpc

REFUSE=416


def start(args,seed,ctx,genesis):
    # Synthetic wallet code only in the initial allocation. It accepts during review
    # at block 3, refuses from block 4 and can transfer the NFT to the second owner.
    need(sha(args.compiler)==COMPILER and WALLET not in seed['accounts'],'Compiler or fixture')
    nft=ctx['contracts']['nft']
    destination=ctx['extra']['entrant']
    token=ctx['ids'][REFUSE-1]
    source=f"""// SPDX-License-Identifier: MIT
pragma solidity 0.8.37;
interface NFT {{ function transferFrom(address,address,uint256) external; }}
contract Receiver {{
    receive() external payable {{ require(block.number < 4); }}
    function release() external {{
        require(msg.sender==address(uint160({number(destination)})));
        NFT(address(uint160({number(nft)}))).transferFrom(address(this),msg.sender,{token});
    }}
}}"""
    body=dict(language='Solidity',sources={'Test.sol':dict(content=source)},settings=dict(
        evmVersion='cancun',outputSelection={'*':{'*':['evm.deployedBytecode.object']}}))
    result=subprocess.run([str(args.compiler.resolve()),'--standard-json'],input=json.dumps(body).encode(),
                          capture_output=True,timeout=30,check=True)
    obj=json.loads(result.stdout)
    need(not obj.get('errors'),'Test receiver compiler diagnostics')
    code='0x'+obj['contracts']['Test.sol']['Receiver']['evm']['deployedBytecode']['object']
    alloc={k:{**row,'nonce':hex(row['nonce'])} for k,row in seed['accounts'].items()}
    alloc[WALLET]=dict(balance='0x0',code=code,nonce='0x1',storage={})
    stamp=seed['stamp']
    genesis.update(alloc=alloc,timestamp=hex(stamp),baseFeePerGas='0x7')
    path=args.output/'private-genesis.json'
    record(path,genesis)
    initial=args.output/'private-start.json'
    with screen.lab.Lab(args.anvil,path,args.output/'empty',stamp) as node:
        root=node.genesis
        blob=bytes.fromhex(node.call('anvil_dumpState')[2:])
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream: raw=stream.read((8<<20)+1)
        need(len(raw)<8<<20 and len(json.loads(raw)['accounts'])==len(alloc),'Genesis size')
        with initial.open('xb') as f:f.write(raw)
    return dict(block=0,tip=root,stamp=stamp,anchor=None,sends=[],paid=seed['book']['paid'][:],
                owners=seed['book']['owners'].copy(),attempts=[],prior=PIN,dump=sha(initial),
                release=release,receiver=digest(bytes.fromhex(code[2:]))),initial


def restore_lab(args,logfile,pin):
    info=screen.load(logfile,pin)
    initial=logfile.parent/'node/private.json'
    need(sha(initial)==info['dump'] and info['prior']==PIN and info['release']==release
         and initial.stat().st_size<=32<<20,'Changed restart input')
    return info,initial


def connect(args,s,ctx,node,seed,log):
    s.node,s.folder,s.a,s.ids=node,args.output,ctx['contracts'],ctx['ids']
    s.accounts,s.book,s.state=seed['accounts'],seed['book'],{}
    s.book.update(paid=log['paid'],owners=log['owners'])
    s.head=node.head()
    s.blocks,s.txs,s.stamp=[s.head],[],log['stamp']
    s.until=s.stamp+300
    s.gov=address(s.one('access','governance()'))
    s.other=ctx['extra']['entrant']
    s.legs=0,number(s.a['zzz'])
    need(s.gov!=s.other and s.one('migration','exitPhase()')==3
         and s.book['due']==calculate(s)[0] and digest(bytes.fromhex(
            node.call('eth_getCode',WALLET,'latest')[2:]))==log['receiver'],'Wrong ledger')
    s.allowed={s.a['migration']:{tool['SELECTOR']},s.a['nft']:{selector('transferFrom(address,address,uint256)')},
               WALLET:{selector('release()')}}
    for who in [s.gov,s.other]:
        need(node.call('eth_getCode',who,'latest')=='0x','Lab EOA')
        node.call('anvil_impersonateAccount',who)
    if not log['anchor']:
        s.advance_to(s.stamp+1)
        log['anchor']=s.head['hash']
        move(s,REFUSE,WALLET)
        move(s,385,s.other)
        need(number(s.head['number'])==3,'Unexpected review height')
    cfg,fee=claim_config(s)
    cfg.update(deployment_block_hash=log['anchor'])
    who=snapshot(s)
    catalog=offline.FixedArtworkCatalog(capsule,guarded_only=True)
    extra={k:dict(address=s.a[k],code_hash=digest(bytes.fromhex(s.accounts[s.a[k]]['code'][2:]))) for k in sorted(EXTRAS)}
    identity=Projection(cfg,who,clock=lambda:s.stamp).identity
    policy=dict(schema=1,projection_sha256=identity,reference_sha256=catalog.reference_sha256,
                source_snapshot_sha256=catalog.source_snapshot_sha256,extra_contracts=extra,
                governance=s.gov,fee_policy=fee)
    return cfg,policy,catalog


def move(s,n,to):
    src=owner(s,n)
    need(src!=to,'Owner unchanged')
    token=s.ids[n-1]
    if src==WALLET:
        need(n==REFUSE and to==s.other,'Bad release')
        tx=dict(to=WALLET,data=selector('release()'),**{'from':s.other})
    else:tx=s.tx(src,'nft','transferFrom(address,address,uint256)',number(src),number(to),token)
    s.send('transfer',tx)
    s.book['owners'][str(n)]=to
    need(s.one('nft','ownerOf(uint256)',token)==number(to),'Transfer mismatch')


def clock(s):
    wall=time.monotonic()
    return lambda:s.stamp+int(time.monotonic()-wall)


def anchored(s):
    rpc=snapshot(s)
    read=rpc.call
    local=Rpc(['http://127.0.0.1:'+str(s.node.port)],4663)
    def request(method,params=None):
        if method in ('eth_getTransactionByHash','eth_getTransactionReceipt','eth_getLogs') or (
                method=='eth_getBlockByNumber' and params[0] not in ('latest',s.head['number'])):
            need(s.node.head()==s.head,'Mixed receipt anchor')
            return local.call(method,params)
        return read(method,params)
    rpc.call=request
    return rpc


def inventory(s,log,config):
    cfg,policy,catalog=config
    rpc=anchored(s)
    recent=log['sends'][-1:]
    result=tool['reconcile'](cfg,policy,catalog,recent,rpc=rpc,clock=clock(s),batch_reads=True)
    expected=s.book['paid']
    statuses=[]
    for n,token,who,b,q,eth,zzz,status in result['positions']:
        key,shares=s.book['entries'][str(n)]
        need(int(token)==s.ids[n-1] and who==owner(s,n) and int(q)==shares and
             int(result['terminal']['settlement_buckets'][b]['bucket'])==s.book['keys'][key] and
             [int(eth),int(zzz)]==s.book['due'][str(n)] and status in ('paid','unpaid'),'Changed rights')
        if status=='paid':statuses.append(n)
    need(len(statuses)==len(set(expected))==len(expected) and statuses==sorted(expected)
         and len(result['positions'])==1000,'Receipt ledger disagreement')
    if recent:
        receipt=result['receipts'][0]
        need(receipt['outcomes']==log['attempts'][-1]['outcomes'],'Unexpected receipt')
    backing(s)
    return result


def distribute(s,log,config,group):
    cfg,policy,catalog=config
    ids=[str(s.ids[n-1]) for n in group]
    req=dict(schema=1,action='distribute_principal',parameters={'nft_ids':ids},expires_at=str(s.stamp+240),
             review_notes_sha256=hash_rows(group),evidence_sha256=[PIN])
    timer=clock(s)
    plan=planner['plan'](cfg,policy,req,catalog,rpc=anchored(s),clock=timer)
    review=plan['next_unsigned_review']
    need(not plan['ready_for_submission'] and review and not review['ready_for_submission']
         and plan['anchor']['hash']==s.head['hash'] and timer()<plan['valid_until'],'Unreviewed')
    entries=review['snapshot']['controls']['payout']['selected_entries']
    chosen=[r['ordinal'] for r in entries]
    need(all(r['status']=='eligible' and r['owner']==owner(s,r['ordinal']) for r in entries)
         and chosen==[n for n in group if n not in log['paid'] and
                       not (n==REFUSE and log['sends'] and owner(s,n)==WALLET)],'Unexpected recipients')
    ids=[s.ids[n-1] for n in chosen]
    tx=review['transaction']
    expected=s.tx(s.gov,'migration','distributePrincipal(uint256[])',32,len(ids),*ids,gas=12000000)
    need(tx==dict(expected,chainId=hex(4663),value='0x0'),'Different reviewed call')
    before={who:[s.cash(who,c) for c in s.legs] for who in (s.gov,s.other,WALLET)}
    got=s.send('payout',expected,12000000,125,True)
    receipt=s.txs[-1]['receipt']
    due=s.book['due']
    count=0
    outcomes=[]
    for n in chosen:
        who=owner(s,n)
        if who==WALLET:
            need(n==REFUSE and not log['sends'],'Unexpected deferral')
            outcomes.append([n,'deferred',None])
            continue
        outcomes.append([n,'paid',who])
        for k in (0,1):before[who][k]+=due[str(n)][k]
        count+=1
        log['paid'].append(n)
    fee=number(receipt['gasUsed'])*number(receipt['effectiveGasPrice'])
    before[s.gov][0]-=fee
    need(number(got)==len(chosen) and count>0 and
         all(pair==[s.cash(who,c) for c in s.legs] for who,pair in before.items()),'Recipient deltas or gas')
    log['sends'].append(receipt['transactionHash'])
    log['attempts'].append(dict(outcomes=outcomes,skipped=len(plan['skipped']),isolated=len(plan['isolated_no_progress']),
                               gas=number(receipt['gasUsed']),balance=backing(s),probes=plan['count_probes']))
    print('Paid through',len(log['paid']),'gas',number(receipt['gasUsed']),'calls',s.node.calls,flush=True)


def run(args):
    ctx,_,genesis,_=screen.state(args)
    seed=restore(args.prefix/'term1/private-paid384.gz',PIN)
    if args.resume:
        log,initial=restore_lab(args,args.resume,args.pin)
    else:log,initial=start(args,seed,ctx,genesis)
    class Node(screen.lab.Lab):
        def identity(self):
            head=self.head()
            need(number(self.call('eth_chainId'))==4663 and number(head['number'])==log['block'] and
                 head['hash']==log['tip'] and number(head['timestamp'])==log['stamp'],'Restart hash')
            self.genesis=log['tip']
    with Node(args.anvil,initial,args.output/'node',log['stamp'],True) as node:
        s=Tape.__new__(Tape)
        config=connect(args,s,ctx,node,seed,log)
        for _ in range(4):
            view=inventory(s,log,config)
            unpaid=[r[0] for r in view['positions'] if r[-1]=='unpaid']
            if not unpaid:break
            if len(log['sends'])==1:
                need(view['for_fresh_review']['previously_deferred']==[[str(s.ids[REFUSE-1])]],'Missed deferral')
                group=[385]+unpaid[:2]
            else:
                if len(log['sends'])==4 and owner(s,REFUSE)==WALLET:
                    move(s,REFUSE,s.other)
                    move(s,385,s.gov)
                    inventory(s,log,config)
                group=[n for n in unpaid if not (n==REFUSE and len(log['sends'])>1 and owner(s,n)==WALLET)][:32]
            distribute(s,log,config,group)
        if len(log['paid'])==1000:
            end=inventory(s,log,config)
            need(end['totals']==dict(paid=1000) and backing(s)==[0,0],'Incomplete')
        log.update(block=number(s.head['number']),tip=s.head['hash'],stamp=s.stamp)
        log['accounts']=screen.lab.capture(node,args.output,s.head)
    log['dump']=sha(args.output/'node/private.json')
    path=args.output/'private-run.json'
    record(path,log)
    print('Stopped',len(log['paid']),sha(path),flush=True)


if __name__=='__main__':
    parser=screen.parser()
    parser.add_argument('--prefix',type=Path,required=True)
    parser.add_argument('--compiler',type=Path,required=True)
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--pin')
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    run(args)
