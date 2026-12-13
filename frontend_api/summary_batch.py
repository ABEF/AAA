"""Separate opt-in fixed STATICCALL summary reader.

Constructor-only eth_call seeds exact ordinary getter replies. The consuming
portfolio still authenticates every owner, ordinal, status, custody and amount.
No budget/scope is created, no computed value replaces a getter and a remembered
failure cannot retry around its gas bound. No state persists after the request.
"""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re

from frontend_api.canonical_cache import batch_rpc, cached, grouped, prefetch
from zzz_ops.abi import address, calldata, keccak256
from zzz_ops.work_budget import checkpoint

ZERO = '0x'+'0'*40
MAX_IDS = 15
ACCOUNTS_PER_BATCH = 3
CALL_GAS = 24_000_000
PLAIN_GAS = 50_000
VALUE_GAS = 1_000_000
LP_GAS = 500_000
ROYALTY_GAS = 1_000_000
MAX_INITCODE_BYTES = 49_152
MAX_RETURN_BYTES = 24_576
MAGIC = keccak256(b'POPL_WALLET_STATIC_SUMMARY_BATCH_V1')
# Exact reviewed compilation pins; never supplied by configuration.
SOURCE_SHA256 = '95271a477c13f24c57b51bb219d4d00a11dabcf5fa5fc0c52d9a8d2882a7bb22'
CREATION_SHA256 = 'a04f8b360e0b903e5b337d5179d7cbd077f9a1f3d2c513dcef026b6fbd13cee3'
ARTIFACT_SHA256 = '4caacd244d6318c680b261d1495df7cc8168c0a58ead80427f95712c21507007'
FILES = ('frontend_api/read_batch/WalletSummaryBatch.sol',
         'frontend_api/read_batch/WalletSummaryBatch.json')


def _fail(message):
    from frontend_api.service import ProjectionError
    raise ProjectionError(message)


@lru_cache(maxsize=1)
def _creation():
    """Authenticate fixed public data; no caller-supplied program is admitted."""
    root = Path(__file__).resolve().parents[1]
    try:
        with (root/FILES[0]).open('rb') as handle: source = handle.read(32*1024+1)
        with (root/FILES[1]).open('rb') as handle: raw = handle.read(64*1024+1)
    except OSError:
        _fail('Summary batch source or artifact is unavailable')
    if (len(source)>32*1024 or len(raw)>64*1024 or
            hashlib.sha256(source).hexdigest()!=SOURCE_SHA256 or
            hashlib.sha256(raw).hexdigest()!=ARTIFACT_SHA256):
        _fail('Summary batch source or artifact differs')
    artifact = json.loads(raw)
    encoded = artifact['creation_bytecode']
    if type(encoded) is not str or re.fullmatch(r'0x(?:[0-9a-f]{2})+',encoded) is None:
        _fail('Summary batch artifact is malformed')
    code = bytes.fromhex(encoded[2:])
    if (hashlib.sha256(code).hexdigest()!=CREATION_SHA256 or len(code)>MAX_INITCODE_BYTES or
            artifact['source_sha256']!=SOURCE_SHA256 or artifact['creation_sha256']!=CREATION_SHA256 or
            artifact['compiler']!='0.8.26+commit.8a97fa7a' or
            artifact['kind']!='constructor_only_static_wallet_summary_tool' or
            artifact['normal_F6_graph_changed'] is not False or artifact['deployment_authorized'] is not False):
        _fail('Summary batch compiler binding differs')
    return code


def _word(value):
    return int(value).to_bytes(32,'big')


def _arguments(modules, ids):
    """Canonical ABI(address[4],uint256[]), with no selector/target program."""
    return (b''.join(_word(int(a,16)) for a in modules)+_word(160)+
            _word(len(ids))+b''.join(_word(i) for i in ids))


def _data(signature, identifier, *, native=False):
    if not native:return calldata(signature,identifier)
    return calldata(signature,identifier,'0x'+'0'*39+'1')[:-64]+'0'*64


