"""Checks specific to fixed-artwork mint3. No RPC, I/O or defaults at import."""
from zzz_ops.abi import address, keccak256


DOMAIN = b'ZZZ_CANONICAL_SAME_CHAIN_EXACT_LP_SEADROP_FIXED_ART_V12'
ORDER_HASH = '0x971234fbc413a456b1c55820f805b7e4026206930c37c8bc7ef10a89353f3646'
# Exact packed constant from the selected profiles/fixed-artwork ZZZFixedArtwork.sol.
# Keep the runtime independent of build files. Full-table parity is checked offline.
_ORDER = bytes.fromhex(
    '082100ce0031006b0e7b018902f305090232063b039d0272054a084a02db0450081013b6012809e9025a107b084a09d1'
    '038d061b0bbe00d60ec4021a0b54068b0158087313d8026a0d21035c06ab01c10b3406630e5301c10178022a09380395'
    '10de01680160009411e900ef0b34033c012800ad0d290499023200ef04280818004a0021039501d1061b002915290e0b'
    '038d139d09890c58106b0189108405ba01a10dca02eb0000042804180b65037d0118029b0ee4030c08290242032c0519'
    '0073008c041009e1002101b9017004b109f902c303ae050900940b95014003be0bb6064303a60130027a022201e1033c'
    '0b950aeb009400000b2c0052032c00c60a0a09c9088c00de002901f10a1a10a50bf8098107350f250894068b023201c9'
    '0a0208000334046008c602cb09480242046803ae15720a1a008c02fb0960009c11100bd00eb30b8502520400007b06fc'
    '05b20c78165b0839038d003103be0b650d090acb030c02f300ff004a0da2067b0385008404e1049112c303f00ad30365'
    '055a0b1c09500a0a014817250c8100390a4a0be805d2056a08c602120bf0057201e10010080003d8024a02ab03440a6a'
    '021202b3059a15ea009c004203a6160b00a502931031062b1010039502a305620222084213e0054201d10039012014d1'
    '0110027a08bd028301580e5b086b00a500bd026206e4002100a51448056a0725035c098903b60199036500f70a2a0b75'
    '08de086b017802eb00b50a930d390afb0b0c08520a9301400d520aa3037d05e202e30d5a06ec0395032408b500730150'
    '059a0b3c054208ef0283023a03be09f90a4204081191071409c1025a066308de047802f3055a15d2036d02620052060b'
    '02930042063b104a0e8303750dda024200a5118102fb0efc092808ce0b9d00180042006302cb035c092002bb09990039'
    '03d00be009b10b4402eb085a066b163b04480ba605ea020208ef120a093808d608180d9201e90a6208420108053103be'
    '008c070c03e0007b06530b850094021a06730ce901c901f1037500c60ae301c100310b8d15010c500cc909d9117800ce'
    '04580a5202fb0abb0b5c051102cb087b06dc0a220edc0a520b7502ab0e730bc00ab3034c0138004a0e03020216fc12db'
    '02d30385048101080aab02e304b9096801a90adb0c0001300ba601890100097005aa0ca100ff083906f4058a08f7023a'
    '02120073073d00e70b54036505921008030400f70d6a0b1c020a0262001007040334069b0c4806030b0400bd01810f1c'
    '071c0000034c01e9031c073d0f3515b202a3057a016005ca00b508ad0521032406dc0168044000ad0e9b005a00ce009c'
    '04d102b30b4c0ca903240a7200d6007b01180a2a02e3095804a90511028303e801580acb1385033c04c10958061306cc'
    '062b0af30bae031406d403ae016800730039132c0dea16a30408071401c9009c00080e63010012e3057a053911b10cb1'
    '025a0c8909080eab090806330e130304006b08e7133c05ba155209000042057211280b2c09b10031018109e108080cd1'
    '0aeb1021025208f70430137501d90148082905d2104209a900000118039d03b606930c0800d60d820b6d0b240a830334'
    '006312830a8302cb124a09c103c001e906b30bb60ef4042003b60bc8004a11000894011004d90f0c060b0df2027a0c20'
    '01b1030c11480918162309f10c2806e406ab05e2062300f708ff05aa0a12097003f801f904e900ad034c10d6029b0168'
    '029b04e100180e4b09100a7a010804a100ff04000b9d05f2005a0a720d7a0ac3105a01d104b915110a2200de030406d4'
    '0178169b11d9022208ad0d19005201991395125a09a9027207040afb135c04c902c308840e2308210450024a04f100ef'
    '14a1008c0110035c070c1408072504b10d3101a10b0c0552019102720831031409600cc104f9005a0529026a09f103e8'
    '058209d9036d01d90499043001500d0100d60c6809c906c4134c03d80b4401f1021a167b00c600b512bb0f0408a50dc2'
    '0aa3038d018102d309b90aab06a310f7111800ce0e4314891314170400100978012814e902a30a32037508ff16d4022a'
    '06a3014801910110020a026a047005a2087b094005c204400863013800c6020a005a02020178135403f8002102db0b3c'
    '09990199028b0a8b0ea301e101b108ce00630191031c099106bb08d6035405c2028b0010052902d3158a092804a901d9'
    '0a3212720018006b00de094805da0eec0b0401b1046802a309a102bb0a120db201f903f002830460089c0c600daa0a9b'
    '038504d902620cf91029034401b9007b025211a10968123203140cf10e3b01f9093001a10c9910bd0170035403441470'
    '031c065b0d4a036d03ae015002ab088c030c0c300189088406f4043801b110c6024a08630199058a02720d1102e30910'
    '065b0ed40130023a0a3a001801b9089c036502db122a0158085a00bd00b50138069b113810ff0873126a034c013000e7'
    '04d112120d62031c05ca0e330b14021a094003a6033c016009b9064b04f90a7a00f7116811d1022a0ebb136508a50808'
    '0150123a032c0293099101a10a5a05fa11f902b312d308e70d8a00840b4c028b13ae02eb12fb0683143005ea12a30063'
    '0531108c04910673047001a90a8b0140128b06ec01d1130c008402c300ad064b025202d30008022a05a2039d00ff02bb'
    '04890138114001000abb0b7d01200a5a03c80a6a08b5091806b3037d0170072d0120118910ad04810f2d072d035400e7'
    '01a901f90029037d02930a420e8b03d00c180ad30ae3050100ef0dfa06230008'
)
if len(_ORDER) != 2000 or '0x' + keccak256(_ORDER).hex() != ORDER_HASH:
    raise ValueError('Fixed artwork table differs from the reviewed V12 commitment')


