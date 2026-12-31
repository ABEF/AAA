"""Read-only, source-specific review of the existing PoPL compiler capture. No RPC or compilation."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy

S = runpy.run_path(str(Path(__file__).with_name('screen_release.py')))
C = S['C']
require, read, sha, walk = C['require'], C['read'], C['sha'], S['walk']
RUNTIME, INIT = 24576, 49152


def warnings(errors, sources):
    rows = []
    for item in errors:
        loc = item['sourceLocation']
        name = loc['file']
        start = loc['start']
        raw = sources[name]['content'].encode()
        require(item['severity'] == 'warning' and 0 <= start < loc['end'] <= len(raw), 'Diagnostic')
        line = raw[:start].count(b'\n') + 1
        subject = raw[start:loc['end']].decode().splitlines()[0].split('(')[0].strip()
        rows.append([item['errorCode'], Path(name).stem, line, subject])
    counts = Counter(x[0] for x in rows)
    require(counts == {'2519': 8, '8760': 3, '2394': 1, '5667': 2, '2018': 11}, 'Unexpected warnings')
    return rows


def assembly(units):
    inventory, groups, writes = {}, Counter(), Counter()
    for path, unit in sorted(units.items()):
        group = {'src': 'project', 'node_modules': 'packages', 'frontend_api': 'helpers'}[path.split('/')[0]]
        blocks = []
        for n in walk(unit['ast']):
            if n['nodeType'] != 'InlineAssembly':
                continue
            require(n.get('flags') == ['memory-safe'], 'Unreviewed annotation')
            start, length, source_id = map(int, n['src'].split(':'))
            require(source_id == unit['id'] and length > 0, 'Assembly location')
            ops = Counter(x['functionName']['name'] for x in walk(n['AST'])
                          if x['nodeType'] == 'YulFunctionCall')
            require(not (set(ops) & {'delegatecall','callcode','selfdestruct','create2'}), 'Unexpected authority')
            if 'sstore' in ops:
                writes[Path(path).stem] += ops['sstore']
            if 'tstore' in ops or 'tload' in ops:
                require(path in ('src/ZZZOracle.sol','src/ZZZContributionPricing.sol'), 'Transient owner')
                groups['transient_blocks'] += 1
            if group == 'helpers':
                require(not (set(ops) & {'call','create','sstore','sload','tstore','tload'}), 'Helper state')
            groups[group] += 1
            blocks.append([start, length, sorted(ops)])
        if blocks:
            inventory[path] = blocks
    require(groups == {'project':47,'packages':75,'helpers':14,'transient_blocks':15}, 'Assembly coverage')
    require(writes == {'ExactRoyaltyAllocation':4,'ExactLPAllocation':3,'ZZZRoyaltyRewards':1},
            'Storage writes')
    return dict(counts=groups, sstore_sites=writes, byte_spans_and_calls=inventory)


def storage(contracts):
    """Match the .slot relatives in assembly to the compiler's actual storage layout."""
    lp = contracts['src/ZZZRewards.sol']['ZZZRewards']['storageLayout']
    royalty = contracts['src/ZZZRoyaltyRewards.sol']['ZZZRoyaltyRewards']['storageLayout']

    def check(doc, struct, fields):
        rows = doc['storage'] if struct is None else next(
            v['members'] for v in doc['types'].values() if v['label'] == 'struct '+struct)
        seen = {v['label']:(int(v['slot']), v['offset'], doc['types'][v['type']]['label']) for v in rows}
        require(all(seen.get(k) == (slot, 0, label) for k,(slot,label) in fields.items())
                and (struct is None or len(seen) == len(fields)), 'Assembly storage layout')

    check(lp,None,{'ownerBooks':(5,'mapping(uint256 => struct ExactLPAllocation.Tree)'),
                   'collectiveBook':(6,'struct ExactLPAllocation.Tree')})
    check(lp,'ExactLPAllocation.Tree',{'weights':(0,'mapping(uint256 => uint256)'),
                                      'books':(1,'struct ExactLPAllocation.Book[2]')})
    check(lp,'ExactLPAllocation.Book',{'pending':(0,'mapping(uint256 => uint256)'),
        'carry':(1,'mapping(uint256 => struct ExactLPAllocation.Carry)'), 'outstanding':(2,'uint256')})
    check(lp,'ExactLPAllocation.Carry',{'packed':(0,'uint256'), 'wide':(1,'uint256')})
    check(royalty,None,{'assetStatus':(16,'mapping(address => uint256)'),
        'enrollment':(51,'mapping(address => struct ExactRoyaltyAllocation.Cohorts)'),
        'allocationBooks':(8,'mapping(address => mapping(uint256 => struct ExactRoyaltyAllocation.Book))')})
    check(royalty,'ExactRoyaltyAllocation.Book',{'packed':(0,'uint256'), 'wideRounds':(1,'uint256')})
    check(royalty,'ExactRoyaltyAllocation.Cohorts',{'roundsAt':(0,'mapping(uint256 => uint256)'),
                                                   'ends':(1,'uint256[4]')})


