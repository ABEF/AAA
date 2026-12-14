"""Reconcile the recorded rotation results with fixed case requirements, without importing the writer."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELEASE = 'e56d75b5fe036492986aaf85025b90c5828d2f454ea04bf08590b7ba8eebe437'
FIXTURE = '31e48d57af210573f3e9623ef7a5bbf6fa8f85527c991dad554bc157ce0df6f8'
FILES = {'rehearsal/v12-rotation/rotation.py', 'rehearsal/v12-keeper/replay.py',
         'evidence/v12-continuity-20261214/CAPTURE.json'}


def require(value):
    if not value:
        raise ValueError('Rotation evidence differs')


def read(name):
    with (ROOT/name).open('rb') as f:
        data = f.read(1_048_577)
    require(len(data) <= 1_048_576)
    return data


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def verify():
    record = json.loads(read('evidence/v12-rotation-20261214/INDEX.json'))
    sources = json.loads(read('evidence/v12-keeper-faults-20261214/INDEX.json'))['keeper_sources']
    require(len(sources) == 38 and hashlib.sha256(canonical(sources)).hexdigest() == RELEASE)
    require(set(record['source_sha256']) == FILES)
    for path, digest in {**sources, **record['source_sha256']}.items():
        require(hashlib.sha256(read(path)).hexdigest() == digest)
    require(json.loads(read('evidence/v12-continuity-20261214/CAPTURE.json'))['fixture_sha256'] == FIXTURE)
    cases = {}
    for label, index, gas, public in (
            ('before', 0, 8_041_658, False), ('after', 2, 77_832, False),
            ('public_harvest', 2, 900_000, True)):
        # Revocation sits at index 1. Collection is permissionless on this
        # operating fixture. The three outcomes are alternatives, never summed.
        authorized = index < 1
        paid = authorized or public
        clocks = (['compound'] if authorized else []) + (['harvest'] if paid else [])
        cases[label] = dict(order_index=index, receipt_status=int(paid), charged_wei=gas*7,
                            next_nonce=1, old_clocks=clocks, old_blocked_after_settlement=True,
                            reverted_cooldown=not paid, fresh_nonce=0, fresh_gas_spend=0,
                            fresh_simulation_calls=4, old_journal_unchanged_after_rotation=True)
    for label, count in (('hashless', 0), ('no_receipt', 2)):
        cases[label] = dict(outcome='held', polls=count, cold_restarts=2,
                            alternate_journal_opened=False, prior_spend_unchanged=True)
    expected = dict(cases=cases, release=RELEASE, fixture_sha256=FIXTURE)
    require(canonical(record['result']) == canonical(expected))
    print('PASS: 38 release sources, 3 supporting pins, 5 independent rotation expectations')


if __name__ == '__main__':
    verify()
