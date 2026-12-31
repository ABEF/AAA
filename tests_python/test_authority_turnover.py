"""Paired authority review with independent event encodings and pinned getter replies."""
import contextlib
from copy import deepcopy
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from zzz_ops import authority_turnover as audit
from zzz_ops.abi import calldata, keccak256
from zzz_ops.errors import WorkLimit
from zzz_ops.work_budget import Budget, request_scope


def addr(i):
    return f'0x{i:040x}'


def word(i):
    return f'0x{i:064x}'


def digest(b):
    return '0x'+keccak256(b).hex()


def encode(*values):
    return '0x'+''.join(word(v)[2:] for v in values)


def event(target, signature, topics, data):
    return dict(address=addr(target), topics=[digest(signature.encode())]+[word(v) for v in topics],
                data=encode(*data), removed=False)


def nominee(who):
    return event(1, 'GovernanceProposed(address,address)', [10, who], [])


def payout(who, revision):
    return event(2, 'MintRecipientProposed(address,address,uint64,bytes32)', [13, who], [revision, 147])


def changed(role, who, grant):
    return event(1, role+'Changed(address,bool)', [who], [grant])


def settings():
    return dict(schema=1, chain_id=31337, genesis_hash=word(900), minimum_confirmations=3,
                before=dict(number=10, hash=word(910)), after=dict(number=13, hash=word(913)),
                contracts={name:dict(address=addr(i),runtime_hash=digest(bytes([i])))
                           for i,name in enumerate(('access','policy','nft'),1)},
                previous=dict(keepers=[addr(11)],guardians=[addr(12)]),retiring=[addr(10),addr(11)],
                intended=dict(keepers=[addr(16)], guardians=[addr(12)], governance=addr(14),
                              recipient=addr(13), mint_price_wei=50000000000000000, sale_revision=1,
                              paused=False, mint_paused=True))


class Chain:
    def __init__(self):
        self.rows, self.receipts, self.calls, self.answers = [], {}, [], {}
        self.head = 16
        self.header_reads = 0
        self.changed_chain = False
        for height in (10,13):
            for target, pairs in {
                1: {'GOVERNANCE_VERSION':2,'isSealed':1,'bootstrap':0,'protocolPolicy':2,
                    'governance':10 if height == 10 else 14,'pendingGovernance':0,'paused':0,
                    'canonicalState':0, 'preparationActive':0,'lpExitStarted':0},
                2: {'access':1,'PROTOCOL_POLICY_VERSION':2},
                3: {'access':1,'MINT_ARTWORK_PROFILE':3,'mintPaused':1},
            }.items():
                for getter,value in pairs.items():
                    self.put(height,target,getter+'()',value)
            self.put(height,1,'module(bytes32)',3,digest(b'ZZZNFT'))
            self.put(height,2,'salePolicy()', (50000000000000000,13,0,1))
            for who in range(10,22):
                self.put(height,1,'keepers(address)',int(who == (11 if height == 10 else 16)),addr(who))
                self.put(height,1,'guardians(address)',int(who == 12),addr(who))
        self.tx(11, changed('Keeper',11,0), changed('Keeper',16,1))
        self.tx(12, nominee(14))
        self.tx(13, event(1,'GovernanceAccepted(address,address)',[10,14],[]))

    def put(self, height, target, signature, value, *args):
        data = encode(*value) if isinstance(value, tuple) else encode(value)
        self.answers[(addr(target),calldata(signature,*args),word(900+height))] = data

    def tx(self, height, *logs):
        tx = word(height+300)
        receipt = self.receipts.setdefault(tx, dict(status='0x1',blockNumber=hex(height),blockHash=word(900+height),
                                                 transactionHash=tx,transactionIndex='0x0',logs=[]))
        for log in logs:
            row = dict(log, logIndex=hex(len(receipt['logs'])),
                       **{k:receipt[k] for k in ('blockNumber','blockHash','transactionHash','transactionIndex')})
            receipt['logs'].append(deepcopy(row))
            self.rows.append(row)
        self.rows.sort(key=lambda r:(int(r['blockNumber'],16),int(r['logIndex'],16)))

    def call(self, method, params):
        self.calls.append(method)
        if method == 'eth_chainId':
            return 31337
        if method == 'eth_getBlockByNumber':
            i = self.head if params[0] == 'latest' else int(params[0],16)
            if i == 10:
                self.header_reads += 1
            changed = self.changed_chain and i == 10 and self.header_reads > 1
            return dict(number=hex(i),hash=word(0x55 if changed else i+900),timestamp=hex(i+3000),
                        transactions=[word(i+300)])
        if method == 'eth_getLogs':
            query, = params
            assert query['address'] == [addr(1),addr(2),addr(3)]
            assert set(query['topics'][0]) == set(audit.TOPICS)
            return [deepcopy(r) for r in self.rows if
                    int(query['fromBlock'],16) <= int(r['blockNumber'],16) <= int(query['toBlock'],16)]
        if method == 'eth_getTransactionReceipt':
            return deepcopy(self.receipts[params[0]])
        assert method in ('eth_call','eth_getCode')
        target, block = params
        assert block['requireCanonical'] is True and block['blockHash'] in (word(910),word(913))
        if method == 'eth_getCode':
            return '0x'+target[-2:]
        return self.answers[target['to'],target['data'],block['blockHash']]


