"""V12 local SeaDrop simulations. No checkout provider, deployment, sealing or send methods."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import content
from content import screen, need, record
import seed
from fixture import load, number, keccak256
from maintenance import data, project
from measure import walk
from zzz_ops import opensea_drop as drop, deployment_plan as d, preseal_plan

PRICE = 5 * 10**16
UNIT_FEE = PRICE * 250 // 10000
END = 1796862479
START = END - 299
TEAM = 1
ALLOW = 2
PUBLIC = 3
CAP = 12_000_000  # explicit simulation bound only
addr = lambda i: f"0x{i:040x}"
PAYER, TEAM_USER, ALLOW_USER, BUYER, OTHER = (addr(i) for i in range(100000,100005))
FEE, CREATOR = addr(65261), addr(41122)


def plan(a, capsule, reduced):
    request = dict(schema=1, chain_id="4663", nft_contract=a["nft"], seadrop=d.SEADROP,
        seadrop_runtime_keccak256=d.SEADROP_HASH, creator_payout_address=CREATOR,
        fee_recipient=FEE, fee_bps="250", mint_price_wei=str(PRICE), max_batch="4",
        public_wallet_limit="4", allowed_payers=[PAYER],
        team_allocation="998" if reduced else "20", allowlist_allocation="2" if reduced else "500",
        team=[dict(address=TEAM_USER, quantity="20")],
        allowlist=[ALLOW_USER] + [addr(i+101000) for i in range(1 if reduced else 499)],
        release_unused_team_to_public=False, review_notes_sha256=d.sha(b"V12 sale accounting rehearsal only"),
        source_sha256=drop.source_identity(source_capsule=capsule))
    for i, stage in enumerate(("team","allowlist","public")):
        request[stage+"_window"] = dict(start=str(START+i*100), end=str(START+i*100+99))
    return drop.prepare(request, source_capsule=capsule)


def mint(m, phase, buyer, qty, payer=None, gross=None, fee=FEE):
    terms = [number(m["request"]["nft_contract"]), number(fee), number(buyer) if payer else 0, qty]
    if phase == PUBLIC:
        raw = data(drop.PUBLIC_MINT, *terms)
    else:
        row, = [r for r in m["proofs"] if r["minter"] == buyer]
        fields = [int(row["mint_params"][f]) for f in drop.PARAM_FIELDS]
        proof = [number(h) for h in row["proof"]]
        raw = data(drop.ALLOWLIST_MINT, *terms, *fields, 13*32, len(proof), *proof)
    value = gross if gross is not None else (PRICE * qty if phase != TEAM else 0)
    return dict(to=d.SEADROP, data=raw, value=hex(value), **{"from": payer or buyer})


def trace(node, tx, state, expect, refused=None, late=None):
    need("to" in tx and tx["data"][:10] != data("seal()"), "No creation or seal")
    request = {**tx, "gas": hex(CAP)}
    def capture(tracer, options):
        return node.call("debug_traceCall", request, "latest",
                         dict(tracer=tracer,tracerConfig=options,stateOverrides=state,timeout="20s"))
    calls = capture("callTracer", {"withLog":True})
    diff = capture("prestateTracer", {"diffMode":True})
    if refused is not None:
        need(calls.get("error") and set(diff["post"]) <= {tx["from"]}
             and set(diff["pre"]) <= set(diff["post"])
             and set(diff["post"].get(tx["from"], {})) <= {"nonce"}, expect + " must roll back")
        if late:
            need(any(c.get("to")==late and c.get("error") for c in walk(calls)), expect+" receiver")
        refused[expect] = calls.get("output", "0x")[:10]
        return
    need(not calls.get("error") and calls.get("output","0x") == "0x",
         expect + " refused " + calls.get("output","0x")[:10])
    need(node.call("eth_call", request, "latest", state) == "0x", "Call mismatch")
    return project(node, state, diff), calls


def run(o, *, review=None):
    ctx, info, _, _ = screen.state(o)
    a = ctx["contracts"]
    def view(state, role, sig, *values):
        r = node.call("eth_call", dict(to=a[role],data=data(sig,*values)), "latest",state)
        need(len(r)==66, "One-word getter " + sig)
        return number(r)
    def tick(stamp, phase, state):
        node.call("evm_setNextBlockTimestamp",stamp)
        node.call("evm_mine")
        need(number(node.head()["timestamp"]) == stamp and
             view(state,"seadrop_mint","currentPhase()")==phase,"Stage clock")
    art = d.Artifacts(build_profile=d.capsule_profile(o.source_capsule),source_capsule=o.source_capsule)
    abi = preseal_plan._ABI(art)
    names = {role:name for role,name,_ in d.TOP}
    def setup(m):
        state = {actor:{"balance":hex(10**18)} for actor in (PAYER,TEAM_USER,ALLOW_USER,BUYER,OTHER)}
        actions = [
            ("nft", "setMintPaused", [True]),
            ("seadrop_mint","configure",[m["mint_config"],str(PRICE),m["review_hash"]]),
            ("nft","updatePublicDrop",[d.SEADROP,m["public_drop"]]),
            ("nft","updateAllowList",[d.SEADROP,dict(merkleRoot=m["allowlist_root"],publicKeyURIs=[],
                                                    allowListURI="ar://"+"A"*43+"/fixture/")]),
            ("nft","updatePayer",[d.SEADROP,PAYER,True]),
            ("nft","setMintPaused",[False])]
        for role, name, args in actions:
            payload = abi.encode(names[role], name, args)[1]
            state, _ = trace(node,{"from":governor,"to":a[role],"data":payload},state,name)
        return state
    def balance(state, who):
        if "balance" in state.get(who,{}):
            return number(state[who]["balance"])
        return number(node.call("eth_getBalance", who, "latest"))
    def issue(m, state, phase, buyer, qty, first, payer=None):
        tx = mint(m, phase, buyer, qty, payer)
        if review is not None:
            review(m, phase, buyer, qty, tx, number(node.head()["timestamp"]))
        result, calls = trace(node, tx, state, "stage " + str(phase))
        gross = 0 if phase==TEAM else qty*PRICE
        fee = 0 if phase==TEAM else qty*UNIT_FEE
        for who, change in [(tx["from"],-gross),(FEE,fee),(CREATOR,gross-fee),
                            (d.SEADROP,0),(a["nft"],0),(a["royalties"],0),(a["vault"],0)]:
            need(balance(result,who)-balance(state,who)==change, "Actual net balance delta")
        last = first + qty - 1
        need(view(result,"nft","mintedCount()")==view(result,"seadrop_mint","totalMinted()")==last
             and view(result,"seadrop_mint","phaseMinted(uint8)",phase) ==
                 view(state,"seadrop_mint","phaseMinted(uint8)",phase)+qty, "Counters")
        for ordinal in range(first,last+1):
            token = view(result,"nft","tokenAtOrdinal(uint256)",ordinal)
            need(token and view(result,"nft","ownerOf(uint256)",token)==number(buyer)
                 and view(result,"nft","mintOrdinalOf(uint256)",token)==ordinal
                 and view(result,"nft","traitsReady(uint256)",token)==1
                 and view(result,"nft","mintStageOf(uint256)",token)==phase
                 and view(result,"royalties","weightOf(uint256)",token)==0
                 and view(result,"vault","sharesOf(uint256)",token)==0, "Dormant issuance")
        paid.append(dict(stage=phase,first=first,quantity=qty,delegated=bool(payer),
                         gross_wei=str(gross),fee_wei=str(fee),creator_wei=str(gross-fee)))
        return result

    o.output.mkdir(exist_ok=False)
    m, small = [plan(a,o.source_capsule, flag) for flag in (False,True)]
    paid, failures = [], {}
    with screen.lab.Lab(o.anvil,o.population/"private-genesis.json",o.output/"node",seed.INITIAL_TIME) as node:
        need(node.genesis==info["genesis"] and screen.lab.identities(node,ctx,info["runtime_keccak"])==
             info["external"] and a["seadrop"]==d.SEADROP and
             screen.lab.digest(bytes.fromhex(node.call("eth_getCode",d.SEADROP,"latest")[2:]))==d.SEADROP_HASH,
             "Guarded genesis or SeaDrop identity")
        governor = addr(view({},"access","governance()"))
        need(view({},"nft","mintedCount()")==0 and view({},"royalties","mintEnd()")==END,
             "Expected pre-mint")
        for actor in (PAYER,TEAM_USER,ALLOW_USER,BUYER,OTHER,CREATOR,FEE):
            need(node.call("eth_getCode",actor,"latest")=="0x" and actor not in a.values(), "Fixture address")
        first, reduced = setup(m), setup(small)
        def reject(label,state,tx,receiver=None):
            trace(node, tx, state, label, failures,receiver)
        team = mint(m,TEAM,TEAM_USER,2)
        allow = mint(m,ALLOW,ALLOW_USER,1,PAYER)
        public = mint(m,PUBLIC,BUYER,1)
        tick(START-1,0,first)
        reject("early-team",first,team)
        tick(START,TEAM,first)
        reject("paid-team",first,{**team,"value":"0x1"})
        reject("invalid-proof",first,{**team,"data":team["data"][:-64]+"0"*64})
        second = issue(m,first,TEAM,TEAM_USER,2,1)
        tick(START+99,TEAM,second)
        issue(m,first,TEAM,TEAM_USER,1,1)
        reject("early-allow",second,allow)
        tick(START+100,ALLOW,second)
        reject("expired-team",second,team)
        reject("unapproved-payer",second,{**allow,"from":OTHER})
        for delta in (-1,1):
            reject("allow-price"+str(delta),second,{**allow,"value":hex(PRICE+delta)})
        third = issue(m,second,ALLOW,ALLOW_USER,1,3,PAYER)
        reject("second-allow",third,allow)
        tick(START+199,ALLOW,third)
        issue(m,second,ALLOW,ALLOW_USER,1,3)
        reduced = issue(small,reduced,ALLOW,ALLOW_USER,1,1)
        reject("early-public",third,public)
        tick(START+200,PUBLIC,third)
        reject("expired-allow",second,allow)
        for delta in (-1,1):
            reject("public-price"+str(delta),third,{**public,"value":hex(PRICE+delta)})
        reject("wrong-recipient",third,mint(m,PUBLIC,BUYER,1,fee=OTHER))
        reject("cumulative-limit",third,mint(m,PUBLIC,TEAM_USER,3))
        reject("nonreceiver",third,mint(m,PUBLIC,a["zzz"],1,PAYER),a["zzz"])
        # Restrict failure injection to the two synthetic payout endpoints.
        for label,target in (("fee-rejects",FEE),("creator-rejects",CREATOR)):
            reject(label,{**third,target:{**third.get(target,{}),"code":"0x60006000fd"}},public,target)
        issue(m,third,PUBLIC,TEAM_USER,2,4)
        # With 998 reserved TEAM and 2 allowlist slots, only one unfilled
        # allowlist slot is available for public mint. The second must revert.
        tiny = issue(small,reduced,PUBLIC,BUYER,1,2)
        reject("reserved-team",tiny,mint(small,PUBLIC,OTHER,1),a["seadrop_mint"])
        tick(END,PUBLIC,third)
        final = issue(m,third,PUBLIC,BUYER,4,4)
        tick(END+1,0,final)
        reject("expired-public",final,public)
        for stamp in (END+3599,END+3600,END+3601):
            tick(stamp,0,final)
            need(view(final,"royalties","royaltiesOpen()") == int(stamp>=END+3600), "Opening")
        need(view({},"nft","mintedCount()")==0 and
             node.head()["stateRoot"]==node.call("eth_getBlockByNumber","0x1",False)["stateRoot"],
             "Call overlays persisted")
    record(o.output/"SALE.json",dict(graph_sha256=screen.GRAPH_SHA,seadrop_runtime=d.SEADROP_HASH,
           plan_sha256=d.sha(drop.canonical(m)),reduced_capacity_plan_sha256=d.sha(drop.canonical(small)),
           positive_branches=paid,rollback_checks=failures,opening_checked_offsets_s=[3599,3600,3601],
           fee_bps=250,platform_quote=False,authenticated_checkout=False,production_approved=False,
           submitted_calls=0,deployment=False,sealing=False,
           scope="Synthetic preconfigured genesis. Independent call branches, never sum ordinal or payment counts."))


if __name__ == "__main__":
    cli = screen.parser()
    cli.add_argument("--source-capsule",required=True,type=Path)
    run(cli.parse_args())
