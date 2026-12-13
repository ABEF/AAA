"""Offline V12 policy vectors independent of the history decoder."""
from copy import deepcopy
import unittest

from zzz_ops.v12_policy_history import genesis_hash, verify


# Event selectors extracted from the V12 compiler AST. Hash vectors below
# were encoded with the capsule's named policy tuples and preseal_plan._tuple.
TOPICS = {
    'entry': 'e53edf2852da5a3653826967fb08e041122ab93e188083b70b4172d484f6e230',
    'maintenance': 'ab28f1dc14e6649dc315cbd6494da981dad5c9fed10743419b3e7b6a44e2e297',
    'gas': '94b27f9f2c3bbe6cb94ae0fe80f0e16829c3f3ab02e133862802bd2269f34865',
    'balance': 'fde0d29f451b9e094aa2c27a34bf4458d6a27b98996b707a2ae6e0b2d2286f1a',
    'price': '47f5dcfecba71178168914ded6ac2e1f53cbb8746feb4316bbb6b7475c6ce1cf',
    'propose': 'b01c6808c5813e6fe4b52e04099dee378c2e5746ea4644a5211bfcfa8fe7ae48',
    'accept': 'c627b6d8d741877196965816d8bcfd02cfbed8827cbae3271b301ca1547fbf42',
    'metadata': 'b099ac95b255f26cf7b0af58f96f504e89a59b3884752afe19b69b06cc83a74a',
}
GENESIS = '0x73b7f42e99fc4b3227e40e04289ca3796c14ec2dad719af9b9c50feb7582e15b'
FINAL = '0x61ef8789e96130c43da467838cf0da53764e04d454c9f4fda8808e25144c591e'
ADDRESSES = dict(access='0x' + '11'*20, protocol_policy='0x' + '22'*20, vault='0x' + '77'*20)
FIRST, SECOND, THIRD = ('0x' + pair*20 for pair in ('33', '44', '55'))
U = 10**18


def event(name, *data, indexed=()):
    return dict(address=ADDRESSES['protocol_policy'],
                topics=['0x' + TOPICS[name]] + ['0x' + f'{int(x, 16):064x}' for x in indexed],
                data='0x' + ''.join(f'{v:064x}' for v in data))


def fixture():
    rows = [
        event('entry', 110*U, 6*U, 600, 2, 1),
        event('maintenance', 300, 2, 2),
        event('balance', 65000, 2, 3),
        event('gas', 200000, 550000, 880000, 3, 4),
        event('metadata', 1200*U, 12000*U, 2, 5),
        event('propose', 2, 6, indexed=(FIRST, SECOND)),
        event('propose', 3, 7, indexed=(FIRST, '0x0')),
        event('propose', 4, 8, indexed=(FIRST, THIRD)),
        event('price', 5*10**16, 6*10**16, 5, 9),
        event('accept', 6, indexed=(FIRST, THIRD)),
        event('balance', 57000, 4, 11),
    ]
    base = dict(schema=2, chain_id=4663, sale_revision=6, policy2=dict(
        configuration_hash=FINAL, configuration_revision='11', royalty_balance_gas='57000',
        entry=dict(minimum_activation_usd_18=str(110*U), minimum_growth_usd_18=str(6*U),
                   maximum_idle_bps='600', revision='2'),
        maintenance=dict(maximum_idle_bps='300', revision='2'),
        gas=dict(payout_gas='200000', source_call_gas='550000', royalty_sync_gas='880000', revision='4'),
        metadata=dict(enhanced_usd_18=str(1200*U), singularity_usd_18=str(12000*U), revision='2')))
    manifest = dict(request=dict(mint_price_wei=str(6*10**16), creator_payout_address=THIRD))
    return rows, base, manifest


