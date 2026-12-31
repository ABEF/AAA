"""Read-only V12 check for one direct refreshMetadataRange receipt, independent of keeper state."""
import argparse
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
LIMIT = 50
SIGNATURE = 'refreshMetadataRange(uint256,uint256)'


class Refused(ValueError):
    pass


def check(ok, code):
    if not ok:
        raise Refused(code)


def verify(config, txid, sender, first, last, *, rpc=None, clock=time.time):
    """Call only after admitting the exact assembly. No intent creation, adoption or retry."""
    from frontend_api.fixed_artwork import verify_id
    from frontend_api.service import Projection
    from keeper.monitor import rpc_hash, rpc_quantity
    from zzz_ops.abi import address, calldata, keccak256
    from zzz_ops.work_budget import request_scope

    check(type(first) is int and type(last) is int and 1 <= first <= last <= 1000 and last-first < LIMIT,
          'ordinal_range')
    check(rpc_hash(txid, 'transaction') == txid, 'transaction_hash')
    sender = address(sender)
    event = '0x'+keccak256(b'MetadataUpdate(uint256)').hex()
    with request_scope():
        p = Projection(config, rpc=rpc, clock=clock)
        check((p.chain, p.mint_integration_version, p.accounting_version, p.custody_version) ==
              (4663,3,7,5) and p.max_age <= 120, 'profile')
        header, _, _ = p._snapshot()
        call = p.rpc.call
        nft = p.contracts['nft'].address
        tx = call('eth_getTransactionByHash',[txid])
        rec = call('eth_getTransactionReceipt',[txid])
        check(type(tx) is dict and type(rec) is dict, 'receipt_unavailable')
        check(tx['hash'] == rec['transactionHash'] == txid and tx['from'] == rec['from'] == sender and
              tx['to'] == rec['to'] == nft and rpc_quantity(tx['chainId'],'chain') == p.chain and
              rpc_quantity(tx['value'],'value') == 0 and rpc_quantity(rec['status'],'status') == 1 and
              tx['input'] == calldata(SIGNATURE,first,last), 'direct_refresh')
        h = rpc_quantity(rec['blockNumber'],'height')
        digest = rpc_hash(rec['blockHash'],'block')
        index = rpc_quantity(rec['transactionIndex'],'transaction index')
        check(p.start <= h <= header['number'] and (h != header['number'] or digest == header['hash']) and
              all(tx[k] == rec[k] for k in ('blockNumber','blockHash','transactionIndex')), 'receipt_anchor')

        def canonical():
            block = call('eth_getBlockByNumber',[hex(h),False])
            check(type(block) is dict and block['number'] == hex(h) and block['hash'] == digest and
                  type(block['transactions']) is list and index < len(block['transactions']) and
                  block['transactions'][index] == txid, 'block_membership')

        canonical()
        tag = dict(blockHash=digest,requireCanonical=True)
        check(call('eth_getCode',[sender,tag]) == '0x', 'direct_wallet_only')
        # Validate both the receipt and a separately filtered block result. Ignore unrelated
        # system logs. V12 emits one non-indexed, 32-byte token ID per mint ordinal.
        filtered = call('eth_getLogs',[dict(blockHash=digest,address=nft,topics=[event])])
        check(type(filtered) is list and type(rec['logs']) is list, 'log_capture')

        def records(items):
            result = []
            previous = -1
            for log in items:
                pos = rpc_quantity(log['logIndex'],'log index')
                check(log['transactionHash'] == txid and log['removed'] is False and
                      all(log[k] == rec[k] for k in ('blockNumber','blockHash','transactionIndex')) and
                      log['address'] == nft and log['topics'] == [event] and pos > previous, 'event_identity')
                token = int(rpc_hash(log['data'],'token word'),16)
                result.append((pos, token))
                previous = pos
            check(len(result) == last-first+1 and len({n for _,n in result}) == len(result), 'event_inventory')
            return result

        rows = records(l for l in rec['logs'] if l['address'] == nft)
        check(rows == records(l for l in filtered if l['transactionHash'] == txid), 'event_sources')
        lifecycle = p._verify_deployment(tag,allow_locked=True)
        minted = p._uint('nft','mintedCount()',block=tag)
        check(last <= minted <= 1000 and p._uint('nft','MAX_METADATA_REFRESH_BATCH()',block=tag)==LIMIT,
              'inventory_limits')
        for ordinal, (_,token) in enumerate(rows,first):
            verify_id(lifecycle,token,ordinal,minted)
            check(p._uint('nft','tokenAtOrdinal(uint256)',ordinal,block=tag) == token and
                  p._uint('nft','mintOrdinalOf(uint256)',token,block=tag) == ordinal, 'mint_mapping')
        canonical()
        p._finish(header)
        return dict(schema=1,kind='direct_refresh_receipt',transaction=txid,block=h,block_hash=digest,
                    read_config_sha256=p.identity,confirmed_anchor=header,first=first,last=last,
                    token_ids=[str(token) for _,token in rows],marketplace_verified=False,
                    ready_for_submission=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('capsule','read-config'):
        parser.add_argument('--'+name,required=True,type=Path)
    for name in ('sender','tx'):
        parser.add_argument('--'+name,required=True)
    for name in ('first','last'):
        parser.add_argument('--'+name,required=True,type=int)
    args = parser.parse_args()
    try:
        sys.path.insert(0,str(HERE.parent/'popl-integration'))
        import bundle
        version = bundle.admit(args.capsule)
        from zzz_ops.operator_review import load
        result = verify(load(args.read_config),args.tx,args.sender,args.first,args.last)
        bundle.sources(args.capsule)
        print(json.dumps(dict(result,manifest_sha256=version['release']),sort_keys=True))
    except Exception as exc:
        # Never reproduce private endpoints, config data or provider messages.
        print(json.dumps(dict(verified=False,reason=str(exc) if isinstance(exc,Refused) else 'incomplete_review')),
              file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
