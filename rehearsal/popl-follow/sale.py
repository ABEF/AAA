"""Rebuild both guarded plans and verify each proposed mint before its isolated call."""
from pathlib import Path
import sys
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'popl-integration'))
from bundle import admit, sources, need, sha
root = Path(sys.argv.pop()).resolve(strict=True)
release = admit(root)
from zzz_ops import opensea_drop as drop, deployment_plan as d
import keeper, frontend_api, indexer
sys.path.insert(0,str(HERE.parent/'v12-sale-content'))
import checkout as c

need(d.capsule_profile(root) == d.GUARDED_BUILD_PROFILE, 'Guarded sources required')
reviews = []


def review(m, phase, buyer, qty, tx, timestamp):
    label = ('team','allowlist','public')[phase-1]
    unsigned = dict(tx, value=str(int(tx['value'],16)), chain_id='4663')
    intent = dict(caller=tx['from'], minter=buyer, phase=label, quantity=str(qty),
                  review_timestamp=str(timestamp))
    proposal = dict(schema=1, manifest=m, intent=intent, unsigned_transaction=unsigned)
    checked = drop.review_mint(proposal, source_capsule=root)
    need(checked['transaction_matches_reviewed_intent'] and not checked['calldata_modified']
         and checked['unsigned_transaction']==unsigned and checked['recipient']==buyer and
         int(checked['gross_native_value_wei']) == qty*(0 if phase==1 else 5*10**16), 'Intent')
    reviews.append(dict(stage=label, review=checked['review_hash'], plan=checked['manifest_sha256'],
                        calldata=checked['calldata_sha256'], gross=unsigned['value'], quantity=qty))


if __name__ == '__main__':
    args = c.screen.parser().parse_args()
    args.source_capsule = root
    sources(root)
    c.run(args, review=review)
    sources(root)
    sale = json.loads((args.output/'SALE.json').read_bytes())
    need({r['plan'] for r in reviews} == {sale['plan_sha256'],sale['reduced_capacity_plan_sha256']}
         and [r['gross'] for r in reviews] == [r['gross_wei'] for r in sale['positive_branches']],
         'Reviewed and simulated branches differ')
    c.record(args.output/'result.json',dict(release=release,sale=sale,synthetic_reviews=reviews))
    print('Reviewed',len(reviews),'successful branches,',len(sale['rollback_checks']),'refusals')
