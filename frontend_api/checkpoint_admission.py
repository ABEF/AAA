"""Closed immutable checkpoint values, not authentication or a live-state cache.

Only the existing, fully validating parent factory may admit economic state.
These pure helpers neither prove a payload corresponds to a raw artifact nor
approve a caller-supplied capsule. The private spawn integration must preserve
that trust boundary and independently bind raw/source/configuration identities.
Selected materialisation relies on that parent admission for omitted rows.
"""
from __future__ import annotations

import re

from frontend_api.history import HistoryError
from zzz_ops.work_budget import checkpoint

MAX_NODES = 1_000_000
MAX_DEPTH = 12
MAX_SCALAR = 1024
MAX_INTEGER = 1 << 512
_ADDRESS = re.compile(r'0x[0-9a-f]{40}')
_FIELDS = frozenset(('shared', 'accounts', 'collection', 'history', 'emitters',
                     'lp_assets', 'royalty_assets', 'exact_lp'))
_HISTORY = frozenset(('history', 'lp_assets', 'royalty_assets'))
_METRICS = frozenset(('lp_individual', 'lp_collective', 'royalties'))


def _require(value, reason):
    if not value:
        raise HistoryError(reason)


class _Walk:
    def __init__(self):
        self.remaining = MAX_NODES
        checkpoint()

    def visit(self, depth):
        self.remaining -= 1
        _require(self.remaining >= 0 and depth <= MAX_DEPTH,
                 'Checkpoint admission structure exceeds supported bounds')
        if self.remaining % 256 == 0:
            checkpoint()

    @staticmethod
    def scalar(value):
        kind = type(value)
        if value is None or kind is bool:
            return True
        if kind is str:
            _require(len(value) <= MAX_SCALAR, 'Oversized checkpoint admission scalar')
            return True
        if kind is int:
            _require(-1 <= value < MAX_INTEGER, 'Checkpoint admission integer exceeds supported bounds')
            return True
        return False


def freeze(value):
    """Copy validated builtin values into immutable, unambiguous tagged tuples.

    No custom class, executable codec, bytes, float, or mutable input alias is
    retained. This is a representation operation, never semantic admission.
    """
    walk = _Walk()
    # Each account repeats the same (metric, currency) keys. Share only exact
    # immutable keys within this one validated graph, so a private spawn
    # transfer can send references. Never intern arbitrary strings globally.
    metric_keys = {}
    # Healthy currencies can have identical ordered cohorts. Reuse an exact
    # sequence only after walking ALL of its members, not a hash or set match.
    cohorts = {}

    def visit(item, depth=0):
        walk.visit(depth)
        if walk.scalar(item):
            return item
        kind = type(item)
        if kind is dict:
            return ('map', tuple((visit(key, depth + 1), visit(val, depth + 1))
                                 for key, val in item.items()))
        if kind in (list, tuple, set):
            tag = {list: 'list', tuple: 'tuple', set: 'set'}[kind]
            parts = tuple(visit(val, depth + 1) for val in item)
            if (kind is tuple and len(parts) == 2 and type(parts[0]) is str and
                    parts[0] in _METRICS and type(parts[1]) is str and _ADDRESS.fullmatch(parts[1])):
                if len(metric_keys) < 3 * 66:
                    return metric_keys.setdefault(parts, (tag, parts))
            elif (kind is set and 16 <= len(parts) <= 1000 and len(cohorts) < 65 and
                    all(type(i) is int and 0 < i < 1 << 256 for i in parts)):
                return cohorts.setdefault(parts, (tag, parts))
            return (tag, parts)
        raise HistoryError('Unsupported checkpoint admission value')

    result = visit(value)
    checkpoint()
    return result


def _container(value):
    _require(type(value) is tuple and len(value) == 2 and
             type(value[0]) is str and value[0] in ('map', 'list', 'tuple', 'set') and
             type(value[1]) is tuple and len(value[1]) <= MAX_NODES,
             'Invalid immutable checkpoint admission value')
    return value


def _map_rows(value):
    tag, rows = _container(value)
    _require(tag == 'map' and all(type(row) is tuple and len(row) == 2 for row in rows),
             'Invalid immutable checkpoint admission mapping')
    return rows


def _thaw(value, walk, depth=0):
    walk.visit(depth)
    if walk.scalar(value):
        return value
    tag, items = _container(value)
    if tag == 'map':
        result = {}
        for key, val in _map_rows(value):
            key = _thaw(key, walk, depth + 1)
            try:
                _require(key not in result, 'Duplicate immutable checkpoint admission key')
                result[key] = _thaw(val, walk, depth + 1)
            except TypeError:
                raise HistoryError('Unhashable immutable checkpoint admission key') from None
        return result
    values = [_thaw(item, walk, depth + 1) for item in items]
    if tag == 'set':
        try:
            result = set(values)
        except TypeError:
            raise HistoryError('Unhashable immutable checkpoint admission member') from None
        _require(len(result) == len(values), 'Duplicate immutable checkpoint admission member')
        return result
    return tuple(values) if tag == 'tuple' else values