def transient(units):
    """Derive static ABI word starts independently of the Oracle's inline loader constants."""
    oracle = units['src/ZZZOracle.sol']['ast']
    pricing = units['src/ZZZContributionPricing.sol']['ast']
    defs = {n['canonicalName']:n['members'] for tree in (oracle,pricing,
            units['src/interfaces/IZZZExecutionOracle.sol']['ast'])
            for n in walk(tree) if n['nodeType']=='StructDefinition'}
    fields = {k: [(f['name'], f['typeDescriptions']['typeString']) for f in v] for k,v in defs.items()}
    require(fields['MarketState'] == [('sqrtPriceX96','uint160'),('tick','int24'),('protocolFee','uint24'),
                                      ('lpFee','uint24'),('liquidity','uint128')], 'Market proof')
    require(fields['ZZZContributionPricing.Mark'] == [('lower','uint128'),('upper','uint128'),
            ('scale','uint256'),('fingerprint','bytes32')], 'Pricing mark')
    basis = [int(x['value']['value']) for x in walk(pricing) if x['nodeType']=='VariableDeclaration'
             and x['constant'] and x['name'].startswith('B_')]
    require(basis == list(range(13)), 'Pricing basis')
    require(fields['ZZZOracle.ExecutionMarket'] == [('core','address'),('stateView','address'),
            ('poolId','bytes32'),('origin','struct MarketState'),('expected','bytes32')], 'Market layout')
    require(fields['ZZZOracle.ExecutionVenue'] == [('core','address'),('stateView','address'),
            ('poolId','bytes32'),('expected','struct MarketState'),('omitLiquidity','bool')], 'Venue layout')

    def width(label):
        if label.endswith(']'):
            base, count = label[:-1].rsplit('[', 1)
            return int(count)*width(base)
        if label.startswith('struct '):
            return sum(width(t) for _, t in fields[label[7:]])
        require(label in {'address','uint64','uint8','bytes32','bool','uint256','uint160',
                          'int24','uint24','uint128'}, 'Unreviewed field')
        return 1

    offsets, word = {}, 0
    for name, label in fields['ZZZOracle.Execution']:
        offsets[name] = word
        word += width(label)
    require(word == 49 and offsets == dict(owner=0,zzz=1,ethPolicy=2,zzzPolicy=3,sequencerPolicy=4,
            sourceRevision=5,gasPolicy=6,roundHashes=7,fingerprints=11,bounds=13,zzzDigits=17,
            markets=18,managerLoan=36,swapped=37,pendingSwap=38,destination=39,venue=40), 'Oracle payload')
    return offsets


