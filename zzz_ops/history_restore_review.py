"""Join a V12 history restore receipt to its separate exact-runtime catalogue.

Read-only, offline. The backup verifier also accepts archives with no receipt.
A restored reader needs an independently pinned receipt, a usable checkpoint
and the right external code bodies. No self-issued approval or live-state proof.
"""
from frontend_api import history_recovery as history, runtime_catalogue as runtime
from frontend_api.earnings_checkpoint_build import BuildBudget
from zzz_ops.abi import address
from zzz_ops.work_budget import checkpoint, request_scope


class Refused(ValueError):
    """Fixed stage names only, never private paths, RPC values or payloads."""


def require(ok, stage):
    if not ok:
        raise Refused(stage)


def _identity(config, vault, code_hash):
    expected = {'accounting_version':7, 'canonical_schema':12, 'mint_integration_version':3,
                'protocol_policy_version':2, 'mint_artwork_profile':3, 'wallet_read_batch':1}
    require(all(type(config.get(k)) is int and config[k] == v for k,v in expected.items()), 'V12 profile')
    actual = config['contracts']['vault']
    require(address(actual['address']) == address(vault)
            and runtime.HASH.fullmatch(code_hash) and int(code_hash,16)
            and actual['code_hash'].lower() == code_hash, 'Vault identity')


def _window(manifest):
    cp = manifest['checkpoint']
    require(cp is not None and cp['schema'] in (2,3), 'checkpoint required')
    tip = manifest['databases'][-1]['snapshot']['tip']
    require(tip is not None and tip['number'] >= cp['anchor']['number']
            and tip['timestamp'] >= cp['earliest_served_timestamp'] == cp['anchor']['timestamp']+86400,
            'checkpoint too recent for full 24 hours')
    return cp,tip


def _independent(path):
    item = history._path(path, kind='file')
    require(item.stat().st_nlink == 1, 'linked recovery file')
    return item


def _restored_profile(folder, manifest):
    profile, = (row for row in manifest['files'] if row['path']=='profile.json')
    raw = history._read(_independent(folder/'profile.json'),history.MAX_JSON)
    require(len(raw)==profile['bytes'] and history._sha(raw)==profile['sha256'], 'profile changed')
    return history._materialize(history._stored_json(raw.decode('utf-8')),folder)


def _check_bodies(folder, digests):
    folder = history._path(folder,kind='dir')
    remaining = set(digests)
    for p in folder.iterdir():
        checkpoint()
        require(p.suffix == '.bin' and p.stem in remaining, 'unexpected catalogue file')
        remaining.remove(p.stem)
        require(history._file(_independent(p),runtime.MAX_RUNTIME_BYTES)['sha256'] == p.stem,
                'catalogue body digest')
    require(not remaining, 'missing catalogue body')


def _check_restore(folder, manifest, manifest_sha256, receipt_sha256):
    # Re-check names and bytes after handling the external data. An active
    # SQLite directory, missing receipt or interrupted copy cannot pass.
    names = [entry['path'] for entry in manifest['files']]
    history._inventory(folder,names,receipt=True)
    for row in manifest['files']:
        current = history._file(_independent(folder/row['path']),row['bytes'])
        require(current == {'sha256':row['sha256'],'bytes':row['bytes']}, 'restored payload changed')
    for name,pin in (('manifest.json',manifest_sha256),('restore.json',receipt_sha256)):
        require(history._file(_independent(folder/name),history.MAX_JSON)['sha256']==pin, 'receipt or manifest changed')


def review(restored, manifest_sha256, receipt_sha256, catalogue, vault, vault_code_hash):
    """Check all restored epochs, latest reader identity and its separate catalogue."""
    stage = 'restore inputs'
    try:
        require(history._digest(manifest_sha256) and history._digest(receipt_sha256),stage)
        with request_scope(BuildBudget()):
            folder = history._path(restored,kind='dir')
            stage = 'restore receipt'
            receipt = _independent(folder/'restore.json')
            require(history._file(receipt,history.MAX_JSON)['sha256']==receipt_sha256,stage)
            stage = 'history verification'
            manifest = history.verify(folder,manifest_sha256)
            cp,tip = _window(manifest)
            stage = 'reader identity'
            config = _restored_profile(folder,manifest)
            _identity(config,vault,vault_code_hash)
            stage = 'external catalogue'
            index = _independent(catalogue)
            require(not index.is_relative_to(folder),stage)
            bodies = runtime.body_directory(index)
            require(not folder.is_relative_to(bodies),stage)
            spec = runtime.configured(config)
            require(spec is not None,'catalogue required')
            rows = runtime._validate(history._read(index,runtime.MAX_BYTES),spec)
            require(rows[address(vault)][0]==vault_code_hash, 'catalogue Vault pin')
            digests = {pair[1] for pair in rows.values()}
            _check_bodies(bodies,digests)
            stage = 'runtime verification'
            checked = runtime.check(config,index,spec.sha256)
            require(checked['all_ethereum_keccak_recomputed'] and checked['runtime_count']==len(rows)
                    and checked['distinct_bodies']==len(digests),stage)
            stage = 'final history inventory'
            _check_restore(folder,manifest,manifest_sha256,receipt_sha256)
            stage = 'final runtime inventory'
            _check_bodies(bodies,digests)
            require(history._file(_independent(index),runtime.MAX_BYTES)['sha256']==spec.sha256,stage)
            result = dict(schema=1, manifest_sha256=manifest_sha256, receipt_sha256=receipt_sha256,
                          checkpoint_sha256=cp['sha256'], checkpoint_block=cp['anchor']['number'],
                          epochs=len(manifest['databases']), restored_tip=tip, window_seconds=86400,
                          earliest_served_timestamp=cp['earliest_served_timestamp'],
                          catalogue_sha256=spec.sha256,runtime_count=len(rows),distinct_bodies=len(digests),
                          vault_code_hash=vault_code_hash, files_match=True, production_approved=False,
                          canonical_state_verified=False, installed=False, ready_for_submission=False)
        return result
    except Refused:
        raise
    except Exception:
        raise Refused(stage) from None
