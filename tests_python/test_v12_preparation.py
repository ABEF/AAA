"""Synthetic, explicitly V12-only unsigned preparation at a pinned block."""
from zzz_ops.abi import keccak256
from tests_python.v12_wallet_fixture import bind_v12, put_artwork
from tests_python.v10_website_fixture import Current7Activation, data
from tests_python.export_v10_website_fixtures import ClaimRPC
from tests_python.test_frontend_api import addr, words
from frontend_api.service import Projection, ProjectionError, ZERO
from frontend_api.activation import ActivationTransactions
from frontend_api.transactions import Transactions, TransactionInputError
from tests_python.test_frontend_transactions import transaction_config
import unittest

def identity(vault, ordinal, chain=31337):
    return int.from_bytes(keccak256(bytes.fromhex(words(chain, vault, ordinal)[2:])), 'big')


def rekey(responses, old, new):
    # Only freshly constructed in-memory ABI stubs, never a deployment snapshot.
    before, after = words(old)[2:], words(new)[2:]
    updated = {(target, call.replace(before, after)): result.replace(before, after)
               for (target, call), result in responses.items()}
    responses.clear()
    responses.update(updated)


class FixedActivation(Current7Activation):
    def trace(self, tx):
        root=super().trace(tx)
        begin, _, end=root['calls']
        def action(signature, *args):
            return dict(type='CALL', **{'from':self.c['contribution_pricing'],'to':self.c['oracle']},
                input=data(signature,*args), output='0x',calls=[],logs=[],value='0x0')
        begin['calls']=[action('beginExecution(address)',addr(20))]
        for token,value in self.price_bounds.items():
            call=action('executionBounds(address)',token)
            call.update(type='STATICCALL',output=words(value['lower'], value['upper'], value['fingerprint']))
            begin['calls'].append(call)
        end['calls']=[action('endExecution()')]
        # Explicit direct-contribution planner and captured same-pool post-state.
        vault = root['calls'][1]
        vault['calls'][-1]['calls'][0]['calls']=[]
        a0, a1 = (self.amount,0) if self.source==ZERO else (0,self.amount)
        amount_out=self.amount*99//200
        plan=action('plan(bytes32,int24,int24,uint256,uint256)',self.pool,
                    self.q.lower % 2**256, self.q.upper, a0, a1)
        plan.update({'from':self.c['liquidity'],'to':self.c['balancing_router']},
                    output=words(self.pool,int(self.source==ZERO),self.amount-amount_out,amount_out,
                                 amount_out,2**96,2**96,1,1,2**96,0,0,10020,10**24))
        vault['calls'][4]['calls']=[plan]
        return root

def setup(case,**kw):
    f=FixedActivation(case, **kw)
    bind_v12(f.config,f.c,f.put,f.codes)
    identifier = identity(f.c['vault'],2)
    for responses in (f.responses, f.inner.responses):
        rekey(responses, f.inner.nft_id, identifier)
    f.inner.nft_id = identifier
    f.request['token_id'] = str(identifier)
    put_artwork(f.c,f.put,2,f.inner.nft_id)
    for role in ('oracle','contribution_pricing'):
        f.put(f.c[role],'EXECUTION_PRICE_VERSION()',values=(1,))
    f.put(f.c['oracle'],'executionActive()',values=(0,))
    f.put(f.c['oracle'],'executionSourceRevision()',values=(2,))
    f.activation_config['contracts']['protocol_policy']=f.config['contracts']['protocol_policy']
    f.p=Projection(f.config, f, clock=lambda:4000)
    f.activation_config.update(projection_sha256=f.p.identity,execution_price_version=1,lp_routing_version=3)
    f.service=ActivationTransactions(f.p,f.activation_config)
    return f


def claims(f):
    p=Projection(f.config,ClaimRPC(f),clock=lambda:4000)
    service=Transactions(p,transaction_config(p))
    request=dict(action='claim',wallet=addr(30),claims=[
        dict(token_id=str(f.inner.nft_id),asset=a,royalty=r)
        for a,r in [(ZERO,False),(ZERO,True),(addr(21),True)]])
    return service,request


