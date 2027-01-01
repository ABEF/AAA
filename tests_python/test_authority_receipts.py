"""Paired, pinned authority queues and supplied EOA nonce outcomes only."""
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest

from tests_python.test_authority_queue import capture, operation, reviewed
from tests_python.test_authority_turnover import Chain, addr, event, settings, word
from zzz_ops import authority_queue as queue, authority_receipts as check, operator_review as docs

CALL = operation(1,'c373a08e',0,source='pending')


class Later(Chain):
    """Same synthetic chain. The collection mint pause changes on a separate call."""
    def __init__(self):
        super().__init__()
        self.head = 19
        self.tx(15,event(3,'MintPauseChanged(bool)',[],[0]))
        self.put(16,3,'mintPaused()',(0,))

    def call(self,method,params):
        if method in ('eth_call','eth_getCode') and params[1]['blockHash']==word(916):
            if method=='eth_call':
                key = params[0]['to'],params[0]['data'],word(916)
                if key in self.answers:
                    return self.answers[key]
            params = [params[0],dict(params[1],blockHash=word(913))]
        return super().call(method,params)


def save(folder,cfg,raw,inventory):
    folder.mkdir(exist_ok=True)
    result = queue.review(cfg,raw,docs.digest(raw),inventory)
    for name,value in [('config',docs.canonical(cfg)), ('comparison',raw),
                       ('inventory',docs.canonical(inventory)),('review',docs.canonical(result))]:
        (folder/(name+'.json')).write_bytes(value)
    return docs.digest(docs.canonical(result))


