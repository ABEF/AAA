"""Fresh V12 approval review, including cancelled targets and partial imports."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests_python.test_holder_preflight import FakeRPC, addr, encoded
from tests_python.test_holder_inventory_input import CLI
from zzz_ops import holder_approvals as grants
from zzz_ops import holder_preflight as inventory
from zzz_ops.errors import WorkLimit
from zzz_ops.rpc import Rpc, RpcError
from zzz_ops.work_budget import Budget, request_scope


class PairRPC(FakeRPC):
    def __init__(self, count=3, cursor=2):
        super().__init__(count)
        self.freeze()
        self.events = []
        self.set(addr(6), 'importCursor(uint256)', cursor, 0)
        self.set(addr(4), 'mintedCount()', count if cursor else 0)
        for i in range(1, count+1):
            self.set(addr(2), 'getApproved(uint256)', 0, i*100)
            self.set(addr(4), 'tokenAtOrdinal(uint256)', i*100 if i < cursor else 0, i)
            self.set(addr(4), 'mintOrdinalOf(uint256)', i if i < cursor else 0, i*100)
            if i < cursor:
                self.set(addr(4), 'ownerOf(uint256)', 10+(i-1)%3, i*100)
                self.set(addr(4), 'getApproved(uint256)', 0, i*100)

    def grant(self, nft, owner, operator, enabled):
        index = len(self.events)
        if not any(row['topics'][1:] == [encoded(owner), encoded(operator)] for row in self.events):
            self.set(addr(6-nft), 'isApprovedForAll(address,address)', 0, addr(owner), addr(operator))
        self.set(addr(nft), 'isApprovedForAll(address,address)', int(enabled), addr(owner), addr(operator))
        self.events.append(dict(address=addr(nft), blockNumber='0x63', blockHash=encoded(777),
                                transactionIndex='0x0', transactionHash=encoded(222),
                                logIndex=hex(index), removed=False, data=encoded(int(enabled)),
                                topics=[grants.TOPIC, encoded(owner), encoded(operator)]))

    def call(self, method, args):
        if method == 'eth_getLogs':
            self.calls.append((method,args))
            query, = args
            if query['address'] != [addr(2),addr(4)] or query['topics'] != [grants.TOPIC]:
                raise AssertionError('not both peers or wrong topic')
            return [r for r in self.events if int(query['fromBlock'],16) <= int(r['blockNumber'],16)
                    <= int(query['toBlock'],16)]
        return super().call(method,args)

    def history(self):
        return grants.discover(self, self.cfg, 1)


def rehash(page):
    page['sha256'] = inventory.digest({k:v for k,v in page.items() if k != 'sha256'})


class ApprovalReview(unittest.TestCase):
    def test_partial_import_independent_grants_and_per_id(self):
        rpc = PairRPC()
        rpc.grant(2, 10, 90, True)
        rpc.grant(2, 10, 90, False)
        rpc.grant(4, 12, 88, True)  # Approved before that NFT was imported.
        rpc.set(addr(2), 'getApproved(uint256)', 90, 100)
        history = rpc.history()
        page = grants.scan(rpc, rpc.cfg, history)
        report = grants.summarize([page], history)
        self.assertEqual(report['imported_nfts'], 1)
        self.assertIsNone(page['tokens'][1]['destination'])
        self.assertEqual(report['per_token'], [dict(ordinal=1,token_id='100',owner=addr(10),
                                                    collection='source',approved=addr(90))])
        self.assertEqual(report['collection_wide'], [dict(owner=addr(12),operator=addr(88),
                                                           source=False,destination=True)])
        self.assertFalse(report['history_complete_verified'])
        self.assertFalse(report['release_approved'])

    def test_cancelled_peer_only_for_abort_review(self):
        rpc = PairRPC()
        rpc.set(addr(5),'phase()',6)
        rpc.set(addr(6),'phase()',7)
        rpc.set(addr(3),'canonicalState()',4)
        history = rpc.history()
        page = grants.scan(rpc,rpc.cfg,history,aborting=True)
        self.assertTrue(grants.summarize([page],history,aborting=True)['aborting'])
        with self.assertRaises(RpcError):
            inventory.scan_page(rpc,rpc.cfg)
        with self.assertRaises(ValueError):
            inventory.summarize([page['inventory']])
        with self.assertRaises(ValueError):
            grants.summarize([page],history)
        for controller,method,wrong in [(5,'phase()',1),(6,'phase()',4),(3,'canonicalState()',2),
                                        (6,'handoffId()',99),(6,'incomingSource()',99)]:
            other = copy.deepcopy(rpc)
            other.set(addr(controller),method,wrong)
            with self.subTest(method=method), self.assertRaises(RpcError):
                grants.scan(other,other.cfg,history,aborting=True)

    def test_zero_and_header_only_are_not_full_imports(self):
        for cursor in (0,1):
            rpc = PairRPC(cursor=cursor)
            result = grants.scan(rpc,rpc.cfg,rpc.history())
            self.assertTrue(all(r['destination'] is None for r in result['tokens']))
            rpc.set(addr(6),'phase()',2)
            with self.assertRaises(ValueError):
                grants.scan(rpc,rpc.cfg,rpc.history())

    def test_destination_identity_and_read_failures(self):
        for method,value,args in [('mintedCount()',1,()), ('ownerOf(uint256)',11,(100,)),
                                  ('getApproved(uint256)',2**160,(100,)),
                                  ('tokenAtOrdinal(uint256)',200,(2,)),
                                  ('mintOrdinalOf(uint256)',2,(100,))]:
            rpc = PairRPC()
            rpc.set(addr(4),method,value,*args)
            with self.subTest(method=method), self.assertRaises(ValueError):
                grants.scan(rpc,rpc.cfg,rpc.history())

    def test_history_drift_and_conflicting_approvals(self):
        rpc = PairRPC()
        rpc.grant(4,10,99,True)
        rpc.grant(2,10,99,False)
        hist = rpc.history()
        for change in (dict(removed=True),dict(address=addr(70)),dict(data=encoded(2)),
                       dict(blockHash=encoded(1)),dict(logIndex='0x0'),dict(blockNumber='0x65'),
                       dict(topics=[encoded(9),encoded(10),encoded(99)]),
                       dict(topics=[grants.TOPIC,encoded(10),encoded(2**160+99)])):
            bad = copy.deepcopy(hist)
            bad['events'][1].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                grants.scan(rpc,rpc.cfg,bad)
        for field in ('block_hash','destination','chain_id'):
            with self.assertRaises(ValueError):
                grants.scan(rpc,rpc.cfg,{**hist,field:None})
        rpc.set(addr(4),'isApprovedForAll(address,address)',0,addr(10),addr(99))
        with self.assertRaises(ValueError):
            grants.scan(rpc,rpc.cfg,hist)

    def test_paged_operator_sets_and_duplicate_token_review(self):
        rpc=PairRPC(7)
        for i in range(27):
            rpc.grant(2,10,100+i,True)
        rpc.set(addr(2),'getApproved(uint256)',66,100)
        h=rpc.history()
        a,b=[grants.scan(rpc,rpc.cfg,h,part=i) for i in (1,2)]
        result=grants.summarize([b,a],h)
        self.assertEqual([len(a['operators']),len(b['operators']),len(result['collection_wide']),
                          len(result['per_token'])],[25,2,27,1])
        for batch in ([a],[b],[a,a],[a,b,b]):
            with self.assertRaises(ValueError):
                grants.summarize(batch,h)
        b['tokens'][0]['source']=addr(77)
        rehash(b)
        with self.assertRaises(ValueError):
            grants.summarize([a,b],h)

    def test_maximum_page_and_complete_1000(self):
        rpc = PairRPC(1000,1001)
        rpc.set(addr(6),'phase()',2)
        for i in range(25):
            rpc.grant(4,10,100+i,True)
        hist=rpc.history()
        pages=[]
        for first in range(1,1001,grants.PAGE):
            count=len(rpc.calls)
            pages.append(grants.scan(rpc,rpc.cfg,hist,first=first))
            self.assertLessEqual(len(rpc.calls)-count,256)
        self.assertEqual(len(pages),67)
        total=grants.summarize(pages[::-1],hist)
        self.assertEqual(total['inventory']['inventoried_nfts'],1000)
        self.assertEqual(total['imported_nfts'],1000)
        self.assertEqual(len(total['collection_wide']),25)
        self.assertEqual(grants.summarize(pages[:-1],hist)['inventory']['missing_ordinals'],
                         list(range(991,1001)))

    def test_canonical_recheck_and_request_budget(self):
        rpc=PairRPC()
        hist=rpc.history()
        with request_scope(Budget(seconds=60,calls=20,posts=10)), self.assertRaises(WorkLimit):
            grants.scan(rpc,rpc.cfg,hist)
        original=rpc.call
        def moved(method,args):
            if method=='eth_call' and args[0]['data'].startswith('0x081812fc'):
                rpc.header['hash']=encoded(998)
            return original(method,args)
        with patch.object(rpc,'call',side_effect=moved), self.assertRaises(ValueError):
            grants.scan(rpc,rpc.cfg,hist)

    def test_long_history_requires_contiguous_segments_at_one_anchor(self):
        rpc = PairRPC()
        rpc.grant(4, 10, 112, True)
        a = grants.discover(rpc, rpc.cfg, 1, last_block=98)
        b = grants.discover(rpc, rpc.cfg, 99, last_block=100)
        self.assertEqual(grants.join([a, b], rpc.cfg, 1), rpc.history())
        with self.assertRaises(ValueError):
            grants.scan(rpc, rpc.cfg, b)
        moved = grants.discover(rpc, rpc.cfg, 100, last_block=100)
        for pieces in ([a], [b], [b, a], [a, a, b], [a, moved], [a, dict(b, events=[])]):
            with self.assertRaises(ValueError):
                grants.join(pieces, rpc.cfg, 1)
        with self.assertRaises(ValueError):
            grants.discover(rpc, dict(rpc.cfg, block_number=500000), 0)

    def test_distinct_owners_through_read_only_rpc_envelopes(self):
        state = PairRPC(1000, 1001)
        state.set(addr(6), 'phase()', 2)
        for i in range(1, 1001):
            owner = 10000 + i
            state.codes[addr(owner)] = '0x'
            for nft in (2, 4):
                state.set(addr(nft), 'ownerOf(uint256)', owner, i*100)
            state.grant(2 if i % 2 else 4, owner, 9000, True)
        for i in range(10):
            state.grant(4, 10001, 9100+i, True)

        def transport(_url, raw):
            req = json.loads(raw)
            result = state.call(req['method'], req['params'])
            if req['method'] == 'eth_chainId':
                result = hex(result)
            return json.dumps(dict(jsonrpc='2.0', id=req['id'], result=result)).encode()

        # Exercise Rpc's envelope and chain verification without opening a socket.
        rpc = Rpc(['https://offline.invalid'], state.chain, retries=2)
        with patch.object(rpc, '_read_http', new=transport):
            history = grants.discover(rpc, state.cfg, 1)
            pages = [grants.scan(rpc, state.cfg, history, first=i) for i in range(1, 1001, 15)]
        result = grants.summarize(pages, history)
        self.assertEqual(len(pages[0]['inventory']['owners']), 15)
        self.assertEqual(len(pages[0]['operators']), 25)
        self.assertTrue(result['inventory']['complete'])
        self.assertEqual(result['owner_operator_pairs_checked'], 1010)
        self.assertEqual(len(result['collection_wide']), 1010)
        self.assertEqual(sum(r['source'] for r in result['collection_wide']), 500)
        self.assertLess(sum(len(json.dumps(p, indent=2))+1 for p in pages), 16*1024*1024)
        for record in (history, result):
            self.assertLess(len(json.dumps(record, indent=2))+1, 2*1024*1024)

    def test_approval_cli_separates_inputs_and_preserves_prior_results(self):
        rpc=PairRPC()
        rpc.grant(4,10,15,True)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            cfg,h,page,review=[root/n for n in ('cfg','h','page','review')]
            cfg.write_text(json.dumps(rpc.cfg))
            def execute(*args):
                with patch.object(CLI.sys,'argv',['inventory',*map(str,args)]), \
                        patch.object(CLI,'Rpc',return_value=rpc), \
                        patch.dict(os.environ,POPL_READ_RPC_URL='test-only'), \
                        contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                    return CLI.main()
            self.assertEqual(execute('approval-history','--config',cfg,'--first-block',1,'--output',h),0)
            for start, end in [(1, 98), (99, 100)]:
                self.assertEqual(execute('approval-history','--config',cfg,'--first-block',start,
                                         '--last-block',end,'--output',root/str(start)),0)
            self.assertEqual(execute('approval-join','--config',cfg,'--first-block',1,root/'1',root/'99',
                                     '--output',root/'joined'),0)
            self.assertEqual(json.loads(h.read_bytes()),json.loads((root/'joined').read_bytes()))
            self.assertEqual(execute('approvals','--config',cfg,'--history',h,'--output',page),0)
            self.assertEqual(execute('approval-summary','--history',h,page,'--output',review),2)
            raw=review.read_bytes()
            self.assertEqual(execute('approval-summary','--history',h,page,'--output',review),1)
            self.assertEqual(review.read_bytes(),raw)
            self.assertEqual(execute('summarize',page,'--output',root/'wrong'),1)
            self.assertFalse((root/'wrong').exists())
