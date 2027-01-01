"""Reconcile one saved RC1 next_batch draft with its inner call and confirmed receipt.

Only checks supplied evidence. No RPC, signature, transaction or retry.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys

LOADER = '75afd5b0c2bd5371207e240a8a9995049a544832f83e248133983fb22e51a737'


class Hold(Exception):
    """Fixed reasons only. Do not copy arbitrary receipt fields into output."""


def need(ok):
    if not ok:
        raise ValueError('Invalid input')


def match(ok, reason):
    if not ok:
        raise Hold(reason)


def raw(path, pin, maximum):
    need(path.is_file() and not path.is_symlink())
    with path.open('rb') as f:
        data = f.read(maximum + 1)
    need(0 < len(data) <= maximum and hashlib.sha256(data).hexdigest() == pin)
    return data


def positive(text):
    need(isinstance(text, str) and re.fullmatch('[1-9][0-9]{0,77}', text) and int(text) < 2**256)
    return int(text)


def uint(text):
    need(isinstance(text, str) and re.fullmatch('0x(0|[1-9a-f][0-9a-f]{0,63})', text))
    return int(text, 16)


def word(value):
    return f'0x{value:064x}'


def review(draft, capture):
    from frontend_api import fixed_artwork as art, transactions as tx
    from zzz_ops.abi import address, keccak256

    need(set(capture) == {'schema','draft_sha256','chain_id','transaction_hash','block_hash',
                          'owner','router','rewards','royalties','receipt','router_call'})
    need(type(capture['schema']) is int and capture['schema'] == 1 and capture['chain_id'] == 4663)
    owner, router, lp, royalty = (address(capture[k]) for k in ('owner','router','rewards','royalties'))
    need(len({owner,router,lp,royalty}) == 4)
    for k in ('transaction_hash','block_hash'):
        need(re.fullmatch('0x[0-9a-f]{64}',capture[k]) and int(capture[k],16))
    need(draft['kind']=='unsigned_transaction_draft' and draft['action']=='claim'
         and type(draft['schema']) is int and draft['schema'] in (1,2)
         and draft['simulation']['succeeded'] is True and draft['simulation']['balance_overrides'] is False
         and draft['approvals_required'] is False and draft['wallet_revalidation_required'] is True)
    source = draft['provenance']
    need(source['eip1898_require_canonical'] is True and source['canonical_schema'] == 12
         and source['mint_integration_version'] == source['mint_artwork_profile'] == 3
         and source['protocol_policy_version'] == 2 and source['artwork_order_hash'] == art.ORDER_HASH)
    rows = draft['claim_operations']
    need(isinstance(rows,list) and 1 <= len(rows) <= tx.MAX_CLAIMS)
    entries, amounts = [], []
    for row in rows:
        token, asset, is_royalty = positive(row['token_id']), row['asset'], row['royalty']
        need(re.fullmatch('0x[0-9a-f]{40}',asset) and type(is_royalty) is bool
             and row['view_raw'] == row['simulated_raw'])
        entries.append(tx.Claim(token, asset, is_royalty))
        amounts.append(positive(row['view_raw']))
    need(len({(v.token_id,v.asset,v.royalty) for v in entries}) == len(entries))
    data = tx.claim_calldata(tuple(entries))
    need(draft['transaction'] == {'from':owner,'to':router,'data':data,'value':'0x0','chainId':hex(4663)})
    receipt, call = capture['receipt'], capture['router_call']
    need(receipt['transactionHash']==capture['transaction_hash'] and receipt['blockHash']==capture['block_hash'])
    height = uint(receipt['blockNumber'])
    uint(receipt['transactionIndex'])
    need(type(source['block_number']) is int and 0 <= source['block_number'] < height)
    match(receipt['status']=='0x1', 'outer_not_successful')
    match(isinstance(call,dict) and 'error' not in call and 'revertReason' not in call,
          'inner_failed_or_missing')
    match(call['type']=='CALL' and address(call['from'])==owner and address(call['to'])==router
          and call['input']==data and call['value']=='0x0', 'different_inner_operation')
    need(re.fullmatch('0x[0-9a-f]+',call['output']))
    actual = tx._claim_results(call['output'], len(entries))
    # One atomic router call. Extra claims, including callbacks, require separate review.
    claimed = '0x' + keccak256(b'Claimed(uint256,address,address,uint256)').hex()
    batch = '0x' + keccak256(b'BatchClaimed(address,uint256)').hex()
    recipient = word(int(owner,16))
    expected = [(royalty if item.royalty else lp,
                 [claimed,word(item.token_id),word(int(item.asset,16)),recipient],word(units))
                for item,units in zip(entries,actual,strict=True)]
    expected.append((router,[batch,recipient],word(len(entries))))
    observed = []
    previous = None
    need(isinstance(receipt['logs'],list) and len(receipt['logs']) <= 1024)
    for log in receipt['logs']:
        index = uint(log['logIndex'])
        need(log['removed'] is False and (previous is None or index==previous+1)
             and all(log[k]==receipt[k] for k in ('transactionHash','blockHash','blockNumber','transactionIndex')))
        previous = index
        emitter = address(log['address'])
        topics = log['topics']
        need(isinstance(topics,list) and len(topics) <= 4)
        if topics and topics[0] in (claimed,batch):
            observed.append((emitter,topics,log['data']))
    match(observed == expected, 'ledger_or_router_events_differ')
    changed = [i for i,(wanted,paid) in enumerate(zip(amounts,actual,strict=True)) if wanted != paid]
    return dict(result='amounts_changed' if changed else 'events_match', entries=len(rows),
                changed_indexes=changed, zero_indexes=[i for i,v in enumerate(actual) if v==0])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, 'Invalid arguments. See --help for the file interface.\n')


def main(argv=None):
    cli = Parser(description=__doc__,allow_abbrev=False)
    for name in ('capsule','draft','capture'):
        cli.add_argument('--'+name, type=Path, required=True)
    cli.add_argument('--capture-sha256', required=True)
    a = cli.parse_args(argv)
    try:
        loader = Path(__file__).with_name('rc_proof.py')
        raw(loader, LOADER, 65536)
        drop = runpy.run_path(str(loader))['load'](a.capsule.resolve(strict=True))
        capture = drop.decode(raw(a.capture,a.capture_sha256,2<<20),2<<20)
        draft = drop.decode(raw(a.draft,capture['draft_sha256'],1<<20),1<<20)
        result = review(draft,capture)
    except Hold as stop:
        result = dict(result=str(stop))
    except Exception:
        print('Invalid release, pin, draft or capture. Preserve original evidence.',file=sys.stderr)
        return 1
    print(json.dumps(dict(result,offline_only=True,origin_authenticated=False,finality_verified=False,
                          balances_verified=False,retry_authorized=False),sort_keys=True))
    return 0 if result['result']=='events_match' else 2


if __name__ == '__main__':
    sys.exit(main())
