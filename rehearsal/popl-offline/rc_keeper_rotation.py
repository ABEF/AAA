"""Compare two private RC1 rotation captures. No RPC, signature or restart.

Narrow case: one old Vault rebalance or harvest, one revoke and one
replacement grant in distinct transactions, inclusive zero-tip fees, and
a never-used replacement key before its first maintenance action. The old
transaction must precede the grant for this review. A later receipt can
still charge gas and a public harvest can succeed. Reconcile it manually.
Check the original fee review and any tighter limits independently. The
projection checks the RC1 maintenance gas range of 21,000 to 24,000,000.

Each input is a strict, independently retained JSON projection. Numbers are
unsigned JSON integers in base units, addresses and chain hashes lowercase
0x hex, SHA-256 lowercase unprefixed. All heights, indexes, seconds, wei,
nonce and gas are literal readings. The object has exactly these keys.

schema 1, chain_id 4663, source_sha256 (independent source record),
fence_sha256 (separately reviewed stop and fencing record), confirmations,
access, vault, old, new, head [number,hash], pending and inclusion,
revocation and grant, old_status and new_status, buckets.
pending [hash,nonce,calldata,gas_limit,max_fee_per_gas] from original journal.
inclusion [number,block_hash,tx_index,tx_hash,from,to,nonce,calldata,gas_limit,
max_fee_per_gas,priority_fee,value,status,gas_used,base_fee,effective_price,
l1_fee,block_timestamp]. For confirmed type 2 transactions only.
revocation and grant [number,block_hash,tx_index,tx_hash,emitter,account,enabled]
from confirmed KeeperChanged events. Each status [keepers,keeperAuthorized,
latest_nonce,pending_nonce] uses booleans for the first two values.
buckets is the complete sorted list of [id,observation_identity,first,last,
side,ready]. Use the bytes32 hex identity and boolean readiness at the head.

Verify actual configuration, raw transactions, logs, identities, freshness,
complete grants and buckets, canonical inclusion, both source origins, old
host fencing and subsequent clean initialization independently. A match
never licenses submission or certifies that a supplied projection is true.
"""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

LOADER = '75afd5b0c2bd5371207e240a8a9995049a544832f83e248133983fb22e51a737'


class Hold(Exception):
    """Fixed reason codes only."""


def need(ok):
    if not ok:
        raise ValueError('invalid input')


def require(ok, code):
    if not ok:
        raise Hold(code)


def uint(n):
    need(type(n) is int and 0 <= n < 1<<256)
    return n


def data(h, size=32):
    need(isinstance(h,str) and re.fullmatch('0x[0-9a-f]{'+str(size*2)+'}',h) and int(h,16))
    return h


def digest(s):
    need(isinstance(s,str) and re.fullmatch('[a-f0-9]{64}',s) and int(s,16))
    return s


def vector(row, n):
    need(type(row) is list and len(row)==n)
    return row