def expected(ordinal):
    """Match NFT._unpack. Ordinals are one-based, never token IDs."""
    if type(ordinal) is not int or not 1 <= ordinal <= 1000:
        raise ValueError('Invalid fixed artwork ordinal')
    value = int.from_bytes(_ORDER[2 * (ordinal - 1):2 * ordinal], 'big')
    return value >> 11, (value >> 5) & 63, (value >> 3) & 3, value & 7


def provenance(p):
    if getattr(p, 'mint_integration_version', 1) != 3:
        return {}
    return dict(mint_integration_version=3, protocol_policy_version=2, mint_artwork_profile=3,
                canonical_schema=12, artwork_order_hash=ORDER_HASH)


def verify_identity(p, block):
    from frontend_api.service import ProjectionError
    if (p._uint('nft', 'MINT_ARTWORK_PROFILE()', block=block) != 3 or
            p._uint('nft', 'artworkOrderHash()', block=block) != int(ORDER_HASH, 16)):
        raise ProjectionError('NFT differs from the V12 artwork commitment')


def verify_id(lifecycle, identifier, ordinal, minted_count):
    """Match VaultCanonical.mintIdentity across transfers and replacements."""
    from frontend_api.service import ProjectionError
    origin = lifecycle.get('origin')
    if (not isinstance(origin, dict) or type(origin.get('chain_id')) is not int or
            not 0 < origin['chain_id'] < 2**256 or type(identifier) is not int or
            not 0 < identifier < 2**256 or type(ordinal) is not int or
            type(minted_count) is not int or not 1 <= ordinal <= minted_count <= 1000):
        raise ProjectionError('Invalid V12 mint identity or supply')
    try:
        vault = int(address(origin.get('vault')), 16)
    except ValueError as exc:
        raise ProjectionError('Invalid V12 origin Vault') from exc
    # abi.encode(uint256,address,uint256) left-pads every field to 32 bytes.
    identity = b''.join(x.to_bytes(32, 'big') for x in (origin['chain_id'], vault, ordinal))
    from frontend_api.read_batch import _public_digest
    if int.from_bytes(_public_digest(identity), 'big') != identifier:
        raise ProjectionError('NFT ID differs from the original V12 Vault mint identity')


