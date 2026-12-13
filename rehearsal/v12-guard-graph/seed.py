"""Build a NEW synthetic, unminted V12 state. No CREATE, seal or historical-state adoption."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from compiler import load, need, record, streams
from fixture import CONTEXT, checked, number, keccak256
from measure import bind, digest, verify_projection
from zzz_ops.v12_policy_history import genesis_hash

EARLY = '606630b9eb13dc1712b860744676da7dac09c622b838d2355ea86aa1f146523b'
ARCHIVE = '8e0b51b93027923b7796133734e3b981b133620f2c3e6b722b5c8ff4fe304985'
GRAPH = '0b88797cfbee0bf255f3172a24696235ddeac97f205456e44685f164f060fafd'
TEMPLATE = '8ce6b31a907c6eaf9ec3e9a485f443651973729ecab7cfb19513ecbd348319c2'
ACTIVE = 'f442f92694dc5b4d2e01ca1a9014ea9f106e4baec2fe76244d1630777f2596e3'
INITIAL_TIME = 1796257689


def hx(n):
    return '0x'+format(n,'064x')


def graph(args,ctx):
    """Use actual V12 creation returns for all unmodified instances, including data children."""
    rows = load(args.attempt/'instances.json',ARCHIVE)
    index = load(HERE/'graph.json',GRAPH)['instances']
    roles = ctx['contracts']
    overrides, pins = bind(args.comparison,ctx)
    _, built = streams(args.comparison)
    implementations = {}
    need(len(index)==len(rows)==len({r['address'] for r in rows})==39,'Expected 39')
    for r in rows:
        k = r['role']
        target = roles[k]
        entry = index[k]
        old = r['create_proof']['output']
        need(target==r['address'] and entry['contract']==r['contract'] and
             digest(bytes.fromhex(old[2:]))==r['runtime_keccak256'],'V12 creation return')
        code = overrides[target]['code'] if target in overrides else old
        codebytes = bytes.fromhex(code[2:])
        if not k.startswith('royalty_data_part'):
            artifact = built['contracts'][entry['source']][r['contract']]['evm']['deployedBytecode']
            raw = bytearray(codebytes)
            for name,offsets in entry['offsets'].items():
                words = {bytes(raw[p:p+32]) for p in offsets}
                need(len(words)==1, 'Immutable binding')
                for p in offsets:
                    raw[p:p+32] = bytes(32)
            need(raw.hex()==artifact['object'], 'Normal guarded template: '+k)
        implementations[k]=code
    need(set(implementations)==set(index) and set(pins)=={'liquidity','lp_position_executor'},'Graph')
    return implementations


def seed(args,ctx):
    roles = ctx['contracts']
    original = load(args.cache/'population-002/EXACT_CLI_SNAPSHOT.json',EARLY)
    source = load(args.currency_source,ACTIVE)
    verify_projection(source)
    need(original['best_block_number']==83 and number(original['block']['timestamp'])==INITIAL_TIME,
         'Unminted input')
    # Only use account inputs. Discard old blocks, noncanonical lookups and all VRF helpers.
    alloc = original['accounts']
    del alloc[roles['vrf']]
    bodies = graph(args,ctx)
    for k,code in bodies.items():
        alloc[roles[k]]['code']=code
    def slots(k):
        return alloc[roles[k]]['storage']
    # Preserve previously initialized shared configuration. No sale, activation,
    # membership, entitlement or historical reveal state is carried into this workload.
    need(number(slots('access')[hx(5)])==1<<160 and number(slots('nft')[hx(10)])==0 and
         not slots('membership') and all(not number(k) for k in slots('vault')), 'Empty cohort')
    nft = slots('nft')
    need(set(number(k) for k in nft if number(k)<100)=={0,1,6,7,8,9,10,11,12,13},
         'Mint storage shape')
    for i in (11,12,13):
        del nft[hx(i)]
    # Rebuild Policy2's initial constructor values. Slot 10 is the zero revision.
    policy = slots('protocol_policy')
    need({number(k) for k in policy}==set(range(19)), 'Policy fixture words')
    receiver = '0x'+policy[hx(6)][-40:]
    policy_hash = genesis_hash(roles,receiver)
    need(policy_hash=='0x28f1c15a4a4d364c84941e7040fa3195d438a17366b61ab8fbb9b74db0186f0a',
         'Policy2 constructor digest')
    for i in range(10,19):
        del policy[hx(i)]
    policy.update({hx(11):policy_hash,hx(12):hx(50000)})
    # The historic depth fixture seeded two balances but omitted their aggregate
    # supply. Model those same balances with conserved supply in this new genesis.
    token = slots('zzz')
    balances = [digest(bytes.fromhex(hx(number(who))[2:])+bytes(32)) for who in alloc]
    supply = sum(number(token.get(key,'0x0')) for key in balances)
    need(supply==100_000_000*10**18 and hx(2) not in token,'Seeded ZZZ supply')
    token[hx(2)] = hx(supply)
    # The 64 lab ERC20s start empty, using the existing identical runtime,
    # Mock symbol/name only. No balances, delays or holder data are imported.
    currency_codes = set()
    for i in range(64):
        addr = roles['currency_'+str(i)]
        old = source['accounts'][addr]
        currency_codes.add(old['code'])
        need(addr not in alloc and old['nonce']==1 and number(old['balance'])==0 and
             digest(bytes.fromhex(old['code'][2:]))==ctx['runtime_pins']['currency_'+str(i)],'Currency code')
        alloc[addr] = dict(balance='0x0',nonce=1,code=old['code'],
                           storage={hx(j):old['storage'][hx(j)] for j in (3,4)})
    need(len(currency_codes)==1 and len(alloc)==120 and roles['batch_vrf'] not in alloc,'Seed scope')
    for row in alloc.values():
        row['nonce']=hex(row['nonce'])
    base = load(args.attempt/'node/genesis.json',TEMPLATE)
    base.update(timestamp=hex(INITIAL_TIME),baseFeePerGas=hex(original['block']['basefee']),alloc=alloc)
    need(base['config']['chainId']==4663 and number(base['gasLimit'])==32_000_000,'Chain profile')
    return base, {k:digest(bytes.fromhex(c[2:])) for k,c in bodies.items()}


def inputs(cli):
    for name in ('cache','comparison','attempt','currency-source','output','anvil'):
        cli.add_argument('--'+name,required=True,type=Path)
