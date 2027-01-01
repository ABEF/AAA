"""Offline RC1 adjacent keeper-backup comparison. Never restores or sends.

A zero result only describes byte continuity of two operator-selected
packages. The operator must independently establish coverage, chain truth,
the actual sender, deployment and approved clocks, and exclusive fencing.
"""
import argparse
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import sys
import time

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / 'cache-popl-release-pub16/vault-rc1'
LOADER = '1affee5f57d773928dc3fac70de60fc034fd1be1d954128ea6045d27f47b791b'
FIXTURE = '2cf7b81cdd9f9ba0c7c86eab3be0520f03fcd80ff76e51fc36aaa33ce5814381'
SOURCES = '56a71ced9f97ad821db0c7d67f72ccc42aeb05ee8950c0c141d964fd0eaefc71'


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load(name, pin):
    path = HERE / name
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 65536
         and digest(path.read_bytes()) == pin, 'helper')
    return runpy.run_path(str(path))


def snapshot(recovery, folder, pin, a, budget):
    # The release's own verifier returns the exact authenticated journal
    # bytes. Never reopen the path to parse a potentially newer journal.
    manifest, raw, _ = recovery._verified(folder, pin, a.config,
        max_age_seconds=a.max_age_seconds, minimum_created_at=a.minimum_created_at,
        minimum_next_nonce=a.minimum_next_nonce, budget=budget, now=None)
    identity = manifest['identity']
    source_digest = digest(json.dumps(manifest['source_files_sha256'],
                                     sort_keys=True, separators=(',', ':')).encode())
    need(identity.get('keeper_release') == 12 and identity['chain_id'] == 4663
         and source_digest == SOURCES and manifest['configuration_raw_sha256'] == a.config_sha256,
         'admission')
    state = recovery._decode(raw)
    pending = state.pop('pending')
    tx = pending.pop('hash') if pending is not None else None
    return dict(created=manifest['created_at'], raw=digest(raw), nonce=state['next_nonce'],
                history=digest(recovery._json(state)), tx=tx,
                intent=None if pending is None else digest(recovery._json(pending)))


def compare(old, new):
    # Recovery across confirmed work needs independent receipt reconciliation,
    # even where two valid backups are separated by just one nonce.
    if new['created'] < old['created']:
        return 2, 'capture_time_reversed'
    if old['nonce'] != new['nonce']:
        return 2, 'nonce_change_requires_receipt_review'
    if old['raw'] == new['raw']:
        return 0, 'unchanged_journal'
    if new['created'] == old['created']:
        return 2, 'ambiguous_capture_order'
    if old['history'] != new['history']:
        return 2, 'checkpoint_or_schedule_changed'
    if new['intent'] is None:
        return 2, 'pending_lost' if old['intent'] is not None else 'journal_encoding_changed'
    if old['intent'] is None:
        if new['tx'] is not None:
            return 2, 'missing_intermediate_intent'
        return 0, 'intent_recorded'
    if old['intent'] != new['intent']:
        return 2, 'pending_payload_changed'
    if old['tx'] is None and new['tx'] is not None:
        return 0, 'hash_recorded'
    if old['tx'] != new['tx']:
        return 2, 'hash_changed_or_lost'
    return 2, 'journal_encoding_changed'


def check_pair(a):
    from keeper import recovery_bundle as recovery
    budget = recovery._Budget(60, recovery.DEFAULT_BYTES)
    before = recovery._path(a.before, kind='dir')
    after = recovery._path(a.after, kind='dir')
    need(not before.samefile(after), 'distinct packages')
    first = snapshot(recovery, before, a.before_sha256, a, budget)
    second = snapshot(recovery, after, a.after_sha256, a, budget)
    current = recovery._time(None)
    need(all(0 <= current - s['created'] <= a.max_age_seconds for s in (first, second)), 'age')
    budget.check()
    return compare(first, second)


def check(a):
    load('vault_rc_review.py', LOADER)['load'](a.capsule.resolve(strict=True))
    return check_pair(a)


