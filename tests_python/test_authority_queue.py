"""Queue coverage for sealed governance rotation. Fixtures only, no wallet or RPC."""
import contextlib
from copy import deepcopy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

from tests_python.test_authority_turnover import Chain, addr, nominee, payout, settings, word
from zzz_ops import authority_queue as queue, authority_turnover, operator_review as docs


def capture(chain, cfg):
    events = authority_turnover.inspect(chain, cfg)
    return docs.canonical(authority_turnover.inspect(deepcopy(chain), cfg, events))


def operation(contract, selector, *args, nonce=9, source='proposal'):
    data = '0x'+selector+''.join(word(v)[2:] for v in args)
    return dict(to=addr(contract), value_wei=0, nonce=nonce, data=data, source=source, kind='call')


def reviewed(wallet):
    wallet.update(kind='contract', next_nonce=9, proposals_checked=True, saved_approvals_checked=True,
                  pending_checked=True, alternate_paths_checked=True, operations=[],
                  evidence_sha256=docs.digest(wallet['wallet'].encode()))
    return wallet


class QueueTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = settings()
        cls.raw = capture(Chain(), cls.cfg)

    def setUp(self):
        self.prepare(self.raw)

    def prepare(self, raw):
        self.raw, self.pin = raw, docs.digest(raw)
        self.inv = queue.template(self.cfg, self.raw, self.pin)
        self.roster = {int(w['wallet'],16): reviewed(w) for w in self.inv['wallets']}

    def check(self):
        return queue.review(self.cfg, self.raw, self.pin, self.inv)

    def test_scoped_empty_queue_requires_explicit_review(self):
        self.assertEqual(set(self.roster), {10,11,12,13,14,16})
        result = self.check()
        self.assertEqual(result['attention'], [])
        for key in ('ready_for_submission','completeness_verified','signer_control_verified','production_approved'):
            self.assertIs(result[key], False)
        initial = self.inv
        for key in self.roster[10]:
            self.inv = deepcopy(initial)
            self.inv['wallets'][0][key] = None
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check()

    def test_no_lost_retiring_or_transient_nominee(self):
        c = Chain()
        c.tx(12, nominee(19), nominee(0), nominee(14))
        self.prepare(capture(c, self.cfg))
        self.assertIn(19, self.roster)
        self.assertIn('authority_review_required', self.check()['attention'])
        for who in (19,10,11,12):
            with self.subTest(who=who), self.assertRaises(ValueError):
                self.inv['wallets'].remove(self.roster[who])
                try:
                    self.check()
                finally:
                    self.inv['wallets'].append(self.roster[who])
        self.inv['wallets'].append(self.roster[10])
        with self.assertRaises(ValueError):
            self.check()

    def test_competing_cancellations_and_unspent_acceptance(self):
        c = Chain()
        c.tx(13,payout(15,2))
        c.put(13,2,'salePolicy()',(50000000000000000,13,15,2))
        self.prepare(capture(c, self.cfg))
        self.roster[14]['operations'] = [operation(2,'e76ecad4',0,123),
                                         operation(2,'e76ecad4',20,124,source='pending')]
        self.roster[15]['operations'] = [operation(2,'c194cd1d',nonce=10,source='saved')]
        self.roster[10]['operations'] = [operation(1,'238efcbc',nonce=8,source='saved')]
        result = self.check()
        earlier, clear, replace, saved = result['operations']
        self.assertEqual((earlier['nonce_state'],earlier['sender_matches_nominee']),('earlier',False))
        self.assertEqual(earlier['hazard'],'acceptance_can_match_later')
        self.assertTrue(clear['competing_nonce'] and replace['competing_nonce'])
        self.assertTrue(clear['clears_pending'])
        self.assertEqual(clear['current_pending'],addr(15))
        self.assertEqual(saved['nonce_state'],'future')
        self.assertTrue(saved['sender_matches_nominee'])
        self.assertEqual(result['additional_nominees'],[addr(20)])
        self.inv['wallets'].append(reviewed(queue.blank_wallet(addr(20))))
        self.assertEqual(self.check()['additional_nominees'],[])
        self.assertIn('outstanding_operations',self.check()['attention'])

    def test_role_changes_price_pauses_and_governance_cancellation(self):
        self.roster[14]['operations'] = [
            operation(1,'d1b9e853',11,1), operation(1,'2b8a1c5a',12,0),
            operation(1,'c373a08e',0), operation(1,'16c38b3c',0),
            operation(3,'b6935501',1), operation(2,'3a0b1c55',5*10**16,333)]
        a,b,c,d,e,f = self.check()['operations']
        self.assertEqual([x['action'] for x in (a,b,c,d,e,f)],
                         ['setKeeper','setGuardian','proposeGovernance','setPaused','setMintPaused','setMintPrice'])
        self.assertEqual((a['account'],a['enabled'],b['enabled']),(addr(11),True,False))
        self.assertEqual((c['hazard'],d['paused'],e['paused'],f['price_wei']),
                         ('unbound_cancellation',False,True,50000000000000000))

    def test_noncanonical_delegate_unknown_and_wrong_target_never_clear(self):
        opaque = dict(kind='other',source='saved',nonce=None,to=None,value_wei=None,data=None)
        self.roster[14]['operations'] = [
            opaque, operation(2,'238efcbc'),operation(1,'238efcbc',12),operation(1,'16c38b3c',2),
            operation(1,'d1b9e853',1<<160,1),operation(1,'c373a08e',1<<160),
            operation(2,'e76ecad4',0,0),operation(2,'3a0b1c55',1<<128,12),
            dict(operation(2,'c194cd1d'),value_wei=1),operation(3,'deadbeef')]
        result = self.check()
        self.assertEqual(result['attention'],['outstanding_operations'])
        self.assertTrue(all(x['action']=='manual_review' for x in result['operations']))
        self.assertEqual(result['operations'][0]['nonce_state'],'unknown')
        self.assertNotIn('deadbeef',json.dumps(result))

    def test_mismatched_comparison_config_and_snapshot(self):
        with self.assertRaises(ValueError):
            queue.template(self.cfg,self.raw+b' ',self.pin)
        with self.assertRaises(ValueError):
            queue.template(dict(self.cfg,retiring=[]),self.raw,self.pin)
        with self.assertRaises(ValueError):
            queue.template(self.cfg,b'{"a":0,"a":0}',docs.digest(b'{"a":0,"a":0}'))
        for key, bad in [('comparison_sha256','0'*64),('schema',True),('chain_id',4663),
                         ('genesis_hash',word(1)),('block',dict(number=13,hash=word(200)))]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                queue.review(self.cfg,self.raw,self.pin,dict(self.inv,**{key:bad}))

    def test_strict_bounds_and_unexpected_private_input(self):
        row = operation(1,'238efcbc')
        for field, value in [('nonce',True),('nonce',-1),('nonce',1<<256),('value_wei',False),
                             ('kind','delegate'),('data','0xfff'),('data','0x'+'ff'*4097),('signature','omitted')]:
            self.roster[14]['operations'] = [dict(row, **{field:value})]
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.check()
        self.roster[14]['operations'] = [row]*256
        self.assertEqual(len(self.check()['operations']),256)
        self.roster[11]['operations'] = [row]
        with self.assertRaises(ValueError):
            self.check()

    def test_private_cli_template_refusal_conflict_and_no_clobber(self):
        path = Path(__file__).resolve().parents[1]/'scripts/review-authority-queue.py'
        spec = importlib.util.spec_from_file_location('queue_cli',path)
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cfg, raw, inv, report = [root/n for n in ('cfg','compare','inventory','report')]
            cfg.write_bytes(docs.canonical(self.cfg))
            raw.write_bytes(self.raw)
            common = ['--config',str(cfg),'--comparison',str(raw),'--comparison-sha256',self.pin]
            def run(args):
                buf = io.StringIO()
                with contextlib.redirect_stderr(buf), contextlib.redirect_stdout(buf):
                    code = cli.main(args+common)
                self.assertNotIn(folder,buf.getvalue())
                self.assertNotIn(addr(10),buf.getvalue())
                return code
            args = ['check','--inventory',str(inv),'--output',str(report)]
            self.assertEqual(run(['template','--output',str(inv)]),0)
            self.assertEqual(run(args),1)
            self.assertFalse(report.exists())
            self.roster[14]['operations'] = [operation(1,'c373a08e',0)]
            inv.write_bytes(docs.canonical(self.inv))
            self.assertEqual(run(args),2)
            result = report.read_bytes()
            self.assertTrue(json.loads(result)['operations'][0]['clears_pending'])
            self.assertEqual(run(args),1)
            self.assertEqual(report.read_bytes(),result)
            self.assertEqual(raw.read_bytes(),self.raw)