class Turnover(unittest.TestCase):
    def compare(self, chain, cfg=None):
        cfg = cfg or settings()
        witness = audit.inspect(chain,cfg)
        return audit.inspect(deepcopy(chain),cfg,witness)

    def test_paired_success(self):
        c = Chain()
        result = self.compare(c)
        self.assertEqual(result['attention'],[])
        self.assertFalse(result['release_approved'])
        self.assertFalse(result['history_complete_verified'])
        self.assertEqual(len(result['changes']),4)
        self.assertEqual(result['after']['governance'],addr(14))
        self.assertEqual(result['checked_accounts'],[addr(i) for i in (10,11,12,13,14,16)])
        self.assertEqual(c.calls.count('eth_getLogs'),1)

    def test_roles_retained_and_unexpected(self):
        c = Chain()
        c.tx(11,changed('Guardian',10,1),changed('Guardian',11,1))
        for who in (10,11):
            c.put(13,1,'guardians(address)',1,addr(who))
        result = self.compare(c)
        self.assertEqual(result['attention'],['outgoing_governor_retains_guardians','retiring_guardians',
                                              'unexpected_guardians'])
        self.assertEqual(result['after']['guardians'],[addr(10),addr(11),addr(12)])

    def test_renomination_and_acceptance_race(self):
        c = Chain()
        c.tx(12, nominee(0), nominee(14), payout(15,2), payout(0,3), payout(15,4))
        c.tx(13, event(2,'MintRecipientAccepted(address,address,uint64)',[13,15],[5]),
             event(2,'MintRecipientProposed(address,address,uint64,bytes32)',[15,0],[6,44]))
        c.put(13,2,'salePolicy()',(50000000000000000,15,0,6))
        result = self.compare(c)
        self.assertEqual(set(result['attention']),{'governance_renominated','recipient_renominated',
            'governance_cancellation_check_queue','recipient_cancellation_check_queue',
            'recipient_nomination_at_handover','unexpected_recipient','unexpected_sale_revision'})
        self.assertEqual(result['changes'][3]['displaced'],addr(14))

    def test_price_and_both_pauses_with_pending_recipient(self):
        c = Chain()
        c.tx(13,event(2,'MintPriceConfigured(uint128,uint128,uint64,bytes32)',[],[50000000000000000,3,2,123]),
             event(3,'MintPauseChanged(bool)',[],[0]),event(1,'PauseChanged(bool)',[],[1]), payout(15,3))
        c.put(13,2,'salePolicy()',(3,13,15,3))
        c.put(13,3,'mintPaused()',0)
        c.put(13,1,'paused()',1)
        self.assertEqual(set(self.compare(c)['attention']),{'pending_recipient','unexpected_sale_revision',
            'unexpected_mint_price_wei','unexpected_mint_paused','unexpected_paused'})

    def test_unknown_prior_grant_or_live_drift(self):
        for height, args in [(10,(1,'keepers(address)',1,addr(10))), (13,(1,'guardians(address)',1,addr(11))),
                             (13,(1,'governance()',10)), (13,(2,'salePolicy()',(50000000000000000,13,15,2))),
                             (10,(2,'access()',9)), (13,(1,'bootstrap()',11)), (13,(3,'MINT_ARTWORK_PROFILE()',2))]:
            c=Chain()
            c.put(height,*args)
            with self.subTest(field=args[1]),self.assertRaises(ValueError):
                self.compare(c)

    def test_event_omission_in_scan_or_receipt(self):
        c = Chain()
        witness = audit.inspect(c,settings())
        for edit in ('scan','receipt','slot','revert','extra','anchor'):
            reader = Chain()
            tx = reader.receipts[word(311)]
            if edit=='scan': reader.rows.pop()
            if edit=='receipt': tx['logs'].pop()
            if edit=='slot': tx['transactionIndex']='0x1'
            if edit=='revert': tx['status']='0x0'
            if edit=='extra': tx['logs'].append(deepcopy(tx['logs'][0]))
            if edit=='anchor': reader.changed_chain=True
            with self.subTest(edit=edit),self.assertRaises(ValueError):
                audit.inspect(reader,settings(),witness)

    def test_wrong_nomination_revision_emitter_or_words(self):
        for row in (payout(15,3),payout(2**160,2),changed('Guardian',10,2),
                    event(3,'PauseChanged(bool)',[],[1]),event(2,'MintRecipientAccepted(address,address,uint64)',[13,15],[2]),
                    event(2,'MintRecipientProposed(address,address,uint64,bytes32)',[13,15],[2,0]),
                    event(1,'GovernanceAccepted(address,address)',[14,10],[])):
            c=Chain()
            c.tx(13,row)
            with self.subTest(topic=row['topics'][0]),self.assertRaises(ValueError):
                self.compare(c)

    def test_anchor_profile_and_budget(self):
        c = Chain()
        witness = audit.inspect(c,settings())
        cfg = settings()
        cfg['contracts']['nft']['runtime_hash'] = word(4)
        with self.assertRaises(ValueError):
            self.compare(c,cfg)
        with self.assertRaises(ValueError):
            audit.inspect(c,dict(settings(),retiring=[]),witness)
        with self.assertRaises(ValueError):
            audit.inspect(c,dict(settings(),minimum_confirmations=True))
        with self.assertRaises(ValueError):
            audit.inspect(c,dict(settings(),retiring=[addr(11)]*2))
        with request_scope(Budget(seconds=60,calls=24,posts=128)),self.assertRaises(WorkLimit):
            audit.inspect(c,settings(),witness)

    def test_new_nominee_cleared_even_if_endpoints_look_clean(self):
        c = Chain()
        c.tx(12, nominee(19), nominee(0), nominee(14))
        report = self.compare(c)
        self.assertIn('governance_cancellation_check_queue', report['attention'])
        self.assertIn('governance_proposal_replaced', report['attention'])
        self.assertEqual(report['changes'][4]['displaced'], addr(19))
        self.assertEqual(report['after']['pending_governance'], addr(0))

    def test_missing_coverage_always_requires_review(self):
        cfg = settings()
        c = Chain()
        c.rows.clear()
        c.put(13,1,'governance()',10)
        c.put(13,1,'keepers(address)',1,addr(11))
        c.put(13,1,'keepers(address)',0,addr(16))
        cfg['intended'].update(governance=addr(10),keepers=[addr(11)])
        cfg['retiring'] = []
        self.assertEqual(self.compare(c,cfg)['attention'],['no_change_receipts'])

    def test_temporary_permissions_between_identical_rosters(self):
        chain = Chain()
        chain.tx(12,changed('Keeper',18,1),changed('Guardian',12,0))
        chain.tx(13,changed('Keeper',18,0),changed('Guardian',12,1))
        report = self.compare(chain)
        self.assertEqual(report['attention'],['guardian_grant_reversed','keeper_grant_reversed'])
        self.assertIn(addr(18),report['checked_accounts'])
        self.assertNotIn(addr(18),report['before']['keepers']+report['after']['keepers'])
        self.assertEqual(report['before']['guardians'],report['after']['guardians'])

    def test_independent_grants_are_not_reversals(self):
        chain = Chain()
        chain.tx(12,changed('Guardian',11,0),changed('Keeper',16,1))
        chain.tx(13,changed('Guardian',16,0))
        self.assertEqual(self.compare(chain)['attention'],[])

    def test_cli_writes_new_private_files_only(self):
        script=Path(__file__).resolve().parents[1]/'scripts/review-authority-turnover.py'
        spec=importlib.util.spec_from_file_location('cli',script)
        cli=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,POPL_READ_RPC_URL='private-sentinel'), \
             patch.object(cli,'Rpc',side_effect=lambda *a,**k:Chain()), \
             contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(io.StringIO()):
            root=Path(tmp)
            cfg, logs, output = (root/name for name in ('settings','logs','output'))
            plan=settings()
            plan['intended']['recipient']=addr(15)
            cfg.write_text(json.dumps(plan))
            self.assertEqual(cli.main(['capture','--config',str(cfg),'--output',str(logs)]),0)
            args=['compare','--config',str(cfg),'--witness',str(logs),'--output',str(output)]
            self.assertEqual(cli.main(args),2)
            saved=output.read_bytes()
            self.assertEqual(json.loads(saved)['attention'],['unexpected_recipient'])
            self.assertEqual(cli.main(args),1)
            with self.assertRaises(FileExistsError):
                cli.save(output,b'replacement')
            self.assertEqual(set(root.iterdir()),{cfg,logs,output})
            self.assertEqual(output.read_bytes(),saved)
            self.assertNotIn('private-sentinel',err.getvalue())