class PolicyHistoryTests(unittest.TestCase):
    def test_constructor_and_all_event_types(self):
        rows, base, manifest = fixture()
        self.assertEqual(genesis_hash(ADDRESSES, FIRST), GENESIS)
        original = deepcopy((rows, base, manifest))
        self.assertEqual(verify(rows, ADDRESSES, base, manifest, FIRST), 11)
        self.assertEqual((rows, base, manifest), original)

    def test_initial_state_has_no_synthetic_setter(self):
        base = dict(schema=2, chain_id=4663, sale_revision=1, policy2=dict(
            configuration_hash=GENESIS, configuration_revision='0', royalty_balance_gas='50000',
            entry=dict(minimum_activation_usd_18=str(100*U), minimum_growth_usd_18=str(5*U),
                       maximum_idle_bps='500', revision='1'),
            maintenance=dict(maximum_idle_bps='500', revision='1'),
            gas=dict(payout_gas='180000', source_call_gas='500000', royalty_sync_gas='1000000', revision='1'),
            metadata=dict(enhanced_usd_18=str(1000*U), singularity_usd_18=str(10000*U), revision='1')))
        manifest = dict(request=dict(mint_price_wei=str(5*10**16), creator_payout_address=FIRST))
        self.assertEqual(verify([], ADDRESSES, base, manifest, FIRST), 0)
        for bad in (ADDRESSES['vault'], ADDRESSES['access'], '0x'+'00'*20):
            with self.assertRaises(ValueError):
                verify([], ADDRESSES, base, manifest, bad)

    def test_missing_duplicate_reordered_and_altered_events(self):
        rows, base, manifest = fixture()
        for changed, reason in (
                (rows[1:], 'event count'),
                ([rows[0], rows[0], *rows[2:]], 'domain revision'),
                ([rows[1], rows[0], *rows[2:]], 'commitment'),
                ([event('entry', 110*U, 6*U, 600, 2, 9), *rows[1:]], 'commitment')):
            with self.assertRaisesRegex(ValueError, reason):
                verify(changed, ADDRESSES, base, manifest, FIRST)

    def test_reject_invalid_intermediate_settings_and_recipient_transitions(self):
        rows, base, manifest = fixture()
        for index, replacement, reason in (
                (0, event('entry', 5*U, 6*U, 600, 2, 1), 'entry terms'),
                (1, event('maintenance', 4001, 2, 2), 'maintenance terms'),
                (2, event('balance', 9999, 2, 3), 'royalty gas terms'),
                (3, event('gas', 200000, 550000, 1000001, 3, 4), 'gas terms'),
                (4, event('metadata', U, U, 2, 5), 'metadata terms'),
                (5, event('propose', 2, 6, indexed=(FIRST, ADDRESSES['vault'])), 'recipient proposal'),
                (5, event('propose', 2, 6, indexed=(FIRST, FIRST)), 'recipient proposal'),
                (6, event('accept', 3, indexed=(FIRST, THIRD)), 'recipient acceptance'),
                (7, event('accept', 4, indexed=(FIRST, SECOND)), 'recipient acceptance'),
                (8, event('price', 1, 6*10**16, 5, 9), 'mint price transition'),
                (9, event('accept', 6, indexed=(SECOND, THIRD)), 'recipient acceptance'),
                (10, event('balance', 57000, 3, 11), 'domain revision')):
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, reason):
                verify(rows[:index]+[replacement]+rows[index+1:], ADDRESSES, base, manifest, FIRST)

    def test_reject_pending_recipient_despite_matching_history_and_sale_price(self):
        rows, base, manifest = fixture()
        base['sale_revision'] = 5
        base['policy2'].update(configuration_revision='9', royalty_balance_gas='65000',
                               configuration_hash='0x4df427c0a0d13b174306afc44e3c8850c4231e83abaa1672c6601492156a3a8e')
        base['policy2']['gas']['revision'] = '3'
        manifest['request']['creator_payout_address'] = FIRST
        with self.assertRaisesRegex(ValueError, 'sale state'):
            verify(rows[:9], ADDRESSES, base, manifest, FIRST)

    def test_reject_bad_origin_topics_width_padding_and_review(self):
        rows, base, manifest = fixture()
        for bad in (dict(rows[0], address=FIRST), dict(rows[0], removed=True),
                    dict(rows[0], topics=[]), dict(rows[0], topics=['0x'+'00'*32]),
                    dict(rows[0], data=rows[0]['data']+'00'), event('maintenance', 1<<16, 2, 2),
                    event('entry', 110*U, 6*U, 600, 2, 0), event('propose', 2, 6),
                    event('propose', 2, 6, indexed=(FIRST, '0x1'+'00'*20))):
            with self.assertRaisesRegex(ValueError, 'origin|signature|data|width|review|indexed'):
                verify([bad, *rows[1:]], ADDRESSES, base, manifest, FIRST)

    def test_final_state_includes_every_policy_domain_and_manifest(self):
        rows, base, manifest = fixture()
        for domain in ('entry', 'maintenance', 'gas', 'metadata'):
            edited = deepcopy(base)
            edited['policy2'][domain]['revision'] = '99'
            with self.assertRaisesRegex(ValueError, domain + ' state'):
                verify(rows, ADDRESSES, edited, manifest, FIRST)
        for field, value in (('royalty_balance_gas', '65000'), ('configuration_hash', GENESIS)):
            with self.assertRaises(ValueError):
                verify(rows, ADDRESSES, dict(base, policy2={**base['policy2'], field: value}), manifest, FIRST)
        with self.assertRaisesRegex(ValueError, 'sale state'):
            verify(rows, ADDRESSES, base, dict(request=dict(manifest['request'], mint_price_wei='1')), FIRST)
        with self.assertRaisesRegex(ValueError, 'commitment'):
            verify(rows, dict(ADDRESSES, access='0x' + '66'*20), base, manifest, FIRST)
