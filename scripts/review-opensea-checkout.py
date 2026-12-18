"""Compare saved unsigned OpenSea REST checkout bodies with one reviewed V12 sale.

The raw DropMintRequest and DropMintResponse wire shapes are described at
https://github.com/ProjectOpenSea/api-types/blob/main/opensea-api.json.
PoPL requires stage metadata and both request guards even if the API omits
them. The standard Studio flow cannot supply our Merkle stages. A match here
does not authenticate a custom platform, submit a transaction or contact it.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from zzz_ops import deployment_plan as deployment
from zzz_ops import opensea_drop as drop
from zzz_ops.abi import address


PHASES = ('team', 'allowlist', 'public')
STAGE_FIELDS = ('stage_uuid', 'path', 'caller', 'minter', 'quantity', 'review_timestamp')
RESPONSE_FIELDS = ('chain', 'to', 'data', 'value', 'stage_uuid', 'stage_type',
                   'stage_start_time', 'stage_end_time')
REVIEW_DOMAIN = b'ZZZ_POPL_V12_OPENSEA_CHECKOUT_REVIEW_V1\n'
PUBLIC_DOMAIN = b'ZZZ_POPL_V12_OPENSEA_PUBLIC_ONLY_V1\n'
MAX_BODY = 64 * 1024


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_body(path, maximum=MAX_BODY):
    with path.open('rb') as stream:
        raw = stream.read(maximum + 1)
    return drop.decode(raw, maximum), digest(raw)


def utc_seconds(text):
    """Reject ambiguous clocks and fractional seconds without rounding them."""
    if not isinstance(text, str) or not re.fullmatch(
            r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.0{1,9})?(?:Z|\+00:00)', text):
        raise ValueError('Expected exact UTC stage boundary')
    difference = datetime.fromisoformat(text) - datetime(1970, 1, 1, tzinfo=timezone.utc)
    return str(difference.days * 86400 + difference.seconds)


def check_plan(plan, manifest, *, public_only=False):
    drop._keys(plan, ('schema', 'slug', 'manifest_review_hash', 'mint_end', 'stages'))
    if (type(plan['schema']) is not int or plan['schema'] != (2 if public_only else 1)
            or not isinstance(plan['slug'], str)
            or not re.fullmatch(r'[A-Za-z0-9_-]{1,255}', plan['slug'])):
        raise ValueError('Invalid plan or slug')
    declared = manifest['request']
    if (plan['manifest_review_hash'] != manifest['review_hash']
            or declared['chain_id'] != '4663'
            or declared['seadrop'] != deployment.SEADROP
            or declared['seadrop_runtime_keccak256'] != deployment.SEADROP_HASH
            or declared['release_unused_team_to_public'] is not False
            or plan['mint_end'] != declared['public_window']['end']):
        raise ValueError('Review hash, singleton, reservation or final end differs')
    # A PUBLIC example must never stand in for the two presale proofs. Bind
    # selection in the plan itself, the CLI, the output kind and hash domain.
    drop._keys(plan['stages'], ('public',) if public_only else PHASES)
    blocked = {declared['nft_contract'], deployment.SEADROP, *deployment.NATIVE.values()}
    if (declared['creator_payout_address'] in blocked or
            (int(declared['fee_bps']) and declared['fee_recipient'] in blocked)):
        raise ValueError('Settlement recipient is a known contract role')
    ids = set()
    for stage in plan['stages'].values():
        drop._keys(stage, STAGE_FIELDS)
        uuid = stage['stage_uuid']
        if (not isinstance(uuid, str) or not re.fullmatch(
                r'(?:[0-9a-fA-F]{32}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})', uuid)
                or stage['path'] != f"/api/v2/drops/{plan['slug']}/mint"):
            raise ValueError('Invalid stage or unexpected request path')
        stage_id = int(uuid.replace('-', ''), 16)
        if not stage_id or stage_id in ids:
            raise ValueError('Missing or reused stage identity')
        ids.add(stage_id)


def review_stage(phase, expected, manifest, captures, source_capsule):
    request, request_hash = read_body(captures / f'{phase}.request.json')
    response, response_hash = read_body(captures / f'{phase}.response.json')
    if not isinstance(request, dict) or request.get('skip_balance_check', False) is not False:
        raise ValueError('Balance check bypass or invalid request')
    fields = {'minter', 'quantity', 'expected_stage_uuid', 'max_mint_price'}
    if 'skip_balance_check' in request:
        fields.add('skip_balance_check')
    drop._keys(request, fields)
    drop._keys(response, RESPONSE_FIELDS)
    declared = manifest['request']
    quantity = drop._uint(expected['quantity'], 10, minimum=1)
    gross = 0 if phase == 'team' else quantity * int(declared['mint_price_wei'])
    if (address(request['minter']) != address(expected['minter'])
            or type(request['quantity']) is not int or request['quantity'] != quantity
            or request['expected_stage_uuid'] != expected['stage_uuid']
            or request['max_mint_price'] != str(gross)):
        raise ValueError('Mint request does not match intent')
    window = declared[phase + '_window']
    if (response['chain'] != 'robinhood'
            or response['stage_uuid'] != expected['stage_uuid']
            or response['stage_type'] != ('public_sale' if phase == 'public' else 'merkle_presale')
            or utc_seconds(response['stage_start_time']) != window['start']
            or utc_seconds(response['stage_end_time']) != window['end']):
        raise ValueError('Checkout chain or stage mismatch')

    # OpenSea supplies no sender. Retain the separately reviewed wallet intent
    # and let the existing proof reviewer check actual ABI recipient and payer.
    intent = {k: expected[k] for k in ('caller', 'minter', 'quantity', 'review_timestamp')}
    tx = {k: response[k] for k in ('to', 'data', 'value')}
    tx.update({'from': expected['caller'], 'chain_id': '4663'})
    matched = drop.review_mint(
        dict(schema=1, manifest=manifest, intent=dict(intent, phase=phase), unsigned_transaction=tx),
        source_capsule=source_capsule)
    # Verified SeaDrop V1 _splitPayout rounds down ONCE on the full native payment.
    fee_bps = 0 if phase == 'team' else int(declared['fee_bps'])
    fee = gross * fee_bps // 10000
    return dict(request_body_sha256=request_hash, response_body_sha256=response_hash,
                stage_uuid=expected['stage_uuid'], stage_type=response['stage_type'],
                window=window, quantity=str(quantity), calldata_sha256=matched['calldata_sha256'],
                intent_review_hash=matched['review_hash'], gross_wei=str(gross),
                expected_fee_bps=str(fee_bps), expected_fee_wei=str(fee), expected_net_wei=str(gross - fee))


def main(argv=None):
    return _review(argv, deployment.GUARDED_BUILD_PROFILE)


def _review(argv, expected_build):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('--public-only', action='store_true',
                        help='Separate schema 2 PUBLIC compatibility check. Does not qualify the presale or publication.')
    for name in ('manifest', 'source-capsule', 'captures', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args(argv)
    step = 'plan and manifest'
    try:
        plan, plan_hash = read_body(args.plan)
        manifest, proof_hash = read_body(args.manifest, drop.MAX_OUTPUT)
        check_plan(plan, manifest, public_only=args.public_only)
        build = deployment.capsule_profile(args.source_capsule)
        if build != expected_build:
            raise ValueError('Require PoPL source release')
        rows = {}
        for phase in (('public',) if args.public_only else PHASES):
            step = phase + ' request, response and source-bound intent'
            rows[phase] = review_stage(phase, plan['stages'][phase], manifest,
                                       args.captures, args.source_capsule)
        step = 'review output'
        if build != deployment.capsule_profile(args.source_capsule):
            raise ValueError('Source selection changed')
        result = dict(schema=1, kind='popl_v12_unsigned_checkout_review',
                      build=build,
                      order_hash=deployment.FIXED_ARTWORK_ORDER_HASH,
                      plan_sha256=plan_hash, manifest_file_sha256=proof_hash,
                      manifest_review_hash=manifest['review_hash'],
                      source_pins_sha256=digest(drop.canonical(manifest['source_sha256'])),
                      reviewer_sha256=digest(Path(__file__).read_bytes()),
                      deployment_checker_sha256=digest(Path(deployment.__file__).read_bytes()),
                      stages=rows, boundaries=dict(drop.BOUNDARIES, platform_origin_authenticated=False,
                          wallet_sender_verified=False, actual_payout_verified=False,
                          production_approved=False))
        domain = REVIEW_DOMAIN
        if args.public_only:
            domain = PUBLIC_DOMAIN
            result.update(schema=2, kind='popl_v12_public_checkout_only',
                          missing_phases=['team', 'allowlist'])
            result['boundaries'].update(three_stage_review_complete=False,
                                        studio_publication_verified=False)
        result['review_hash'] = '0x' + digest(domain + drop.canonical(result))
        drop.publish(args.output, drop.render(result))
        return 0
    except (OSError, KeyError, TypeError, ValueError, RecursionError):
        print(f'V12 checkout review refused at {step}. Check inputs and use a new output path.',
              file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