class AuthorityReceipts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = settings()
        cls.next = deepcopy(cls.first)
        cls.next.update(before=cls.first['after'],after=dict(number=16,hash=word(916)))
        cls.next['previous']['keepers'] = [addr(16)]
        cls.next['intended']['mint_paused'] = False
        cls.earlier = capture(Chain(),cls.first)
        cls.later = capture(Later(),cls.next)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.old,self.new,self.history = base/'old',base/'new',base/'chain.json'
        self.left = queue.template(self.first,self.earlier,docs.digest(self.earlier))
        self.right = queue.template(self.next,self.later,docs.digest(self.later))
        for inventory in [self.left,self.right]:
            for wallet in inventory['wallets']:
                reviewed(wallet)
                if wallet['wallet']==addr(10):
                    wallet['kind']='eoa'
        self.previous = next(r for r in self.left['wallets'] if r['wallet']==addr(10))
        self.current = next(r for r in self.right['wallets'] if r['wallet']==addr(10))
        self.previous['operations']=[deepcopy(CALL)]
        self.current['next_nonce']=10
        common = {'from':addr(10),'to':addr(10),'type':'0x2','blockNumber':'0xe',
                  'blockHash':word(914),'transactionIndex':'0x0'}
        self.tx = dict(common,nonce='0x9',hash=word(314),chainId=hex(31337),value='0x0',input='0x')
        self.receipt = dict(common,transactionHash=word(314),status='0x1',log_count=0)
        self.blocks = [dict(number=hex(i),hash=word(i+900),parentHash=word(i+899),transactions=[word(i+300)])
                       for i in range(14,17)]
        self.body = dict(schema=1,chain_id=31337,genesis_hash=word(900),before=self.next['before'],
                         after=self.next['after'],blocks=self.blocks,
                         transactions=[dict(transaction=self.tx,receipt=self.receipt)])

    def inputs(self):
        old = save(self.old,self.first,self.earlier,self.left)
        new = save(self.new,self.next,self.later,self.right)
        self.history.write_bytes(docs.canonical(self.body))
        return self.old,old,self.new,new,self.history

    def review(self):
        return check.compare(*self.inputs())

    def test_confirmed_empty_self_transfer_and_competing_calls(self):
        self.previous['operations'].append(operation(1,'16c38b3c',0,source='pending'))
        result = self.review()
        self.assertEqual(result['attention'],[])
        self.assertEqual(result['compared_transactions'],1)
        self.assertEqual([x['outcome'] for x in result['outcomes']],['nonce_used_by_empty_self_transfer']*2)
        for k in ('signer_control_verified','completeness_verified','finality_verified',
                  'ready_for_submission','production_approved'):
            self.assertIs(result[k],False)

    def test_mined_call_revert_and_different_call_never_clear(self):
        self.tx['to']=self.receipt['to']=CALL['to']
        self.tx['input']=CALL['data']
        for status,data,wanted in [('0x1',CALL['data'],'matching_call_succeeded'),
                                   ('0x0',CALL['data'],'matching_call_reverted'),
                                   ('0x1','0x','different_call_at_nonce')]:
            self.receipt['status'],self.tx['input']=status,data
            result=self.review()
            self.assertIn('check_previous_operation',result['attention'])
            self.assertEqual(result['outcomes'][0]['outcome'],wanted)

    def test_saved_authorizations_and_contract_wallets_need_review(self):
        for source in ['proposal','saved']:
            self.previous['operations'][0]['source']=source
            self.body['transactions']=[]
            self.assertIn('check_previous_operation',self.review()['attention'])
        self.previous['operations'][0]['source']='pending'
        self.previous['kind']=self.current['kind']='contract'
        self.assertIn('check_previous_operation',self.review()['attention'])

    def test_gap_old_nonce_unknown_or_opaque_never_clear(self):
        self.body['transactions']=[]
        self.current['next_nonce']=9
        for n in (None,8,9,10):
            self.previous['operations'][0]['nonce']=n
            self.assertIn('check_previous_operation',self.review()['attention'])
        self.previous['operations']=[dict(source='pending',kind='other',nonce=9,to=None,value_wei=None,data=None)]
        self.assertIn('check_previous_operation',self.review()['attention'])

    def test_nonce_increase_without_receipts_and_unrelated_nonce(self):
        self.current['next_nonce']=11
        with self.assertRaises(ValueError):
            self.review()
        self.blocks[2]['transactions']=[word(316)]
        self.body['transactions'].append(dict(
            transaction=dict(self.tx,hash=word(316),nonce='0xa',blockNumber='0x10',blockHash=word(916)),
            receipt=dict(self.receipt,transactionHash=word(316),blockNumber='0x10',blockHash=word(916))))
        self.assertIn('other_nonce_activity',self.review()['attention'])

    def test_new_operation_and_prior_authority_alerts_retained(self):
        self.current['operations']=[operation(1,'16c38b3c',1,nonce=10)]
        self.assertIn('outstanding_operations',self.review()['attention'])
        self.current['operations']=[]
        self.first=deepcopy(self.first)
        self.first['intended']['mint_paused']=False
        self.earlier=capture(Chain(),self.first)
        self.left['comparison_sha256']=docs.digest(self.earlier)
        self.assertIn('earlier_authority_warning',self.review()['attention'])

    def test_missing_retired_wallet_rejected_even_if_no_longer_required(self):
        extra=reviewed(queue.blank_wallet(addr(88)))
        self.left['wallets'].append(extra)
        with self.assertRaises(ValueError):
            self.review()

    def test_quiet_interval_does_not_silence_no_change_warning(self):
        chain=Later()
        chain.rows=[row for row in chain.rows if row['blockNumber']!=hex(15)]
        del chain.receipts[word(315)]
        chain.put(16,3,'mintPaused()',(1,))
        self.next=deepcopy(self.next)
        self.next['intended']['mint_paused']=True
        self.later=capture(chain,self.next)
        self.right['comparison_sha256']=docs.digest(self.later)
        result=self.review()
        self.assertEqual(result['outcomes'][0]['outcome'],'nonce_used_by_empty_self_transfer')
        self.assertIn('no_change_receipts',json.loads(self.later)['attention'])
        self.assertIn('authority_review_required',result['attention'])

    def test_other_wallet_nonce_advance_stays_visible(self):
        for inventory in [self.left,self.right]:
            next(w for w in inventory['wallets'] if w['wallet']==addr(11))['kind']='eoa'
        next(w for w in self.right['wallets'] if w['wallet']==addr(11))['next_nonce']=10
        self.assertIn('wallet_identity_or_nonce_changed',self.review()['attention'])

    def test_authority_log_order_matches_order_of_transactions(self):
        changes=[dict(transaction=word(315),block=15,log=2),dict(transaction=word(999),block=15,log=3)]
        positions={word(315):(15,word(915),0),word(999):(15,word(915),1)}
        self.assertEqual(check._event_order(changes,positions),set(positions))
        with self.assertRaises(ValueError):
            check._event_order(changes,{word(315):(15,word(915),1),word(999):(15,word(915),0)})
        changes[1]['log']=2
        with self.assertRaises(ValueError):
            check._event_order(changes,positions)

    def test_tamper_missing_link_bad_receipt_or_unreviewed_input(self):
        for obj,key,bad in [(self.tx,'chainId','0x1'),(self.tx,'nonce','0x09'),(self.tx,'nonce','0xa'),
                            (self.receipt,'transactionHash',word(4)),(self.receipt,'log_count',True),
                            (self.receipt,'log_count',1),(self.receipt,'status','0x2'),
                            (self.receipt,'from',addr(21)),(self.receipt,'transactionIndex','0x1'),
                            (self.blocks[1],'parentHash',word(76)),(self.blocks[2],'hash',word(777)),
                            (self.blocks[1],'transactions',[]),(self.blocks[2],'transactions',[word(314)]),
                            (self.body,'chain_id',True),(self.body,'transactions',self.body['transactions']*2),
                            (self.current,'next_nonce',9)]:
            old=obj[key]
            with self.subTest(key=key),self.assertRaises(ValueError):
                obj[key]=bad
                self.review()
            obj[key]=old
        self.tx['type']=self.receipt['type']='0x4'
        with self.assertRaises(ValueError):
            self.review()

    def test_pins_raw_inventory_and_duplicate_keys(self):
        args=self.inputs()
        with self.assertRaises(ValueError):
            check.compare(self.old,'0'*64,*args[2:])
        self.history.write_bytes(b'{"schema":1,'+self.history.read_bytes()[1:])
        with self.assertRaises(ValueError):
            check.compare(*args)
        args=self.inputs()
        self.previous['operations']=[]
        (self.old/'inventory.json').write_bytes(docs.canonical(self.left))
        with self.assertRaises(ValueError):
            check.compare(*args)

    def test_private_cli_stops_without_overwriting(self):
        command=Path(__file__).resolve().parents[1]/'scripts/check-authority-receipts.py'
        main=runpy.run_path(str(command))['main']
        target=self.old.parent/'private.json'
        def run():
            a,b,c,d,e=self.inputs()
            args=['--before',str(a),'--before-sha256',b,'--after',str(c),'--after-sha256',d,
                  '--capture',str(e),'--output',str(target)]
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
                rc=main(args)
            self.assertNotIn(str(target),err.getvalue())
            return rc
        self.assertEqual(run(),0)
        original=target.read_bytes()
        self.assertEqual(run(),1)
        self.assertEqual(target.read_bytes(),original)
        target=self.old.parent/'stopped.json'
        self.current['operations']=[deepcopy(CALL)]
        self.assertEqual(run(),2)
        self.assertFalse(json.loads(target.read_bytes())['ready_for_submission'])