def thaw(value):
    """Materialise one independent builtin graph under the existing budget."""
    result = _thaw(value, _Walk())
    checkpoint()
    return result


def thaw_payload(frozen_payload, *, selected_ids=None, tracked_assets=None, history_only=False):
    """Materialise a parent-admitted original schema2 payload without aliases.

    None selects all accounts/assets; an empty tuple selects none. Global shared
    state, exact LP trees/phases and history remain complete for financial seeds.
    Omitted account/currency rows are trusted only through parent admission, not
    authenticated by this selection operation. Seed.restore must bind selection
    metadata to the exact replay consumer before any omitted row can mean zero.
    """
    _require(type(history_only) is bool, 'Invalid checkpoint admission history selection')
    _require(not history_only or selected_ids is None and tracked_assets is None,
             'History-only admission cannot select financial accounts')
    _require(selected_ids is None or type(selected_ids) is tuple and len(selected_ids) <= 1000 and
             all(type(i) is int and 0 < i < 1 << 256 for i in selected_ids) and
             len(set(selected_ids)) == len(selected_ids), 'Invalid checkpoint admission account selection')
    _require(tracked_assets is None or type(tracked_assets) is tuple and len(tracked_assets) <= 66 and
             all(type(a) is str and _ADDRESS.fullmatch(a) is not None for a in tracked_assets) and
             len(set(tracked_assets)) == len(tracked_assets), 'Invalid checkpoint admission currency selection')
    rows = _map_rows(frozen_payload)
    _require(len(rows) == len(_FIELDS) and all(type(key) is str for key, _ in rows) and
             set(key for key, _ in rows) == _FIELDS, 'Incomplete original checkpoint admission payload')
    walk = _Walk()
    walk.visit(0)
    selected = None if selected_ids is None else frozenset(selected_ids)
    assets = None if tracked_assets is None else frozenset(tracked_assets)
    # Current selection may include NFTs/currencies first admitted in the raw
    # suffix. The engine proves current inventory; their prefix earnings are
    # legitimately absent. Existing prefix NFT accounts must still be present.
    fields = dict(rows)
    shared = dict(_map_rows(fields['shared']))
    _require('mints' in shared, 'Missing parent-admitted mint inventory')
    tag, mints = _container(shared['mints'])
    _require(tag == 'list' and len(mints) <= 1000 and
             all(type(i) is int and 0 < i < 1 << 256 for i in mints) and len(set(mints)) == len(mints),
             'Invalid parent-admitted mint inventory')
    result = {}
    for key, value in rows:
        walk.visit(1)
        if history_only and key not in _HISTORY:
            continue
        if key != 'accounts':
            result[key] = _thaw(value, walk, 1)
            continue
        walk.visit(1)
        accounts = _map_rows(value)
        _require(len(accounts) <= 1000 and all(type(i) is int and 0 < i < 1 << 256 for i, _ in accounts) and
                 len(set(i for i, _ in accounts)) == len(accounts), 'Invalid parent-admitted account inventory')
        required = set(mints) if selected is None else selected.intersection(mints)
        _require(required <= set(i for i, _ in accounts),
                 'Existing selected checkpoint admission account is absent')
        materialised = {}
        for identifier, account in accounts:
            walk.visit(2)
            if selected is not None and identifier not in selected:
                continue
            walk.visit(2)
            copied = {}
            for frozen_key, amount in _map_rows(account):
                walk.visit(3)
                tag, parts = _container(frozen_key)
                _require(tag == 'tuple' and len(parts) == 2 and type(parts[0]) is str and parts[0] in _METRICS and
                         type(parts[1]) is str and _ADDRESS.fullmatch(parts[1]) is not None,
                         'Invalid parent-admitted account currency key')
                # Count the original key's two scalar children and value, as
                # the ordinary decoder does. Immutable scalar/key reuse cannot
                # alias mutable financial state and avoids needless tuple work.
                walk.visit(4)
                walk.visit(4)
                walk.visit(3)
                _require(type(amount) is int and 0 <= amount < MAX_INTEGER,
                         'Invalid parent-admitted account amount')
                if assets is not None and parts[1] not in assets:
                    continue
                account_key = parts
                _require(account_key not in copied, 'Duplicate parent-admitted account currency key')
                copied[account_key] = amount
            materialised[identifier] = copied
        result[key] = materialised
    checkpoint()
    return result