def _parse(raw, modules, ids, arguments, chain):
    rows = len(ids)*10
    length = 128+rows*96
    if (length>MAX_RETURN_BYTES or type(raw) is not str or len(raw)!=2+length*2 or
            re.fullmatch(r'0x[0-9a-fA-F]+',raw) is None):
        _fail('Summary batch result length or encoding differs')
    result = bytes.fromhex(raw[2:])
    words = [int.from_bytes(result[i:i+32],'big') for i in range(0,len(result),32)]
    if (result[:32]!=MAGIC or words[1]!=chain or result[64:96]!=keccak256(arguments) or words[3]!=rows):
        _fail('Summary batch result identity differs')
    cursor = 4
    entries = []

    def take(target, data, expected_words=1):
        nonlocal cursor
        checkpoint()
        status, first, second = words[cursor:cursor+3]
        cursor += 3
        if status==2:_fail('Summary batch getter ABI differs')
        if status not in (0,1) or status==0 and (first or second) or expected_words==1 and second:
            _fail('Summary batch getter status differs')
        value = None if status==0 else '0x'+''.join(f'{v:064x}' for v in (first,second)[:expected_words])
        entries.append((target,data,value))
        return status,first

    nft,vault,royalties,rewards = modules
    for identifier in ids:
        take(nft,_data('ownerOf(uint256)',identifier))
        status,ordinal = take(nft,_data('mintOrdinalOf(uint256)',identifier))
        if status==1:
            take(nft,_data('tokenAtOrdinal(uint256)',ordinal))
        else:
            skipped = words[cursor:cursor+3];cursor += 3
            if skipped != [0,0,0]:_fail('Summary batch failed ordinal has an unexpected dependent reply')
        take(royalties,_data('weightOf(uint256)',identifier))
        take(vault,_data('nftStatus(uint256)',identifier))
        take(vault,_data('nftBucket(uint256)',identifier))
        take(vault,_data('sharesOf(uint256)',identifier))
        take(nft,_data('currentLPValue(uint256)',identifier),2)
        take(rewards,_data('claimable(uint256,address)',identifier,native=True))
        take(royalties,_data('claimable(uint256,address)',identifier,native=True))
    if cursor!=len(words):_fail('Summary batch result has trailing rows')
    return entries


def _account_cached(p,block,modules,identifier):
    nft,vault,royalties,rewards = modules
    queries = [(nft,_data('ownerOf(uint256)',identifier)),
               (nft,_data('mintOrdinalOf(uint256)',identifier))]
    found,ordinal = cached(p,block,*queries[-1])
    if not found:return False
    if ordinal is not None:
        if type(ordinal) is not str or re.fullmatch(r'0x[0-9a-fA-F]{64}',ordinal) is None:
            _fail('Summary batch cached ordinal ABI differs')
        queries.append((nft,_data('tokenAtOrdinal(uint256)',int(ordinal,16))))
    queries += [(target,_data(signature,identifier)) for target,signature in
                ((royalties,'weightOf(uint256)'),(vault,'nftStatus(uint256)'),
                 (vault,'nftBucket(uint256)'),(vault,'sharesOf(uint256)'),(nft,'currentLPValue(uint256)'))]
    queries += [(target,_data('claimable(uint256,address)',identifier,native=True)) for target in (rewards,royalties)]
    return all(cached(p,block,target,data)[0] for target,data in queries)


def prefetch_accounts(p, block, ids):
    """Seed≤15 exact accounts through fixed≤3-NFT constructor calls.

    Status0 remains an ordinary getter failure; status2 refuses the whole batch
    before any answers seed. The caller owns the outer budget/cache and must
    consume required identity/metric checks before releasing account captures.
    """
    checkpoint()
    if (type(ids) not in (tuple,list) or not 1<=len(ids)<=MAX_IDS or
            any(type(i) is not int or not 0<i<2**256 for i in ids) or
            any(a>=b for a,b in zip(ids,ids[1:]))):
        raise ValueError('Invalid summary batch NFT selection')
    if (type(block) is not dict or set(block)!={'blockHash','requireCanonical'} or
            block['requireCanonical'] is not True or type(block['blockHash']) is not str or
            re.fullmatch(r'0x[0-9a-fA-F]{64}',block['blockHash']) is None):
        raise ValueError('Summary batch requires a canonical block hash')
    modules = tuple(address(p.contracts[role].address) for role in ('nft','vault','royalties','rewards'))
    if len(set(modules))!=4 or type(p.chain) is not int or not 0<p.chain<2**256:
        raise ValueError('Invalid summary batch module identity')
    captured = deepcopy(block)
    transport = batch_rpc(p)
    creation = _creation()
    missing = tuple(i for i in ids if not _account_cached(p,captured,modules,i))
    if len(missing)>ACCOUNTS_PER_BATCH and grouped(p) and getattr(p,'wallet_proof_batch',0)==1:
        from frontend_api.read_batch import _prefetch_grouped
        return _prefetch_grouped(p,captured,'summary',modules,missing,_arguments,_parse)
    batches = 0
    for start in range(0,len(missing),ACCOUNTS_PER_BATCH):
        group = missing[start:start+ACCOUNTS_PER_BATCH]
        arguments = _arguments(modules,group)
        code = creation+arguments
        if len(code)>MAX_INITCODE_BYTES:_fail('Summary batch initcode exceeds its bound')
        raw = transport.call('eth_call',[{'from':ZERO,'value':'0x0','gas':hex(CALL_GAS),'data':'0x'+code.hex()},deepcopy(captured)])
        checkpoint()
        entries = _parse(raw,modules,group,arguments,p.chain)
        prefetch(p,captured,entries)
        batches += 1
    return batches