class V12UnsignedPreparation(unittest.TestCase):
    def test_exact_native_activation_and_fixed_token_growth(self):
        for growth, asset in [(False,ZERO),(True,addr(20))]:
            with self.subTest(growth=growth):
                f=setup(self,increase=growth,asset=asset,residual=growth)
                draft=f.service.prepare(f.request)
                self.assertEqual('activation_transaction',draft['kind'])
                self.assertEqual('2',draft['contribution_policy']['version'])
                self.assertEqual(12,draft['provenance']['canonical_schema'])
                self.assertEqual(3,draft['provenance']['lp_routing_version'])
                self.assertEqual(str(f.amount*97//100),draft['minimum_deployed_usd_18'])
                for field in ('marginal_deployed_usd_18','net_contribution_usd_18','shares_added_raw'):
                    self.assertEqual(str(f.amount*99//100),draft['contribution'][field])

    def test_exact_approval_and_projection_binding(self):
        f=setup(self,increase=False,asset=addr(20),approval=True)
        draft=f.service.prepare(f.request)
        self.assertEqual('approval_required',draft['kind'])
        step,=draft['approval_steps']
        self.assertEqual((addr(20),str(f.amount),True),
                         (step['asset'],step['amount_raw'],step['reprepare_after_confirmation']))
        for incorrect in ('0'*64,None):
            config=f.activation_config.copy()
            config.pop('projection_sha256')
            if incorrect:
                config['projection_sha256']=incorrect
            with self.assertRaisesRegex(ValueError,'exact reviewed projection'):
                ActivationTransactions(f.p,config)

    def test_entrant_quote_inconsistent_with_settlement_is_refused(self):
        f=setup(self,increase=True)
        original=f.trace
        def drift(tx):
            root=original(tx)
            frame=root['calls'][1]['calls'][4]['calls'][0]
            raw=frame['output']
            frame['output']=raw[:194]+words(f.amount*99//200+1)[2:]+raw[258:]
            return root
        f.trace=drift
        with self.assertRaisesRegex(ProjectionError,'exact entrant swap'):
            f.service.prepare(f.request)

    def test_mixed_claim_plan_and_direct_claim_without_mint(self):
        f=setup(self,increase=True)
        t,request=claims(f)
        with self.assertRaisesRegex(TransactionInputError,'OpenSea'):
            t.prepare(dict(action='mint',wallet=addr(30)))
        draft=t.prepare(request)
        plan=t.plan_claims(request)
        self.assertEqual(['18','33333333333333333333','25000001'],[x['view_raw'] for x in plan['entries']])
        self.assertEqual(draft['transaction'],plan['next_batch']['transaction'])
        for record in (draft,plan,plan['next_batch']):
            self.assertEqual(12,record['provenance']['canonical_schema'])
        self.assertFalse(plan['automatic_submission'])

    def test_cross_paired_id_and_wrong_weight_stop_every_unsigned_path(self):
        for wrong in ('id','weight'):
            with self.subTest(fault=wrong):
                f=setup(self,increase=True)
                if wrong=='id':
                    f.put(f.c['nft'],'mintOrdinalOf(uint256)',(f.inner.nft_id,),(1,))
                    f.put(f.c['nft'],'tokenAtOrdinal(uint256)',(1,),(f.inner.nft_id,))
                else:
                    f.put(f.c['royalties'],'weightOf(uint256)',(f.inner.nft_id,),(3,))
                t,request=claims(f)
                for operation,body in ((t.prepare,request),(t.plan_claims,request),(f.service.prepare,f.request)):
                    with self.assertRaisesRegex(ProjectionError,'mint identity|Activation weight'):
                        operation(body)

    def test_exact_quote_minimum_signed_delta_and_repeated_trace(self):
        from frontend_api.activation_trace import _verify_contribution_plan as check
        pool='0x'+'fe'*32
        def parameters(amount):
            req=dict(pool=pool,_contribution_amount0=amount,_contribution_amount1=0,_ticks=(-60,60),
                     lp_execution=dict(execution_revision=1,execution_pools=[pool]))
            frame=dict(input=data('plan(bytes32,int24,int24,uint256,uint256)',pool,2**256-60,60,amount,0))
            return req,frame
        req,frame=parameters(7)
        plan=[int(pool,16),1,4,3,2,2**96,2**96,1,1,2**96,0,0,10020,42]
        check(frame,plan,[3,3],req)
        with self.assertRaisesRegex(ProjectionError,'Same-snapshot'):
            check(frame,plan[:4]+[1]+plan[5:],[3,3],req)
        with self.assertRaisesRegex(ProjectionError,'route or budget'):
            check(frame,plan[:4]+[0]+plan[5:],[3,3],req)
        req,frame=parameters(2**127+1)
        with self.assertRaisesRegex(ProjectionError,'route or budget'):
            check(frame,plan[:2]+[2**127+1]+plan[3:],[0,3],req)
        # Negative int128 has one more unit of magnitude than positive int128.
        check(frame,plan[:2]+[2**127]+plan[3:],[1,3],req)
        req,frame=parameters(7)
        check(frame,[0]*6+[2**96,1,1]+[0]*5,[7,0],req)
