"""Reconcile one saved RC1 direct SeaDrop mint against a reviewed receipt and call trace.

No RPC, wallet, live configuration or publication. The independent evidence
record binds exact private bytes. A match establishes internal consistency only.
"""
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile

LOADER = '75afd5b0c2bd5371207e240a8a9995049a544832f83e248133983fb22e51a737'
PHASES = {'team': 1, 'allowlist': 2, 'public': 3}
MAX_CAPTURE = 2 << 20


class Refused(ValueError):
    """Fixed diagnostic only, never echo capture fields."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, 'Invalid arguments. See --help for the offline file interface.\n')


def need(ok, message):
    if not ok:
        raise Refused(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, limit, pin):
    need(path.is_file() and not path.is_symlink(), 'Expected a regular file')
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    need(0 < len(raw) <= limit and digest(raw) == pin, 'File size or digest')
    return raw


def quantity(value):
    need(type(value) is str and len(value) <= 66 and
         re.fullmatch('0x(0|[1-9a-f][0-9a-f]*)', value), 'RPC quantity')
    return int(value, 16)


def word(value):
    return f'0x{value:064x}'


def check_identity(tx, receipt, anchor, sale, review, address):
    identity = dict(blockNumber=anchor['block_number'], blockHash=anchor['block_hash'],
                    transactionIndex=anchor['transaction_index'])
    for h in (anchor['transaction_hash'], identity['blockHash']):
        need(isinstance(h, str) and re.fullmatch('0x[0-9a-f]{64}', h) and int(h, 16), 'Anchor hash')
    quantity(identity['blockNumber'])
    quantity(identity['transactionIndex'])
    need(quantity(tx['chainId']) == 4663 and quantity(receipt['status']) == 1
         and receipt['contractAddress'] is None, 'Chain or transaction status')
    for item, name in ((tx, 'hash'), (receipt, 'transactionHash')):
        need(item[name] == anchor['transaction_hash'] and all(item[k] == v for k, v in identity.items())
             and address(item['from']) == review['payer'] and address(item['to']) == sale['seadrop'],
             'Transaction or receipt identity')
    need(tx['input'].lower() == review['unsigned_transaction']['data'].lower()
         and quantity(tx['value']) == int(review['gross_native_value_wei']), 'Calldata or payment')
    window = sale[review['phase'] + '_window']
    need(int(window['start']) <= quantity(anchor['timestamp']) <= int(window['end']), 'Inclusion window')
    return dict(identity, transactionHash=anchor['transaction_hash'])


def check_trace(root, tx, sale, review, abi):
    """Account for direct SeaDrop effects only. A payout recipient may forward its ETH."""
    gross = quantity(tx['value'])
    fee = gross * int(sale['fee_bps']) // 10000
    creator = sale['creator_payout_address']
    platform = sale['fee_recipient']
    need(root['type'] == 'CALL' and 'error' not in root and 'revertReason' not in root
         and abi.address(root['from']) == review['payer'] and abi.address(root['to']) == sale['seadrop']
         and root['input'].lower() == tx['input'].lower() and quantity(root['value']) == gross,
         'Root call')
    selector = abi.keccak256(b'mintSeaDrop(address,uint256)')[:4].hex()
    mint = '0x' + selector + word(int(review['recipient'], 16))[2:] + word(int(review['quantity']))[2:]
    calls = root['calls']
    need(type(calls) is list and 1 <= len(calls) <= 64, 'Direct call count')
    issued = False
    paid = Counter()
    for child in calls:
        need('error' not in child and 'revertReason' not in child
             and abi.address(child['from']) == sale['seadrop'], 'Failed or foreign direct call')
        to = abi.address(child['to'])
        if child['type'] == 'STATICCALL':
            need(to == sale['nft_contract'] and quantity(child.get('value', '0x0')) == 0,
                 'Unexpected read')
            continue
        need(child['type'] == 'CALL', 'Unsupported direct call')
        value = quantity(child['value'])
        if to == sale['nft_contract']:
            need(not issued and not value and child['input'].lower() == mint, 'NFT call')
            issued = True
        else:
            need(issued and gross and child['input'] == '0x' and to in (creator, platform),
                 'Unexpected payout')
            paid[to, value] += 1
    # Distinguish two legs even if both destinations are the same. In the
    # sub-wei fee case SeaDrop may issue an empty-value fee call.
    expected = Counter()
    if gross:
        expected[creator, gross - fee] += 1
        if fee or (int(sale['fee_bps']) and (platform, 0) in paid):
            expected[platform, fee] += 1
    need(issued and paid == expected, 'Direct fee or creator settlement')
    return dict(gross_wei=str(gross), platform_wei=str(fee), creator_wei=str(gross - fee))


def issuance(logs, identity, anchor, sale, review, abi, art):
    first = anchor['first_ordinal']
    count = int(review['quantity'])
    need(type(first) is int and 1 <= first <= 1001 - count, 'Ordinal interval')
    helper, vault = abi.address(anchor['helper']), abi.address(anchor['vault'])
    nft = sale['nft_contract']
    need(len({helper, vault, sale['seadrop'], nft}) == 4, 'Mint role identity')
    need(type(logs) is list and 1 <= len(logs) <= 512, 'Log count')
    events = []
    previous = None
    for log in logs:
        need(log['removed'] is False and all(log[k] == v for k, v in identity.items()),
             'Removed or foreign receipt log')
        index = quantity(log['logIndex'])
        need(previous is None or index == previous + 1, 'Log continuity')
        previous = index
        emitter = abi.address(log['address'])
        if emitter in (helper, vault, nft, sale['seadrop']):
            events.append((emitter, log['topics'], log['data']))
    need(len(events) == 2 + 5 * count, 'Unexpected issuance or sale events')

    def topic(signature):
        return '0x' + abi.keccak256(signature.encode('ascii')).hex()

    to = word(int(review['recipient'], 16))
    batch = topic('MintBatchRecorded(address,uint8,uint256,uint256)')
    need(events[0] == (helper, [batch, to, word(PHASES[review['phase']])],
                        word(first) + word(count)[2:]), 'Mint batch')
    # The Vault records the authenticated recipient with zero msg.value.
    # The singleton event independently commits the paid rate and gross.
    phase = review['phase']
    terms = [int(review['payer'], 16), count, int(review['gross_native_value_wei']) // count,
             0 if phase == 'team' else int(sale['fee_bps']), 0 if phase == 'public' else PHASES[phase]]
    signal = topic('SeaDropMint(address,address,address,address,uint256,uint256,uint256,uint256)')
    need(events[-1] == (sale['seadrop'], [signal, word(int(nft, 16)), to,
                                          word(int(sale['fee_recipient'], 16))],
                         '0x' + ''.join(word(n)[2:] for n in terms)), 'SeaDrop settlement event')
    dormant = topic('DormantMinted(uint256,address,uint256)')
    transfer = topic('Transfer(address,address,uint256)')
    traits = topic('TraitsFinalized(uint256,uint8,uint8)')
    artwork = topic('ArtworkFinalized(uint256,uint8,uint8)')
    metadata = topic('MetadataUpdate(uint256)')
    rows = []
    for i in range(count):
        recorded, moved, assigned, finalized, updated = events[1 + 5*i:6 + 5*i]
        # Original RC1 collection only. A replacement has a different origin.
        encoded = b''.join(n.to_bytes(32, 'big') for n in (4663, int(vault, 16), first + i))
        token = '0x' + abi.keccak256(encoded).hex()
        need(recorded == (vault, [dormant, token, to], word(0))
             and moved == (nft, [transfer, word(0), to, token], '0x'), 'Issuance or recipient')
        rarity, palette, pattern, color = art.expected(first + i)
        need(assigned == (nft, [traits, token], word(rarity) + word(color)[2:])
             and finalized == (nft, [artwork, token], word(palette) + word(pattern)[2:])
             and updated == (nft, [metadata], token), 'Artwork or metadata')
        rows.append(dict(ordinal=first + i, token_id=str(int(token, 16))))
    return rows


def reconcile(capsule, anchor, intent, capture):
    from zzz_ops import abi, opensea_drop as drop, deployment_plan as deployment
    from frontend_api import fixed_artwork as art
    drop._keys(anchor, ('schema', 'transaction_hash', 'block_hash', 'block_number', 'transaction_index',
                        'timestamp', 'helper', 'vault', 'first_ordinal', 'intent_sha256', 'capture_sha256'))
    drop._keys(capture, ('transaction', 'receipt', 'trace'))
    need(type(anchor['schema']) is int and anchor['schema'] == 1, 'Anchor schema')
    review = drop.review_mint(intent, source_capsule=capsule)
    sale = intent['manifest']['request']
    blocked = {sale['nft_contract'], deployment.SEADROP, abi.address(anchor['helper']),
               abi.address(anchor['vault']), *deployment.NATIVE.values()}
    need(sale['seadrop'] == deployment.SEADROP and sale['seadrop_runtime_keccak256'] == deployment.SEADROP_HASH
         and sale['release_unused_team_to_public'] is False and sale['creator_payout_address'] not in blocked
         and (not int(sale['fee_bps']) or sale['fee_recipient'] not in blocked)
         and art.ORDER_HASH == deployment.FIXED_ARTWORK_ORDER_HASH, 'RC1 sale terms')
    tx, receipt = capture['transaction'], capture['receipt']
    identity = check_identity(tx, receipt, anchor, sale, review, abi.address)
    amounts = check_trace(capture['trace'], tx, sale, review, abi)
    rows = issuance(receipt['logs'], identity, anchor, sale, review, abi, art)
    return dict(schema=1, kind='popl_rc1_mint_settlement_consistency', phase=review['phase'],
                build=deployment.GUARDED_BUILD_PROFILE, review_hash=review['review_hash'],
                transaction_hash=anchor['transaction_hash'], block_hash=anchor['block_hash'],
                amounts=amounts, issuance=rows, order_hash=art.ORDER_HASH,
                offline_only=True, evidence_authenticated=False, finality_verified=False,
                current_owner_verified=False, production_approved=False)


def publish(drop, path, raw):
    if os.name != 'nt':
        return drop.publish(path, raw)
    # Windows refuses replacement on rename, including a concurrent winner.
    # This avoids requiring permission to create hard links on that platform.
    need(len(raw) <= drop.MAX_OUTPUT, 'Output size')
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.mint-', delete=False) as out:
            temporary = Path(out.name)
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.rename(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    cli = Parser(description=__doc__, allow_abbrev=False)
    for name in ('capsule', 'intent', 'anchor', 'capture', 'output'):
        cli.add_argument('--' + name, type=Path, required=True)
    cli.add_argument('--anchor-sha256', required=True)
    a = cli.parse_args(argv)
    step = 'RC1 loader'
    try:
        loader = Path(__file__).with_name('rc_proof.py')
        read(loader, 65536, LOADER)
        capsule = a.capsule.resolve(strict=True)
        drop = runpy.run_path(str(loader))['load'](capsule)
        from zzz_ops import operator_review as docs
        step = 'anchor and inputs'
        anchor = drop.decode(read(a.anchor, 4096, a.anchor_sha256), 4096)
        intent = drop.decode(read(a.intent, drop.MAX_OUTPUT, anchor['intent_sha256']), drop.MAX_OUTPUT)
        capture = docs.decode(read(a.capture, MAX_CAPTURE, anchor['capture_sha256']), MAX_CAPTURE)
        step = 'intent, trace and receipt'
        result = reconcile(capsule, anchor, intent, capture)
        result['anchor_sha256'] = a.anchor_sha256
        result['checker_sha256'] = digest(Path(__file__).read_bytes())
        step = 'exclusive output'
        publish(drop, a.output, drop.render(result))
        return 0
    except Exception as exc:
        reason = str(exc) if isinstance(exc, Refused) else step
        print('Mint reconciliation refused. Check ' + reason + '.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
