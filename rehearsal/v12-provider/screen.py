"""Finite Robinhood V12 wallet wire controls. No contract or load qualification."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from types import SimpleNamespace
import urllib.error
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from frontend_api import canonical_cache, summary_batch, wallet_rpc_batch
from zzz_ops.abi import calldata, keccak256
from zzz_ops.errors import RemoteRPCError, RpcError
from zzz_ops.rpc import Rpc
from zzz_ops.work_budget import BudgetedRPC, checkpoint, expire_at, request_scope

PROVIDERS = {'pinax': 'https://robinhood.rpc.pinax.network',
             'robinhood': 'https://rpc.mainnet.chain.robinhood.com'}
# Public plans with insufficient rates, batching or archive access. Only
# sample four headers, never send a costly helper, log or historical state read.
HEADER_ONLY = {
    'publicnode': 'https://robinhood-rpc.publicnode.com',
    'blockmachine': 'https://rpc-robinhood.blockmachine.io',
    'nodeflare': 'https://rpc.nodeflare.app/robinhood/public',
    'drpc': 'https://robinhood.drpc.org',
    'blockreq': 'https://robinhood-mainnet-rpc.blockreq.com/v1/rpc/public',
    'swiftnodes': 'https://rpc.swiftnodes.io/rpc/robinhood',
    'tatum': 'https://robinhood-mainnet.gateway.tatum.io',
}
CHAIN = 4663
GENESIS = '0xaad15f3d702aaea00caf3e9bb56395efe9127bc3b31b24921abf1eee3409305c'
# Preserved v12-operations-20261213/DEPENDENCIES.json. One deep-state control only.
PAST = (0x81882c8, '0xc1fcff56dcbdd58f4fe2419e405e0916a6cbfdbeeee283b8a71c4f090e73b1f0', 0x6b1c65e7)
ZZZ = '0x7dbf38976f6d3b9c529e7d9484a71898b409ee6a'
WRAPPED = '0x0bd7d308f8e1639fab988df18a8011f41eacad73'
# Public control contracts from verify-hookless-pool.py and v12-operations/RPC.json.
# None of them is a V12 deployment or an adopted venue.
PINS = {
    ZZZ: '3d5ba33c3a94f655c16348011ff2c72f6ce8085239454ce4a6c4bf284e84a597',
    WRAPPED: '5706be52f64875fee65a2cec0d80e47a23d8793cbe85d214b48445e2d05f5353',
    '0xf3334192d15450cdd385c8b70e03f9a6bd9e673b': '7d9c591e0956fd89d98feb4ffcfe8bf1f7a62bd485edd979fa21d104b49878a6',
    '0x58daec3116aae6d93017baaea7749052e8a04fa7': 'c873e135dc9aaec88489cfbad146b4cb49d6a32e0d80326377784b7ba17670b2',
    '0x8366a39cc670b4001a1121b8f6a443a643e40951': 'bd3881180b547f5fe817545743cfb4343e96b1bc6640dcd70c106b0066e95626',
    '0x000000000022d473030f116ddee9f6b43ac78ba3': '5208783f52488f7d3493e5e38311ab707c1d75457fe472a19b0b4d57d66a7fca',
    '0x00005ea00ac477b1030ce78506496e8c2de24bf5': '53e4b9339cf624803c9a7d0195576cca5b917920813508d86b3eb93dcbabeb5c',
}
ROLES = ('nft', 'vault', 'royalties', 'rewards')
MODULES = tuple(f'0x{x:040x}' for x in (100, 3, 2, 108))
IDS = (1, 2, 3)
MAX_SECONDS = 120
MIN_INTERVAL = 1.5


class Refused(Exception):
    """Only fixed local labels may enter the public receipt."""


def require(ok, label):
    if not ok:
        raise Refused(label)


def header(value):
    def quantity(key):
        raw = value[key]
        require(type(raw) is str and re.fullmatch('0x(?:0|[1-9a-f][0-9a-f]{0,15})', raw), 'quantity')
        return int(raw, 16)

    require(type(value) is dict and re.fullmatch('0x[0-9a-f]{64}', value['hash'])
            and int(value['hash'], 16) != 0, 'header')
    return quantity('number'), value['hash'], quantity('timestamp')


def selector(block):
    return {'blockHash': block[1], 'requireCanonical': True}


def expected_summary():
    """Independent byte oracle. SHA256/RIPEMD160 return data, ArbSys/GasInfo refuse.
    Empty status includes one skipped ordinal lookup per ID. No NFT data here.
    """
    def word(v):
        return v.to_bytes(32, 'big')

    args = b''.join(word(v) for v in (100, 3, 2, 108, 160, 3, 1, 2, 3))
    raw = keccak256(b'POPL_WALLET_STATIC_SUMMARY_BATCH_V1') + word(CHAIN) + keccak256(args) + word(30)
    for i in IDS:
        raw += bytes(3 * 96)
        for signature in ('weightOf(uint256)', 'nftStatus(uint256)', 'nftBucket(uint256)',
                          'sharesOf(uint256)', 'claimable(uint256,address)'):
            data = keccak256(signature.encode())[:4] + word(i)
            if signature.startswith('claimable'):
                raw += bytes(2 * 96)
                data += word(0)
            alg = 'sha256' if signature.startswith(('weightOf', 'claimable')) else 'ripemd160'
            raw += word(1) + hashlib.new(alg, data).digest().rjust(32, b'\0') + word(0)
    return '0x' + raw.hex()


def check_summary(rpc, block):
    proxy = SimpleNamespace(rpc=rpc, chain=CHAIN, contracts={
        role: SimpleNamespace(address=target) for role, target in zip(ROLES, MODULES, strict=True)})
    with canonical_cache.scope(proxy):
        require(summary_batch.prefetch_accounts(proxy, selector(block), IDS) == 1, 'summary_count')
        require(all(summary_batch._account_cached(proxy, selector(block), MODULES, i) for i in IDS),
                'summary_capture')


def check_group(client, block):
    # Seven pinned positive controls and nine intentionally absent token addresses.
    # An error envelope must never stand in for the expected empty code.
    targets = [*PINS, *(f'0x{i:040x}' for i in range(0xf001, 0xf00a))]
    codes = wallet_rpc_batch.read(client, [('eth_getCode', [a, selector(block)]) for a in targets],
                                  token_health=True)
    for target, code in zip(targets, codes, strict=True):
        if target in PINS:
            require(code and keccak256(bytes.fromhex(code[2:])).hex() == PINS[target], 'code_pin')
        else:
            require(code is None, 'empty_control')


def check_decimals(client, block):
    calls = [('eth_call', [{'to': a, 'data': calldata('decimals()')}, selector(block)])
             for a in (ZZZ, WRAPPED)]
    require(wallet_rpc_batch.read(client, calls) == (f'0x{18:064x}',) * 2, 'decimals')


def check_height(rpc, block):
    tx = {'to': MODULES[0], 'data': calldata('arbBlockNumber()')}
    require(rpc.call('eth_call', [tx, selector(block)]) == f'0x{block[0]:064x}', 'wrong_height')


def check_missing(rpc, method):
    item = ZZZ if method == 'eth_getCode' else {'to': ZZZ, 'data': calldata('decimals()')}
    try:
        rpc.call(method, [item, {'blockHash': '0x'+'ff'*32, 'requireCanonical': True}])
    except RpcError as exc:
        error = exc.__cause__
        if isinstance(error, RemoteRPCError) and error.reason == 'unavailable_block' and error.method == method:
            return
        raise
    raise Refused('unknown_hash_accepted')


def private_endpoint(path):
    """Single local file, restricted to this Unix account. Never return an error body."""
    import os
    import stat
    import urllib.parse
    try:
        # Nonblocking stops a substituted FIFO from hanging startup.
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                    or stat.S_IMODE(info.st_mode) not in (0o400, 0o600)
                    or info.st_nlink != 1 or not 1 <= info.st_size <= 4096):
                raise ValueError
            raw = os.read(fd, 4097)
        finally:
            os.close(fd)
        url = raw.decode('ascii').removesuffix('\n')
        parsed = urllib.parse.urlsplit(url)
        if (len(raw) != info.st_size or not re.fullmatch(r'https://[!-~]+', url)
                or not parsed.hostname or parsed.username is not None or parsed.fragment
                or parsed.port not in (443, None) or '\\' in url):
            raise ValueError
        return url
    except (AttributeError, OSError, TypeError, ValueError):
        raise Refused('private_endpoint_unavailable') from None


def grouped_control(client, block, kind):
    """Use the exact new transport. Precompiles supply verifiable values, never NFT balances."""
    from frontend_api import read_batch
    summary = kind == 'summary'
    helper = summary_batch if summary else read_batch
    modules = MODULES if summary else tuple(f'0x{x:040x}' for x in (2, 3, 100, 108))
    ids = tuple(range(1, helper.MAX_IDS + 1))
    tokens = tuple(f'0x{x:040x}' for x in (0, 20, 21, 22))
    assets = () if summary else (tokens[:2], tokens)
    rows = wallet_rpc_batch.read_helpers(client, selector(block), kind, modules, ids, *assets)
    chunks = [ids[i:i+3] for i in range(0, len(ids), 3)]
    digest = hashlib.sha256()
    for (raw, args, got), expected in zip(rows, chunks, strict=True):
        require(got == expected and args == helper._arguments(modules, expected, *assets), 'helper_inputs')
        parsed = helper._parse(raw, modules, expected, *assets, args, CHAIN)
        require(len(parsed) == len(expected)*(9 if summary else 15), 'helper_rows')
        for target, data, value in parsed:
            addr = int(target, 16)
            if addr in (100, 108):
                require(value is None, 'expected_refusal')
            else:
                alg = {2: 'sha256', 3: 'ripemd160'}[addr]
                body = hashlib.new(alg, bytes.fromhex(data[2:])).hexdigest().rjust(64, '0')
                require(value == '0x'+body, 'precompile_mismatch')
        digest.update(bytes.fromhex(raw[2:]))
    return digest.hexdigest()


def check_height_decimals(client, block):
    """Keep live/old data distinct, corroborate each height within that same group."""
    at = selector(block)
    rows = [('eth_call', [{'to': target, 'data': calldata(sig)}, at]) for target, sig in
            ((MODULES[0], 'arbBlockNumber()'), (ZZZ, 'decimals()'), (WRAPPED, 'decimals()'))]
    require(wallet_rpc_batch._send(client, rows) ==
            tuple(f'0x{x:064x}' for x in (block[0], 18, 18)), 'height_or_decimals')


def check_royalties(client, block):
    """Three fixed initcodes over SHA-256. No account data or state overrides."""
    from frontend_api import royalty_batch as reader
    target = MODULES[2]
    assets = (reader.ZERO, *(f'0x{i:040x}' for i in range(64, 0, -1)))
    args = [reader._arguments(target, mode, 65, assets if mode else ()) for mode in range(3)]
    calls = [('eth_call', [dict(value='0x0', gas=hex(24_000_000),
                                 data='0x'+(reader._creation()+a).hex(), **{'from': reader.ZERO}),
                            selector(block)]) for a in args]
    rows = wallet_rpc_batch._send(client, calls, lengths=(2208, 6368, 6368))
    digest = hashlib.sha256()
    for mode, raw in enumerate(rows):
        signatures = (('assets(uint256)',) if mode == 0 else
                      ('allocationCursor(address)', 'eligibleCount(address)' if mode == 1
                       else 'effectiveEligibleCount(address)', 'eligibleWeight(address)'))
        selectors = tuple(keccak256(sig.encode())[:4] for sig in signatures)
        expected = tuple('0x'+hashlib.sha256(prefix+v.to_bytes(32, 'big')).hexdigest()
                         for v in (range(65) if not mode else (int(a,16) for a in assets))
                         for prefix in selectors)
        require(reader._parse(raw, args[mode], CHAIN, len(expected)) == expected, 'royalty_precompile')
        digest.update(bytes.fromhex(raw[2:]))
    return digest.hexdigest()


def check_log(rpc):
    """One indexed historic event from the existing reviewed pool control."""
    core = '0x8366a39cc670b4001a1121b8f6a443a643e40951'
    pool = '0x501122bfd256e408a63bddad901cc19a2512d74b2006f0474a3cf480e94afe1b'
    tx = '0x0752dc07e3eb6007b548ec58acdc273bdd6670762ce8f2789a40e64d1c46cd04'
    height = hex(65181311)
    topic = '0x'+keccak256(b'Initialize(bytes32,address,address,uint24,int24,address,uint160,int24)').hex()
    rows = rpc.call('eth_getLogs', [dict(address=core, fromBlock=height, toBlock=height, topics=[topic, pool])])
    require(type(rows) is list and len(rows) == 1 and type(rows[0]) is dict, 'log_count')
    row = rows[0]
    require(row.get('blockNumber') == height and row.get('transactionHash') == tx and
            row.get('address') == core and row.get('removed') is False and
            row.get('topics') == [topic, pool, '0x'+'0'*64, '0x'+'0'*24+ZZZ[2:]] and
            re.fullmatch('0x[0-9a-f]{320}', row.get('data', '')) and
            row['data'][2:194] == ''.join(f'{v:064x}' for v in (10020,200,0)) and
            re.fullmatch('0x[0-9a-f]{64}', row.get('blockHash', '')) and
            int(row['blockHash'], 16) != 0, 'log_identity')
    return row['blockHash']


def screen(name, *, endpoint_file=None, proofs=False, wallet=False, transport=False):
    require(type(transport) is bool and (not transport or wallet and name in ('pinax','private')),
            'transport_profile')
    private = name == 'private'
    sample = name in HEADER_ONLY
    require(not (wallet and proofs or sample and (wallet or proofs)), 'invalid_profile')
    require(private == (endpoint_file is not None), 'private_endpoint_required')
    endpoint = private_endpoint(endpoint_file) if private else (HEADER_ONLY if sample else PROVIDERS)[name]
    client = Rpc([endpoint], CHAIN, timeout=5, retries=1)
    if private or sample or wallet:
        from zzz_ops.rpc import _RejectRedirects
        client._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _RejectRedirects())
        client._opener.addheaders = [('User-Agent', 'PoPL-Wallet-Reviewer/1.0')]
    rpc = BudgetedRPC(client)
    posts, checks = [], {}
    result = dict(provider=name, chain_expected=CHAIN, started_unix=int(time.time()), posts=posts,
                  checks=checks, controls_passed=False, full_wallet_qualified=False, production_approved=False)
    if sample:
        result.update(profile='headers_only', sample_passed=False)
    elif wallet:
        result['profile'] = 'wallet_ledger'
    start = time.monotonic()
    session = None
    read_http = client._read_http
    if transport:
        import threading
        from frontend_api.wallet_http import WalletHTTP
        session = WalletHTTP(client, require_chain_on_open=True)
        read_http = session.read
        result.update(profile='wallet_transport', regional_capacity_qualified=False,
                      persistent_sample_passed=False)
    last = None
    stage = 'initial'
    anchor = None
    oracle = expected_summary()

    def observed(url, body):
        nonlocal last
        require(url == endpoint and len(posts) < (8 if sample else 32), 'post_limit')
        decoded = json.loads(body)
        rows = decoded if isinstance(decoded, list) else [decoded]
        method = rows[0]['method']
        allowed = ('eth_chainId', 'eth_getBlockByNumber')
        if not sample:
            allowed += ('eth_call', 'eth_getCode')
        if wallet and stage == 'archived_event':
            allowed += ('eth_getLogs',)
        require(method in allowed and (not sample or type(decoded) is dict)
                and 1 <= len(rows) <= 16 and all(r['method'] == method for r in rows), 'method')
        if last is not None:
            wait = last + MIN_INTERVAL - time.monotonic()
            if wait > 0:
                time.sleep(wait)
        checkpoint()
        if session is not None:
            # Observation only. No injected sockets, alternate client or transport retry.
            owner = threading.current_thread()
            before = session._lanes.get(owner, (None, None))[1]
        last = time.monotonic()
        post = dict(stage=stage, method=method, rows=len(rows), offset_ms=round((last-start)*1000, 3))
        if wallet or sample:
            post.update(sent_bytes=len(body), batch=isinstance(decoded,list))
        posts.append(post)
        try:
            raw = read_http(url, body)
        except urllib.error.HTTPError as error:
            post['http_error'] = error.code
            raise Refused('http_refusal') from None
        finally:
            post['ms'] = round((time.monotonic()-last)*1000, 3)
        if session is not None:
            after = session._lanes.get(owner, (None, None))[1]
            post['retained'] = after is not None
            post['reused'] = before is not None and after is before
        post['bytes'] = len(raw)
        if isinstance(decoded, list):
            require(len(raw) <= 1024*1024, 'group_size')
            replies = json.loads(raw)
            require(type(replies) is list and all(type(r) is dict and 'result' in r and 'error' not in r
                                                  for r in replies), 'group_refusal')
            if method == 'eth_getCode':
                require(sum(r['result'] == '0x' for r in replies) == 9, 'absent_code')
        if stage == 'summary' and method == 'eth_call':
            require(json.loads(raw).get('result') == oracle, 'summary_bytes')
            post['result_sha256'] = hashlib.sha256(bytes.fromhex(oracle[2:])).hexdigest()
        return raw  # Unaltered. Stock parser, identity and deadline checks still apply.

    client._read_http = observed

    def step(label, action, *, diagnostic=False):
        nonlocal stage
        stage = label
        with request_scope():
            expire_at(start + MAX_SECONDS, time.monotonic)
            if anchor:
                expire_at(anchor[2] + MAX_SECONDS, time.time)
            try:
                value = action()
            except RpcError as exc:
                cause = exc.__cause__
                if not isinstance(cause, RemoteRPCError):
                    raise
                checks[label] = cause.reason
                # Only continue after explicit unsupported/missing historical state.
                if not diagnostic or cause.reason not in ('unavailable_block', 'invalid_params'):
                    raise
                return None
        checks[label] = 'pass'
        return value

    def numbered(number, expected=None):
        h = header(rpc.call('eth_getBlockByNumber', [number, False]))
        require(number == 'latest' or h[0] == int(number, 16), 'height')
        require(expected is None or expected == h, 'anchor_changed')
        return h

    try:
        genesis = step('genesis', lambda: numbered('0x0'))
        require(genesis[1] == GENESIS, 'genesis_hash')
        tip = step('latest', lambda: numbered('latest'))
        anchor = step('anchor', lambda: numbered(hex(tip[0] - 11)))
        require(0 <= time.time()-tip[2] and anchor[2] <= tip[2], 'clock')
        result.update(anchor=anchor, initial_tip=tip)
        if not sample:
            if wallet:
                step('height_decimals', lambda: check_height_decimals(client, anchor))
                result['royalty_group_sha256'] = step('royalty_group', lambda: check_royalties(client, anchor))
            else:
                step('height', lambda: check_height(rpc, anchor))
            if proofs or private or wallet:
                result['summary_group_sha256'] = step('summary_group', lambda: grouped_control(client, anchor, 'summary'))
            else:
                step('summary', lambda: check_summary(rpc, anchor))
            step('group16', lambda: check_group(client, anchor))
            if not wallet:
                step('decimals', lambda: check_decimals(client, anchor))
            step('missing_call', lambda: check_missing(rpc, 'eth_call'), diagnostic=not wallet)
            step('missing_code', lambda: check_missing(rpc, 'eth_getCode'), diagnostic=not wallet)
            require(anchor[2]-PAST[2] >= 86400, 'history_depth')
            step('old_header', lambda: numbered(hex(PAST[0]), PAST))
            if wallet:
                step('old_height_decimals', lambda: check_height_decimals(client, PAST))
            else:
                step('old_height', lambda: check_height(rpc, PAST), diagnostic=True)
            if proofs or private or wallet:
                result['earnings_group_sha256'] = step('earnings_group', lambda: grouped_control(client, PAST, 'earnings'))
            if private or wallet:
                step('old_group16', lambda: check_group(client, PAST))
            if wallet:
                result['event_block_hash'] = step('archived_event', lambda: check_log(rpc))
            elif private or not proofs:
                step('old_decimals', lambda: check_decimals(client, PAST))
            step('recheck', lambda: numbered(hex(anchor[0]), anchor))
        final = step('final_tip', lambda: numbered('latest'))
        result['final_tip'] = final
        require(final[0] >= tip[0] and tip[2] <= final[2] <= time.time() and
                (final[0] != tip[0] or final == tip), 'tip_regression')
        require(all(v == 'pass' for v in checks.values()), 'partial_controls')
        result['sample_passed' if sample else 'controls_passed'] = True
    except Exception as exc:
        result['stopped_at'] = stage
        result['failure'] = str(exc) if isinstance(exc, Refused) else type(exc).__name__
    finally:
        if session is not None:
            session.close()
    result['elapsed_s'] = round(time.monotonic()-start, 6)
    if anchor:
        result['final_age_s'] = round(time.time()-anchor[2], 6)
        if not (0 <= result['final_age_s'] < MAX_SECONDS and result['elapsed_s'] < MAX_SECONDS):
            result.update(controls_passed=False, failure='expired')
            if sample:
                result['sample_passed'] = False
    if session is not None:
        # Keep wire compatibility, observed persistence and capacity as
        # separate claims. A partial reply can never qualify this sample.
        reused = sum(p.get('reused', False) for p in posts)
        result['reused_posts'] = reused
        result['persistent_sample_passed'] = bool(
            result['controls_passed'] and len(checks)==16 and len(posts)==32 and reused==31
            and all(p['retained'] for p in posts[:-1]))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('provider', choices=(*PROVIDERS, *HEADER_ONLY, 'private'))
    parser.add_argument('--endpoint-file', type=Path, help='Private Linux HTTPS endpoint file, no URL on command line')
    parser.add_argument('--proofs', action='store_true', help='Exercise the new grouped helpers')
    parser.add_argument('--wallet', action='store_true', help='V12 ledger, summary, earnings and archive controls')
    parser.add_argument('--transport', action='store_true',
                        help='Use the V12 direct TLS reader for --wallet on Pinax or an approved private endpoint')
    args = parser.parse_args()
    try:
        receipt = screen(args.provider, endpoint_file=args.endpoint_file, proofs=args.proofs, wallet=args.wallet, transport=args.transport)
    except Exception:
        raise SystemExit('Provider setup refused. Check endpoint file permissions and format.') from None
    print(json.dumps(receipt, sort_keys=True))
    if args.transport:
        raise SystemExit(0 if receipt['persistent_sample_passed'] else 1)
    raise SystemExit(0 if receipt['controls_passed'] or receipt.get('sample_passed') else 1)