def verify_traits(p, identifier, ordinal, block):
    """Caller verifies both directions of the ID mapping at this same hash."""
    from frontend_api.service import ProjectionError
    row = expected(ordinal)
    nft = p.contracts['nft'].address
    if (p._uint('nft', 'traitsReady(uint256)', identifier, block=block) != 1 or
            tuple(int(x, 16) for x in p._call(nft, 'artworkAtOrdinal(uint256)', ordinal,
                                              block=block, words=4)) != row or
            any(p._uint('nft', field + 'Of(uint256)', identifier, block=block) != value
                for field, value in zip(('rarity', 'palette', 'pattern', 'color'), row, strict=True))):
        raise ProjectionError('NFT traits differ from the committed V12 ordinal')
    return row


def readiness(p, header, head, block, lifecycle, minted):
    """Bounded tip witness, never a full inventory, eligibility or replacement proof."""
    from frontend_api.service import ProjectionError, _bool
    from frontend_api.mint_readiness import sale_window
    if not 0 <= minted <= 1000:
        raise ProjectionError('Invalid fixed artwork supply')
    if minted:
        identifier = p._uint('nft', 'tokenAtOrdinal(uint256)', minted, block=block)
        if not identifier or p._uint('nft', 'mintOrdinalOf(uint256)', identifier, block=block) != minted:
            raise ProjectionError('Inconsistent last V12 mint identity')
        verify_id(lifecycle, identifier, minted, minted)
        verify_traits(p, identifier, minted, block)
    window = sale_window(p, header, block)
    paused = _bool(p._call(p.contracts['nft'].address, 'mintPaused()', block=block)[0])
    blocked = not lifecycle['new_economic_work_available_by_lifecycle']
    p._finish(header)
    return dict(schema=2, chain_id=p.chain, lifecycle=lifecycle, nft=p.contracts['nft'].address,
                channel='opensea', direct_transaction_preparation_supported=False,
                stage_eligibility='unverified', available=None,
                assignment='fixed_at_mint', last_verified_ordinal=minted or None,
                minted=minted, remaining_mint_supply=1000 - minted, mint_paused=paused,
                sale_window=window, new_minting_stopped_by_supply=minted == 1000,
                new_minting_stopped_by_lifecycle=blocked,
                new_minting_stopped_by_sale_window=not window['available'],
                new_minting_stopped=paused or blocked or minted == 1000 or not window['available'],
                other_handoff_requirements_verified=False,
                scope='Last assigned ordinal and coarse controls only. Stage eligibility, payment, '
                      'all earlier assignments and replacement readiness are not established.',
                provenance=dict(block_number=header['number'], block_hash=header['hash'],
                                block_timestamp=header['timestamp'], observed_head=head,
                                configuration_sha256=p.identity, **provenance(p)))
