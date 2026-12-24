"""Hashing, checksum, and Indian GSTIN validation utilities.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

_HEX_RE = re.compile(r"^[0-9a-f]+$")
_GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
_GSTIN_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"

HASH_LENGTHS: dict[str, int] = {
    "md5": 32,
    "sha1": 40,
    "sha256": 64,
}


def normalize_hash(value: str | None) -> str:
    """Strip surrounding whitespace and lowercase a hash string."""
    if value is None:
        return ""
    return value.strip().lower()


def is_valid_hash(value: str | None, algo: str) -> bool:
    """Return True if value matches the exact hex length for algo (md5/sha1/sha256)."""
    cleaned = normalize_hash(value)
    expected = HASH_LENGTHS[algo.lower()]
    return len(cleaned) == expected and bool(_HEX_RE.match(cleaned))


def validate_gstin_format(gstin: str | None) -> bool:
    """Check 15-character GSTIN structural pattern."""
    if not gstin:
        return False
    return bool(_GSTIN_RE.match(gstin.strip().upper()))


def compute_gstin_check_char(first_14: str) -> str:
    """Compute the 15th GSTIN check character using the official mod-36 algorithm."""
    if len(first_14) != 14:
        raise ValueError("Expected exactly 14 characters to compute GSTIN check digit.")
    total = 0
    for idx, ch in enumerate(first_14.upper()):
        if ch not in _GSTIN_ALPHABET:
            raise ValueError(f"Invalid GSTIN character: {ch!r}")
        code = _GSTIN_ALPHABET.index(ch)
        factor = 1 if idx % 2 == 0 else 2
        product = code * factor
        total += (product // 36) + (product % 36)
    remainder = total % 36
    check_code = (36 - remainder) % 36
    return _GSTIN_ALPHABET[check_code]


def is_valid_gstin(gstin: str | None) -> bool:
    """Return True only when GSTIN matches format AND mod-36 check digit."""
    if not gstin:
        return False
    cleaned = gstin.strip().upper()
    if not _GSTIN_RE.match(cleaned):
        return False
    return cleaned[14] == compute_gstin_check_char(cleaned[:14])


def compute_file_hashes(path: str | Path, chunk_size: int = 1024 * 1024) -> dict[str, str]:
    """Compute MD5, SHA-1, and SHA-256 hex digests for a local file offline."""
    file_path = Path(path)
    md5 = hashlib.md5()
    sha1 = hashlib.sha1()
    sha256 = hashlib.sha256()
    with file_path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            md5.update(chunk)
            sha1.update(chunk)
            sha256.update(chunk)
    return {
        "md5": md5.hexdigest(),
        "sha1": sha1.hexdigest(),
        "sha256": sha256.hexdigest(),
    }


def compute_sha256(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute SHA-256 hex digest of a file (used for manifest.json)."""
    file_path = Path(path)
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()