def exercise(out):
    """Private synthetic backups only. No configured sender, node, clock or journal."""
    out = out.resolve()
    need(out.parent == LAB and re.fullmatch('kcont39[a-z0-9-]+', out.name), 'scratch')
    out.mkdir(mode=0o700)
    fixture = load('rc_kept.py', FIXTURE)
    cfg, old, intent = fixture['fixture'](out)
    from keeper import monitor, recovery_bundle as recovery
    from zzz_ops.rpc import RpcError
    write, sha, tx = fixture['write'], fixture['sha'], fixture['TX']
    # Backup fixtures in disjoint workspaces use the same relative state path.
    relative = dict(cfg, state_path='state.json', health_path='health', lock_path='lock')
    config = out/'config.json'
    write(config, relative)
    pins, protected = {}, {config:sha(config)}
    first = int(time.time())

    def capture(name, value, stamp=None):
        work = out/('work-'+name)
        work.mkdir(mode=0o700)
        path = work/'state.json'
        write(path, value)
        folder = out/name
        # The clock hook models two independent captures at one fixed
        # simulated second. No timestamps on existing backups are changed.
        manifest, pin = recovery.backup(config, folder, working_directory=work, now=stamp)
        need(pin == sha(folder/'manifest.json') and
             path.read_bytes() == (folder/'journal.json').read_bytes(), 'capture')
        pins[name] = pin
        protected.update({p:sha(p) for p in (path, *folder.iterdir())})
        return manifest['created_at']

    def pair(before, after, **options):
        args = dict(before=out/before, after=out/after, before_sha256=pins[before],
                    after_sha256=pins[after], config=config, config_sha256=protected[config],
                    max_age_seconds=3600, minimum_created_at=first, minimum_next_nonce=8)
        return argparse.Namespace(**(args | options))

    def advance(stamp):
        time.sleep(max(0, stamp+1.01-time.time()))
        need(int(time.time()) > stamp, 'capture order')

    clear = dict(intent, pending=None)
    last = capture('clear', clear)
    advance(last)
    together = int(time.time())
    capture('unknown', intent, together)
    tied = deepcopy(intent)
    tied['pending']['hash'] = tx
    capture('tied', tied, together)
    advance(together)

    journal = Path(cfg['state_path'])
    write(journal, intent)
    rpc = fixture['ReadOnly'](intent)
    k = monitor.Keeper(cfg, rpc=rpc)
    need(not k.live and k.poll_pending(), 'unsigned intent')
    k.resolve_pending(tx)
    need(k.state == tied and k.poll_pending(), 'hash capture')
    acknowledged = sha(journal)
    last = capture('known', k.state)
    advance(last)
    capture('same', k.state)
    capture('lost_hash', intent)
    capture('lost_intent', clear)
    for name in ('hash_swap', 'amount', 'calldata', 'fee_review', 'anchor', 'spent',
                 'harvest', 'jitter', 'retry', 'gap'):
        variant = deepcopy(tied)
        p = variant['pending']
        if name == 'hash_swap':
            p['hash'] = '0x'+'68'*31+'69'
        elif name == 'amount':
            p['value'] = 1
            p['fee_review']['maximum_cost_wei'] += 1
        elif name == 'calldata':
            p['data'] = p['data'][:-1] + '8'
        elif name == 'fee_review':
            p['fee_review'].update(gas_limit=150001, maximum_cost_wei=15000100)
        elif name == 'anchor':
            variant['receipt_anchor']['timestamp'] -= 1
        elif name == 'spent':
            variant['spent'][fixture['YESTERDAY']] -= 1
        elif name == 'harvest':
            variant['last']['harvest:7'] -= 1
        elif name == 'jitter':
            variant['adjustment_jitter_last_v3']['7'] -= 1
        elif name == 'retry':
            variant['retry_after'] = {}
        else:
            variant['next_nonce'] += 2
            variant['receipt_anchor']['nonce'] += 2
            p['nonce'] += 2
        capture(name, variant)

    # No contacts outside this read-only stub. The authenticated predecessor
    # retains an ambiguous hash until final confirmation succeeds on restart.
    rpc.mode = 'reorg'
    k = monitor.Keeper(cfg, rpc=rpc)
    try:
        k.poll_pending()
    except RpcError as exc:
        need('block changed before checkpoint' in str(exc), 'final anchor')
    else:
        raise ValueError('reorg accepted')
    need(sha(journal) == acknowledged, 'changed pending hash')
    rpc.mode = 'confirmed'
    k = monitor.Keeper(cfg, rpc=rpc)
    need(not k.poll_pending(), 'receipt')
    settled = deepcopy(k.state)
    need(settled['pending'] is None and settled['next_nonce'] == 9
         and settled['spent'] == {fixture['YESTERDAY']:12345, fixture['TODAY']:3200000}
         and settled['confirmation_clear_v1']['7']['awaiting_healthy_read'] is True, 'debt')
    protected[journal] = sha(journal)
    capture('paid', settled)
    k = monitor.Keeper(cfg, rpc=rpc)
    need(not k.poll_pending() and k.state == settled, 'double settlement')

    cases = [('clear', 'unknown', 0, 'intent_recorded'), ('unknown', 'known', 0, 'hash_recorded'),
             ('known', 'same', 0, 'unchanged_journal'), ('clear', 'known', 2, 'missing_intermediate_intent'),
             ('unknown', 'tied', 2, 'ambiguous_capture_order'),
             ('known', 'unknown', 2, 'capture_time_reversed'),
             ('known', 'lost_hash', 2, 'hash_changed_or_lost'),
             ('known', 'lost_intent', 2, 'pending_lost'), ('known', 'hash_swap', 2, 'hash_changed_or_lost')]
    for name in ('amount','calldata','fee_review'):
        cases.append(('known', name, 2, 'pending_payload_changed'))
    for name in ('anchor','spent','harvest','jitter','retry'):
        cases.append(('known', name, 2, 'checkpoint_or_schedule_changed'))
    for name in ('gap','paid'):
        cases.append(('known', name, 2, 'nonce_change_requires_receipt_review'))
    verified = {}
    for name in pins:
        verified[name] = snapshot(recovery, out/name, pins[name], pair('unknown', 'known'),
                                  recovery._Budget(60, recovery.DEFAULT_BYTES))
    for before, after, code, label in cases:
        need(compare(verified[before], verified[after]) == (code, label), label)

    refused = {}
    def invalid(name, args, expected):
        try:
            check_pair(args)
        except ValueError as exc:
            code = exc.code if isinstance(exc, recovery.RecoveryRefusal) else str(exc)
            need(code == expected, name)
            refused[name] = code
        else:
            raise ValueError(name)
    for name, cfg2 in [('sender', dict(relative, sender='0x'+'22'*20)),
                       ('policy', dict(relative, interval_seconds=241)),
                       ('prior_vault', dict(relative, code_hashes=old['code_hashes']))]:
        changed = out/(name+'.json')
        write(changed, cfg2)
        protected[changed] = sha(changed)
        invalid(name, pair('known','same', config=changed, config_sha256=sha(changed)), 'config_identity')
    for name in ('before_sha256','after_sha256','config_sha256'):
        invalid(name, pair('known','same', **{name:'d'*64}),
                'admission' if name == 'config_sha256' else 'trusted_pin')
    invalid('same_folder', pair('known','known'), 'distinct packages')
    invalid('nonce_floor', pair('unknown','known', minimum_next_nonce=9), 'backup_age_or_floor')
    invalid('capture_floor', pair('unknown','known', minimum_created_at=together+1), 'backup_age_or_floor')
    need(all(sha(p) == h for p, h in protected.items()), 'evidence drift')
    result = dict(script=sha(Path(__file__)), loader=LOADER, fixture=FIXTURE,
        manifest=sha(fixture['CAPSULE']/'release/popl.json'), keeper_sources=SOURCES,
        synthetic_backups=len(pins), retained_files=len(protected),
        comparisons=cases, refused=refused, read_calls=dict(rpc.calls), once_wei=3200000,
        nonce_before=8, nonce_after=9, awaiting_healthy_read=True, final_reorg_preserved=True,
        prior_pending_hash_preserved=True, submit_enabled=False, submitted_transactions=0,
        production_approved=False, deployment=False, sealing=False,
        scope='Isolated RC1 Windows files and simulated read-only inclusion. No actual chain, '
              'latest-backup completeness, independent fencing, host, authority or live signing proof.')
    write(out/'result.json', result)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, 'Invalid arguments. See --help for the offline file interface.\n')


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest='mode', required=True)
    test = commands.add_parser('rehearse', allow_abbrev=False)
    test.add_argument('--output', type=Path, required=True)
    review = commands.add_parser('check', allow_abbrev=False)
    review.add_argument('--capsule', type=Path, required=True)
    for name in ('config','before','after'):
        review.add_argument('--'+name, type=Path, required=True)
        review.add_argument('--'+name+'-sha256', required=True)
    for name in ('minimum-created-at','minimum-next-nonce','max-age-seconds'):
        review.add_argument('--'+name, type=int, required=True)
    a = parser.parse_args()
    try:
        need(sys.flags.isolated and sys.dont_write_bytecode, 'isolated invocation')
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            if a.mode == 'rehearse':
                exercise(a.output)
                status, label = 0, 'synthetic_backup_checks_completed'
            else:
                status, label = check(a)
    except Exception:
        print('Verification refused. Preserve inputs and check the release, identities and floors.',
              file=sys.stderr)
        return 1
    print(label + '. Offline only. No restoration or restart authorized.')
    return status


if __name__ == '__main__':
    sys.exit(main())
