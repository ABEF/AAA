"""V12-only synthetic contract identity replies for the offline API tests.

No imported deployment, journal or snapshot. The artwork data is decoded
directly from the selected Solidity overlay independently of the reader.
"""
from pathlib import Path
import re

from tests_python.test_frontend_api import addr
from zzz_ops.abi import keccak256


V12 = '0x' + keccak256(b'ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12').hex()
ORDER_HASH = '0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646'
_path = Path(__file__).resolve().parents[1] / 'profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol'
_match, = re.findall(r'ORDER = hex"([a-f0-9]{4000})";', _path.read_text(encoding='utf8'))
ORDER = bytes.fromhex(_match)
if '0x' + keccak256(ORDER).hex() != ORDER_HASH:
    raise ValueError('Unexpected V12 fixture order')


def artwork(ordinal):
    if not 1 <= ordinal <= 1000:
        raise ValueError('Invalid fixture ordinal')
    packed = int.from_bytes(ORDER[(ordinal - 1) * 2:ordinal * 2], 'big')
    return packed >> 11, (packed >> 5) & 63, (packed >> 3) & 3, packed & 7


def put_artwork(c, put, ordinal, identifier):
    traits = artwork(ordinal)
    put(c['nft'], 'mintOrdinalOf(uint256)', (identifier,), (ordinal,))
    put(c['nft'], 'tokenAtOrdinal(uint256)', (ordinal,), (identifier,))
    put(c['nft'], 'artworkAtOrdinal(uint256)', (ordinal,), traits)
    put(c['nft'], 'traitsReady(uint256)', (identifier,), (1,))
    for field, value in zip(('rarity', 'palette', 'pattern', 'color'), traits, strict=True):
        put(c['nft'], field + 'Of(uint256)', (identifier,), (value,))


def bind_v12(config, c, put, codes):
    """Set up new profile-specific runtime stand-ins. Supply an RPC put callable."""
    config.update(mint_integration_version=3, mint_artwork_profile=3, protocol_policy_version=2,
                  canonical_schema=12, execution_price_version=1)
    c.setdefault('protocol_policy', config['contracts']['protocol_policy']['address'])
    for number, role in enumerate(('seadrop_mint', 'seadrop'), 15000):
        c.setdefault(role, addr(number))
    for number, role in enumerate(('seadrop_mint', 'seadrop', 'nft', 'handoff', 'protocol_policy'), 1):
        code = bytes((0x60, 12, 0x60, number))
        codes[c[role]] = '0x' + code.hex()
        config['contracts'][role] = dict(address=c[role], code_hash='0x' + keccak256(code).hex())
    for role, signature, value in (
            ('nft', 'seaDropMint()', c['seadrop_mint']),
            ('nft', 'MINT_ARTWORK_PROFILE()', 3),
            ('nft', 'artworkOrderHash()', ORDER_HASH),
            ('seadrop_mint', 'access()', c['access']),
            ('seadrop_mint', 'nft()', c['nft']),
            ('seadrop_mint', 'seaDrop()', c['seadrop']),
            ('seadrop_mint', 'MINT_INTEGRATION_VERSION()', 1),
            ('seadrop_mint', 'seaDropCodeHash()', config['contracts']['seadrop']['code_hash']),
            ('handoff', 'SCHEMA()', V12),
            ('protocol_policy', 'PROTOCOL_POLICY_VERSION()', 2),
            ('liquidity', 'executionStrategy()', c['lp_balance_math'])):
        put(c[role], signature, (), (value,))
    for role in ('liquidity', 'balancing_router', 'strategy', 'lp_position_executor', 'lp_balance_math'):
        put(c[role], 'EXECUTION_PRICE_VERSION()', (), (1,))
    for role in ('liquidity', 'balancing_router'):
        put(c[role], 'LP_ROUTING_VERSION()', (), (3,))
