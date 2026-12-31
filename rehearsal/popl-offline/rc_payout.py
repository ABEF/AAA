"""RC1 terminal exit, mixed ERC721 holders and retained rights. Private calls only."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from vault_pair import runtime, screen, need, rights, session, hash_rows, number, digest, record, POP, checks
from session import Scenario
import closing_fees
import terminal

MANIFEST = '827a15c00977dcdff18c340463ef45a5789e57fca89e852f39017c88191e1670'
BOUND_SHA = 'fe3eea8c4aa2245e732498d248d6eee7fa1325a965096a8b89d384cc17157596'
BOUND_KECCAK = '0x3f305cff4f29170f691f81b263b44e4e62e2f95b8718a82c91d23ce3c791fb3d'


def candidate(cap,s):
    manifest = json.loads(runtime.read(cap/'release/popl.json',MANIFEST))
    path = 'release/vault-rc1/graph.json'
    graph = json.loads(runtime.read(cap/path,manifest['service_sha256'][path]))
    compiler = json.loads(runtime.read(cap/'guarded-v12/compiler-output.json',
                                       manifest['compiler']['output_sha256'],64<<20))
    spec = graph['instances']['vault']
    template = bytes.fromhex(compiler['contracts']['src/ZZZVault.sol']['ZZZVault']['evm']['deployedBytecode']['object'])
    need(runtime.sha(template)==spec['template_sha256'] and len(template)==23810,'Vault source')
    values = dict(access=number(s.a['access']),migrationBudget=number(s.a['budget']),canonicalChainId=4663)
    body = runtime.bind(template,spec['offsets'],values)
    raw = bytes.fromhex(body[2:])
    need(runtime.sha(raw)==BOUND_SHA and digest(raw)==BOUND_KECCAK,'Bound RC1 runtime')
    need(s.state=={} and s.accounts[s.a['vault']]['code']!=body,'Unmodified fixture')
    old = s.one('canonical','deploymentCommitment()')
    s.state = {s.a['vault']:{'code':body}}
    for name,value in values.items():
        need(s.one('vault',name+'()')==value,'Bound getter')
    need(old and s.one('canonical','deploymentCommitment()') not in (0,old) and
         s.get('vault','group(uint256)',s.bucket)==s.group,'Commitment or custody')
    s.results['predecessor'] = checks(s.node,s.ctx,s.accounts,s.state,False)
    return body


class Payout(Scenario):
    def protected(self):
        return hash_rows({name:self.state.get(self.a[name],{}) for name in
            ('vault','fees','rewards','membership','royalties','liquidity','position_manager')})

    def step(self,label,tx,**flags):
        if label=='rejecting receiver':
            before = [self.cash('nft',asset) for asset in self.legs]
        result,tr = super().step(label,tx,**flags)
        if label=='close':
            self.locked = self.protected()
            self.paid = []
        if label=='rejecting receiver':
            need([self.cash('nft',asset) for asset in self.legs]==before,'Deferred token or ETH escaped')
        if label in ('distribute','owner fallback'):
            self.paid.extend(self.events(tr,'migration','PrincipalPaid(uint256,address,address,uint256,uint256)'))
        if label=='unpause':
            need(self.locked==self.protected(),'Payout touched protected ledgers')
            need(len(self.paid)==len({r[0] for r in self.paid})==999 and
                 all(r[1]==r[2] and min(r[3:])>0 for r in self.paid) and
                 {r[0] for r in self.paid}==set(self.ids[:-1]) and
                 terminal.principal(self,self.ids[-1])==[0,0,1],'Paid set')
            need(self.one('nft','ownerOf(uint256)',self.ids[-1])==
                 self.one('nft','ownerOf(uint256)',self.ids[0])==number(self.other) and
                 self.one('nft','balanceOf(address)',number(self.other))==2,'Mixed wallet')
            self.results['paid_sha256']=hash_rows(self.paid)
        return result,tr


def royalties(s):
    first,dormant = s.ids[0],s.ids[-1]
    units = [(v>>11)+1 for v in rights._order()[:-1]]
    total = sum(units)
    sample = sorted({0,999,*(units.index(w) for w in (1,2,3))})
    def due(i,asset=0):
        return s.one('royalties','claimable(uint256,address)',s.ids[i],asset)
    old = [due(i) for i in sample]
    need(total==s.one('royalties','totalWeight()') and old[-1]==0 and min(old[:-1])>0,
         'Royalty cohort')
    need(s.get('nft','evolution(uint256)',first)==[1,4] and
         not s.one('royalties','weightOf(uint256)',dormant),'Paid or dormant stage')
    initial = s.cash('royalties',0)
    s.step('post-exit royalty',{'to':s.a['royalties'],'from':s.gov,'value':hex(total),'data':'0x'})
    s.step('sync ETH',s.tx(s.other,'royalties','sync(address)',0))
    need([due(i) for i in sample]==[n+(units+[0])[i] for i,n in zip(sample,old,strict=True)] and
         initial+total==s.cash('royalties',0)==s.one('royalties','liabilities(address)',0),
         'Future weights, dormant or backing')
    proof=[]
    for asset in (0,number(s.a['currency_63'])):
        claim = lambda who: s.tx(who,'royalties','claim(uint256,address)',first,asset)
        s.reject('previous royalty holder',claim(s.gov),'Unauthorized')
        earned = due(0,asset)
        before = s.cash('royalties',asset)
        credit = s.cash(s.other,asset)
        result,_ = s.step('current owner royalty',claim(s.other),claim=True)
        need(result==[earned] and earned>0 and due(0,asset)==due(999,asset)==0 and
             before-earned==s.cash('royalties',asset)==s.one('royalties','liabilities(address)',asset)
             and s.cash(s.other,asset)==credit+earned,'Transferred royalty credit or balance')
        proof.append(earned)
    s.results['royalties']=dict(sample=len(sample),weights=[1,2,3],cycle=total,
                              dormant_credit=0,transferred_holder_claims=proof)


def run():
    cli=screen.parser()
    cli.add_argument('--capsule',type=Path,required=True)
    opt=cli.parse_args()
    out=opt.output.resolve()
    out.mkdir(exist_ok=False)
    screen.load(opt.population/'population.json',POP)
    ctx,info,accounts,node=screen.restart(opt,out)
    with node as local:
        s=Payout(local,ctx,info,accounts,out)
        body=candidate(opt.capsule.resolve(strict=True),s)
        closing_fees.final(s)
        royalties(s)
        need(local.head()==s.head and not local.reconstruct and s.state[s.a['vault']]['code']==body,
             'Synthetic state or mode drift')
    need(local.child.poll() is not None,'Unclosed process')
    record(out/'result.json',dict(manifest=MANIFEST,bound_vault=BOUND_SHA,anvil=screen.lab.ANVIL,
        base_graph=screen.GRAPH_SHA,anchor=s.head['hash'],costs=s.costs,rejections=s.rejections,
        checks=s.results,requests=local.calls,deployment=False,submitted_transactions=0,sealing=False,
        production_approved=False))
    print('RC1 mixed holders complete',len(s.costs),len(s.rejections),local.calls)


if __name__=='__main__':
    run()