def sizes(runtime, init):
    require(0 < runtime <= RUNTIME and 0 < init <= INIT, 'Code limit')
    return dict(runtime=runtime, runtime_margin=RUNTIME-runtime, init=init, init_margin=INIT-init)


def carrier_sizes(ledger, template):
    require(0 < len(ledger) <= 2*(RUNTIME-3), 'Royalty ledger payload')
    parts = ledger[:RUNTIME-3], ledger[RUNTIME-3:]
    rows = []
    for data in parts:
        payload = b'\x5f\x5f\xfd' + data
        # Dynamic bytes constructor: offset, length, padded payload.
        init = template + 64 + ((len(data)+31)//32)*32
        rows.append(dict(sizes(len(payload), init), returned_sha256=sha(payload)))
    return rows


def size_review(contracts, gates):
    measured = {}
    dynamic = []

    def static_width(p):
        if p['type']=='tuple':
            return sum(static_width(q) for q in p['components'])
        require(p['type'] in {'address','uint256','bytes32','int32','uint32','uint16','int24','uint24','uint128'},
                'Unreviewed constructor field')
        return 32

    for gate in gates:
        name = gate['name']
        artifact = contracts[gate['path']][name]
        code = artifact['evm']
        creation = len(bytes.fromhex(code['bytecode']['object']))
        runtime = len(bytes.fromhex(code['deployedBytecode']['object']))
        args = [p for a in artifact['abi'] if a['type']=='constructor' for p in a['inputs']]

        init = creation
        for arg in args:
            if arg['type'] in ('bytes','string'):
                dynamic.append((name,arg['type']))
                init += 64
            else:
                init += static_width(arg)
        require(runtime == gate['runtime'] and init == gate['minimum_init'] and name not in measured,
                'Gate mismatch')
        measured[name] = sizes(runtime, init)
    require(len(measured)==49 and measured['ZZZVault']['runtime_margin']==32, 'Size review drift')
    require(sorted(dynamic)==[('ZZZNFT','string'),('ZZZRoyaltyCodeData','bytes')], 'Dynamic constructors')
    ledger = contracts['src/ZZZRoyaltyRewards.sol']['ZZZRoyaltyRewards']['evm']['bytecode']['object']
    template = measured.pop('ZZZRoyaltyCodeData')['init'] - 64
    parts = carrier_sizes(bytes.fromhex(ledger), template)
    require([p['runtime'] for p in parts]==[24576,883], 'Carrier return sizes')
    return dict(carriers=parts, vault=measured['ZZZVault'],
                tight_runtime={n:d for n,d in measured.items() if d['runtime_margin']<256},
                tight_init={n:d for n,d in measured.items() if d['init_margin']<1024},
                minimum_only=['ZZZNFT'])


def review(tree, capture):
    build, spec, helpers = C['inputs'](tree)
    output = json.loads(read(capture/'normal.json', build['output_sha256'], 32*C['MIB']))
    warnings_by_site = warnings(output['errors'], spec['sources'])
    records = json.loads(read(capture/'complete.json', S['CAPTURE']))
    units = output['sources'].copy()
    for path in helpers:
        key = Path(path).stem
        helper = json.loads(read(capture/(key+'.json'), records[key]['output']))
        require(not helper.get('errors') and list(helper['sources'])==[path], 'Helper diagnostics')
        units[path] = helper['sources'][path]
    require(len(units)==107, 'Source coverage')
    storage(output['contracts'])
    return dict(production_approved=False, compiler_output=build['output_sha256'],
                manifest=C['MANIFEST'], helper_capture_manifest=S['CAPTURE'],
                script=sha(Path(__file__).read_bytes()), warning_sites=warnings_by_site,
                assembly=assembly(units), storage_layout_checked=True,
                oracle_abi_offsets=transient(units), size_review=size_review(output['contracts'],build['gates']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for param in ('assembly','capture'):
        parser.add_argument('--'+param, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(review(args.assembly.resolve(),args.capture.resolve()), sort_keys=True, indent=2))
