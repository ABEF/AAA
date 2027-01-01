"""Source-only, byte-exact dual-price catalogue correction for review."""
import hashlib


def need(ok, what):
    if not ok:
        raise ValueError(what)


TARGET = 'frontend_api/runtime_catalogue.py'
BASE = '17ef51f6c73fe4229c4ca7a003ead54b7cc33f92a9cb6db18e0286a3a4a01bcc'
BEFORE = """            if 'address' in value and 'code_hash' in value and value['code_hash'] is not None:
                target, digest = value['address'], value['code_hash']
"""
AFTER = """            # Dual-source price policies use source/expectedCodeHash for
            # each feed. Apply identical pin validation and conflict checks.
            for key, field in (('address','code_hash'), ('source','expectedCodeHash')):
                if key not in value or field not in value:
                    continue
                if field == 'code_hash' and value[field] is None:
                    continue
                target, digest = value[key], value[field]
"""
FIXED = '53c1e90545a3e626d1727d7219e895ab3e330ded067a191683ef54611a546119'


def amended(raw: bytes) -> bytes:
    """Apply exactly one reviewed replacement to the frozen RC1 source."""
    need(hashlib.sha256(raw).hexdigest()==BASE and raw.count(BEFORE.encode())==1,'Base source')
    candidate=raw.replace(BEFORE.encode(),AFTER.encode())
    need(hashlib.sha256(candidate).hexdigest()==FIXED,'Candidate source')
    return candidate
