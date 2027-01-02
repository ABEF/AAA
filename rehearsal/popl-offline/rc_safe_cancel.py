"""Unsigned Safe v1.4.1 nonce and receipt checks in a disposable local EVM."""
import argparse
import io
import json
from pathlib import Path
import sys
import tarfile
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from rc_handoff import CONFIG, ROLES, labels, need, read, runner, sha
from rc_native import SEED

ARCHIVE = '8803f7cf26e2c58300b8136342faa7b8bce59436e300f52115fa25b095e0bf79'
PACKAGE = '@safe-global/safe-contracts@1.4.1'
ARTIFACTS = {
    'Safe': 'c36a5e99bc3f25c2d75ac5f7920b679200b3ce617c0d26e674b1321dbc6b0bdf',
    'SafeL2': 'a57d54c0d757ca7fb86693480797de69c880878690b67061f6f9624e11def8bd',
    'SafeProxy': 'b05eaeaf7278097e52a9e9b38410de2a812c23fa3622373473e73eaa19646ecd',
}


def runtime(package):
    # Bound and authenticate the archive first. Read only the three JSON members
    # into memory. No extraction to disk, installation or package scripts.
    data = read(package, ARCHIVE)
    gz = zlib.decompressobj(31)
    unpacked = gz.decompress(data, 32 << 20)
    need(gz.eof and not gz.unused_data and not gz.unconsumed_tail, 'Archive size')
    entries = {}
    with tarfile.open(fileobj=io.BytesIO(unpacked), mode='r:') as tar:
        for key,digest in ARTIFACTS.items():
            name = ('proxies/' if key=='SafeProxy' else '')+key+'.sol/'+key+'.json'
            item = tar.getmember('package/build/artifacts/contracts/'+name)
            need(item.isfile() and item.size < 512*1024, 'Artifact shape')
            raw = tar.extractfile(item).read()
            need(sha(raw)==digest, 'Artifact digest')
            obj = json.loads(raw)
            need(obj['contractName']==key, 'Contract identity')
            entries[key] = obj['deployedBytecode']
    return entries


def main(args):
    read(args.forge,'8500da38f541a1ebd5b97a34c8c5b9b057eba5ad160c657a5224b4e1c8f8e101')
    read(args.solc,'537fd8d8d4a0433a971bf456fc06f7b021cdcee27b252f74da49e0d8559aeb67')
    code = runtime(args.package)
    genesis = json.loads(read(args.fixture/'private-genesis.json', SEED))
    roles = json.loads(read(args.roles, ROLES))[0]
    allocated = {int(who,16) for who in genesis['alloc']}
    need(not allocated.intersection(range(0xbfe400,0xbfe425)), 'Account collision')
    for i,contract in enumerate(('Safe','SafeL2')):
        base = 0xbfe400+i
        # Slot zero is the implementation. Match the singleton constructor lock
        # in slot four and initialize only each proxy through setup in memory.
        for addr,body,slot,value in ((base,contract,4,1),(base+16,'SafeProxy',0,base)):
            genesis['alloc'][f'0x{addr:040x}'] = dict(balance='0x0',code=code[body],nonce='0x1',
                storage={f'0x{slot:064x}':f'0x{value:064x}'})
    raw = json.dumps(genesis,sort_keys=True,separators=(',',':')).encode()
    template = (HERE/'rc_safe_cancel.sol.inc').read_bytes()
    source = template.decode('ascii').replace('ACCESS_ADDRESS',roles['access'][2:])
    args.output.mkdir(exist_ok=False)
    outcomes = labels(runner(args,'nonce',raw,source))
    need(set(outcomes)=={'safe','safeL2'} and len(set(outcomes.values()))==2,'Distinct wallet domains')
    result = dict(script=sha(Path(__file__).read_bytes()), template=sha(template), harness=sha(source.encode()),
        state=SEED, roles=ROLES, config=CONFIG, synthetic_state=sha(raw), package=PACKAGE, archive_sha256=ARCHIVE,
        artifacts=ARTIFACTS, receipt=sha((args.output/'nonce/private-run.txt').read_bytes()),
        intent_fingerprints={k:v[2:] for k,v in outcomes.items()}, threshold=2, owners=3,
        checked_per_wallet=['failure_event_consumes_nonce','zero_refund_zero_gas_revert_preserves_nonce',
            'nomination_enables_retained_acceptance','proposal_wins','cancellation_wins',
            'later_approval_survives_cancellation'],
        scope='Unmodified published Safe and SafeL2 runtimes behind SafeProxy in a synthetic RC1 allocation. '
              'In-memory hash approvals. No key, external wallet service, owner signatures, live authority '
              'selection, modules, guards, delegated calls, finality or host isolation proof.',
        submitted_transactions=0,deployment=False,sealing=False,production_approved=False)
    with (args.output/'result.json').open('xb') as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
    print('Both RC1 wallet simulations passed.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for field in ('package','fixture','roles','forge','solc','output'):
        parser.add_argument('--'+field,required=True,type=Path)
    main(parser.parse_args())