def compare(first, second, fence):
    from zzz_ops.abi import calldata
    fields = set('schema chain_id source_sha256 fence_sha256 confirmations access vault old new head '
                  'pending inclusion revocation grant old_status new_status buckets'.split())
    need(set(first)==set(second)==fields)
    require(digest(first['source_sha256']) != digest(second['source_sha256']), 'same_source')
    require(digest(first['fence_sha256'])==digest(fence), 'fence_record_changed')
    require(fence not in (first['source_sha256'],second['source_sha256']), 'fence_is_source')
    for key in sorted(fields-{'source_sha256'}):
        require(json.dumps(first[key],allow_nan=False)==json.dumps(second[key],allow_nan=False),
                'different_'+key)
    need(uint(first['schema'])==1 and uint(first['chain_id'])==4663)
    access, vault, old, new = (data(first[key],20) for key in ('access','vault','old','new'))
    need(len({access,vault,old,new})==4)
    head, head_hash = vector(first['head'],2)
    uint(head)
    anchors = {head:data(head_hash)}
    depth = uint(first['confirmations'])
    require(depth>=12,'insufficient_depth_policy')
    txs = set()
    order = set()

    def included(row):
        number, block, index, tx = row[:4]
        key = uint(number), uint(index)
        require(key not in order and data(tx) not in txs,'duplicate_transaction')
        require(number > 0 and number+depth-1<=head,'unconfirmed')
        require(anchors.setdefault(number,data(block))==block and
                len(set(anchors.values()))==len(anchors), 'inconsistent_header')
        order.add(key)
        txs.add(tx)
        return key

    def change(row, who, authorized):
        need(vector(row,7)[4:6]==[access,who] and row[6] is authorized)
        return included(row)

    revoke = change(first['revocation'], old, False)
    grant = change(first['grant'], new, True)
    require(revoke < grant,'overlapping_grants')
    row = vector(first['inclusion'],18)
    pos = included(row)
    require(txs.isdisjoint(anchors.values()), 'transaction_header_alias')
    require(pos < grant, 'old_transaction_after_grant')
    require(row[4]==old and row[5]==vault,'foreign_sender_or_target')
    nonce, call, gas, cap, tip, value, ok, used, base, price, l1, stamp = row[6:]
    for n in (nonce,gas,cap,tip,value,ok,used,base,price,l1,stamp):
        uint(n)
    need(ok in (0,1) and stamp > 0 and nonce < (1<<64)-1)
    require(tip==value==l1==0 and 0 < used <= gas and 0 < base == price <= cap,
            'fee_or_value_mismatch')
    require(21000 <= gas <= 24_000_000 and gas*cap < 1<<256, 'outside_reviewed_gas_bounds')
    require(json.dumps(vector(first['pending'],5))==json.dumps([row[3],nonce,call,gas,cap]),
            'pending_mismatch')
    need(isinstance(call,str) and len(call) in (138,202) and re.fullmatch('0x[0-9a-f]+',call))
    words = [int(call[i:i+64],16) for i in range(10,len(call),64)]
    rebalance = len(words)==3
    if rebalance:
        need(words[1] < 1<<128)
        require(not ok or words[1] > 0, 'zero_minimum_success')
    expected = calldata('rebalance(uint256,uint128,uint256)' if rebalance else
                        'collectFees(uint256,uint256)',*words)
    need(expected == call)
    require(not ok or stamp <= words[-1] <= stamp+600, 'invalid_success_deadline')
    require(not (rebalance and ok and revoke < pos), 'protected_success_after_revoke')
    for label, active, expected in [('old',False,nonce+1),('new',True,0)]:
        mapping, permission, latest, pending = vector(first[label+'_status'],4)
        require(mapping is active and permission is active,label+'_role')
        require(uint(latest)==uint(pending)==expected,label+'_nonce')
    rows = first['buckets']
    need(type(rows) is list and 1 <= len(rows) <= 4)
    prior = 0
    for item in rows:
        number, identity, start, end, side, ready = vector(item,6)
        need(uint(number)>prior)
        prior = number
        require(identity=='0x'+'0'*64 and uint(start)==uint(end)==uint(side)==0 and ready is False,
                'prior_observation')
    require(words[0] in {r[0] for r in rows}, 'missing_bucket')
    return dict(result='projections_match', old_cost_wei=used*base,
                old_spend_day=datetime.fromtimestamp(stamp,timezone.utc).date().isoformat(),
                inclusion_before_revoke=pos<revoke, success=bool(ok),
                action='rebalance' if rebalance else 'harvest')


class Parser(ArgumentParser):
    def error(self, message):
        self.exit(1,'Invalid arguments. See --help.\n')


def main():
    parser = Parser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--capsule',type=Path,required=True)
    for name in ('first','second'):
        parser.add_argument('--'+name,type=Path,required=True)
        parser.add_argument('--'+name+'-sha256',required=True)
    parser.add_argument('--fence-sha256',required=True)
    args = parser.parse_args()
    try:
        loader = Path(__file__).with_name('rc_proof.py')
        need(sha256(loader.read_bytes()).hexdigest()==LOADER)
        mod = runpy.run_path(str(loader))
        drop = mod['load'](args.capsule.resolve(strict=True))
        def capture(path, pin):
            raw = mod['read'](path,1<<20)
            need(sha256(raw).hexdigest()==digest(pin))
            return drop.decode(raw,1<<20)
        result = compare(capture(args.first,args.first_sha256),capture(args.second,args.second_sha256),
                         args.fence_sha256)
    except Hold as hold:
        result = dict(result=str(hold))
    except Exception:
        print('Invalid release, input or pin. Preserve original evidence.',file=sys.stderr)
        return 1
    print(json.dumps(dict(result,offline_only=True,fencing_verified=False,
                          origins_verified=False,restart_authorized=False),sort_keys=True))
    return 0 if result['result']=='projections_match' else 2


if __name__ == '__main__':
    sys.exit(main())
