"""Compare V12's actual getter bytecode across the royalty opening, by eth_call only."""
import argparse
import gzip
import json
import os
import tempfile

import verify_royalty_helper as lab
from zzz_ops.deployment_plan import FIXED_ARTWORK_BUILD_PROFILE, trusted_build


def ledger():
    pin = trusted_build(FIXED_ARTWORK_BUILD_PROFILE)
    path = lab.ROOT / pin['directory'] / 'compiler-output.json.gz'
    data = path.read_bytes()
    lab.require(lab.sha(data) == pin['files'][path.name], 'V12 compiler output')
    output = json.loads(gzip.decompress(data))
    contract = output['contracts']['src/ZZZRoyaltyRewards.sol']['ZZZRoyaltyRewards']
    slots = {r['label']: (int(r['slot']), r['offset']) for r in contract['storageLayout']['storage']}
    for field, expected in dict(mintEnd=(12,1), openingFinalized=(12,17), openingCount=(14,0),
                                openingWeight=(15,0), assetStatus=(16,0), assets=(18,0),
                                totalWeight=(21,0), activationCount=(26,0)).items():
        lab.require(slots[field] == expected, 'V12 storage layout')
    # Only caller-independent reads. None of these selectors uses an immutable.
    return bytes.fromhex(contract['evm']['deployedBytecode']['object'])


def compare(node, anchor, context, end, finalized):
    # Three admitted currencies. The middle currency lags the opening cohort.
    assets = lab.CURRENCIES[:3]
    supply = 5 if finalized else 4
    expected = [(1, supply, supply+3), (0, 1, 1), (2, supply, supply+3)]
    storage = {12:64 | end << 8 | int(finalized) << 136, 14:4 if finalized else 0,
               15:7 if finalized else 0, 18:3, 21:supply+3, 26:supply}
    start = int.from_bytes(lab.keccak256(lab.word(18)), 'big')
    for i, asset in enumerate(assets):
        value = int(asset,16)
        storage[start+i] = value
        slot = int.from_bytes(lab.keccak256(lab.word(value)+lab.word(16)), 'big')
        cursor, count, weight = expected[i]
        storage[slot] = count | weight << 16 | cursor << 32 | int(finalized and i != 1) << 48
    diff = {'0x'+lab.word(k).hex():'0x'+lab.word(v).hex() for k,v in storage.items()}

    def call(data, direct):
        tx = {'data':'0x'+data.hex(), 'gas':hex(lab.GAS), 'value':'0x0', 'from':lab.ORIGIN}
        if direct:
            tx['to'] = lab.LEDGER
        override = {lab.LEDGER:dict(code=node.code, stateDiff=diff)}
        return node.rpc('eth_call', [tx, anchor, override, context])

    result = []
    for mode in range(3):
        args = lab.arguments(mode, len(assets), assets if mode else ())
        data = lab.reader._creation()+args
        count_getter = 'eligibleCount(address)' if mode == 1 else 'effectiveEligibleCount(address)'
        getters = ([lab.getter('assets(uint256)', i) for i in range(len(assets))] if not mode else
                   [lab.getter(sig, int(asset,16)) for asset in assets
                    for sig in ('allocationCursor(address)', count_getter, 'eligibleWeight(address)')])
        plain = tuple(call(q, True) for q in getters)
        words = lab.reader._parse(call(data,False), args, node.chain, len(getters))
        lab.require(plain == words, 'direct getter difference')
        result.append([int(x,16) for x in words])
    lab.require(result[0] == [int(a,16) for a in assets] and
                result[1] == [v for row in expected for v in row], 'ledger fields')
    lab.require(result[2][:4]+result[2][5:] == result[1][:4]+result[1][5:], 'unrelated cohort changed')
    return [result[1][4],result[2][4]]


def verify(anvil):
    path = lab.pinned(anvil,lab.ANVIL)
    code = ledger()
    with tempfile.TemporaryDirectory(prefix='v12-opening-') as folder:
        env = {k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}
        env.update(TEMP=folder,TMP=folder,HOME=folder,USERPROFILE=folder)
        with lab.owned(path,folder,env,code) as node:
            before = node.baseline()
            anchor = dict(blockHash=before[0], requireCanonical=True)
            # Inspect the timestamp used by eth_call itself (TIMESTAMP; MSTORE; RETURN).
            probe = {'data':'0x4260005260206000f3', 'from':lab.ORIGIN, 'gas':hex(lab.GAS)}
            now = 2_000_000_000
            context = {'time':hex(now)}
            base_time = int(node.rpc('eth_call',[probe,anchor]),16)
            actual = int(node.rpc('eth_call',[probe,anchor,{},context]),16)
            lab.require(actual == now, f'time override {actual}, base {base_time}')
            cases = [compare(node,anchor,context,now-3600+delta,done)
                     for delta,done in ((1,False),(0,False),(-1,True))]
            lab.require(before == node.baseline(), 'genesis changed')
            lab.require(cases == [[1,1],[1,4],[1,4]], f'opening boundary {cases}')
    return dict(complete=True, profile=FIXED_ARTWORK_BUILD_PROFILE, ledger_template_sha256=lab.sha(code),
                raw_effective_pairs=cases, direct_getters=63, calls_to_helper=9,
                synthetic_storage=True, transactions=0, child_stopped=True, simulated_time=now, base_time=base_time)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--anvil', required=True)
    print(json.dumps(verify(parser.parse_args().anvil), sort_keys=True))
