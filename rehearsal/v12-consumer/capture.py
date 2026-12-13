"""Create new controlled Projection responses for the separate unsigned JS consumer.
No HTTP service, external endpoint, deployed contract, signing or wallet is used.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/"rehearsal/v12-backend"), str(ROOT)]
from rpc import _Lab
from run import build_prefix, require
from tests_python.test_exact_lp_profile7 import Fresh7API
from frontend_api.service import Projection


def generate(folder):
    folder.mkdir(exist_ok=False)
    case = unittest.TestCase()
    try:
        # The URL is only part of the schema. All calls use the injected fixture.
        lab = _Lab(folder,False,Fresh7API(case),"http://127.0.0.1:1")
        build_prefix(lab,folder)
        lab.finalize()
        started = time.monotonic()
        stamp = lab.history.timestamp(99)
        r = Projection(lab.config,lab.rpc)
        wallet, = set(lab.owners.values())
        ids = sorted(lab.owners)
        digest = hashlib.sha256(json.dumps({k:v for k,v in lab.config.items() if k != 'rpc_urls'},
                        sort_keys=True,separators=(',',':')).encode()).hexdigest()
        pin = dict(chain=31337, configuration=digest, nft=lab.c['nft'], owner=wallet,
                   confirmations=lab.config["confirmations"], maxAgeSeconds=lab.config["max_block_age_seconds"],
                   assets=sorted([dict(address=x["address"],symbol=x["symbol"],decimals=x["decimals"])
                                  for x in lab.config["assets"]],key=lambda x:x["address"]))
        require(len(ids)==1000 and len(pin['assets'])==66 and pin['maxAgeSeconds']==120,"Scope")
        responses = {}
        def get(path, result):
            raw = json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
            require(len(raw)<=1<<20 and path not in responses, "Bounded responses")
            require(time.monotonic()-started < 120 and 0 <= time.time()-stamp < 120, "Fresh responses")
            responses[path] = result
        get("/v1/protocol",r.protocol())
        prefix = f"/v1/wallets/{wallet}"
        get(prefix+"/summary-all/99",r.wallet_summary_all(wallet,99))
        for offset in range(0,66,4):
            get(prefix+f"/aggregate/99/{offset}",r.wallet_aggregate(wallet,99,offset))
        block = lab.history.hash(99)
        for token in ids[:8]:
            path = f"/v1/nfts/{token}"
            get(path+"/at/99/"+block,r.nft_at(str(token),99,block))
            get(path+"/earnings/at/99/"+block,r.earnings_at(str(token),99,block))
        require(len(responses)==35, "Incomplete response set")
        expected = dict(ids=list(map(str,ids)), totalWeight=sum(lab.history.weights.values()),
                        cards=[[str(t),lab.history.ids.index(t)+1,lab.history.weights[t]] for t in ids[:8]],
                        royaltyAssets=list(lab.history.royalties),lpAssets=list(lab.history.pair))
        raw=json.dumps(dict(pin=pin, responses=responses, startedAt=stamp, expected=expected),
                       sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        with (folder/"private.json").open("xb") as f:
            f.write(raw)
        print("Fixed responses",len(responses),len(raw),hashlib.sha256(raw).hexdigest())
    finally:
        case.doCleanups()


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output",type=Path,required=True)
    generate(cli.parse_args().output.resolve())
