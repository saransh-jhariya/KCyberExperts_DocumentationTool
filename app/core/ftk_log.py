"""Parser for Exterro / AccessData FTK Imager text summary logs.

Developed by Saransh Jhariya.

NOTE: Built against the standard FTK Imager summary log structure.
Confirm against a dummy FTK Imager 8.2.0.59 log once provided by the user.
Never silently overwrites typed values — returns suggested updates for review.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from app.core.hashing import is_valid_hash, normalize_hash
from app.core.models import EvidenceItem

_VERSION_RE = re.compile(
    r"(?:Created\s+By\s+)?((?:Exterro[®]?\s+)?(?:AccessData[®]?\s+)?FTK[®]?\s+Imager\s+([0-9]+(?:\.[0-9]+)+))",
    re.IGNORECASE,
)
_KV_PATTERNS = {
    "case_number": re.compile(r"^\s*Case\s+Number:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE),
    "evidence_number": re.compile(r"^\s*Evidence\s+Number:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE),
    "description": re.compile(r"^\s*Unique\s+Description:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE),
    "source_path": re.compile(r"^\s*(?:Source\s+data\s+size|Image\s+Information):\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE),
    "acquisition_started": re.compile(r"^\s*Acquisition\s+started:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE),
    "acquisition_finished": re.compile(r"^\s*Acquisition\s+finished:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE),
}
_MD5_RE = re.compile(r"MD5\s+checksum:\s*([0-9a-fA-F]{32})\b", re.IGNORECASE)
_SHA1_RE = re.compile(r"SHA1\s+checksum:\s*([0-9a-fA-F]{40})\b", re.IGNORECASE)
_SHA256_RE = re.compile(r"SHA-?256\s+checksum:\s*([0-9a-fA-F]{64})\b", re.IGNORECASE)
_SIZE_MB_RE = re.compile(r"Source\s+data\s+size:\s*([0-9,]+(?:\.[0-9]+)?)\s*(Bytes|KB|MB|GB|TB)", re.IGNORECASE)
_VERIFY_RE = re.compile(r"MD5\s+checksum:[^\r\n]*?:\s*(verified|mismatch)", re.IGNORECASE)
_BYTES_RE = re.compile(r"\(([0-9,]+)\s+bytes\)", re.IGNORECASE)


@dataclass
class FTKLogData:
    imaging_tool: str = ""
    imaging_tool_version: str = ""
    case_number: str = ""
    evidence_number: str = ""
    description: str = ""
    size: str = ""
    size_unit: str = ""
    size_bytes: int | None = None
    md5: str = ""
    sha1: str = ""
    sha256: str = ""
    acquisition_started: str = ""
    acquisition_finished: str = ""
    verified: bool | None = None
    warnings: list[str] = field(default_factory=list)


def parse_ftk_log_text(text: str) -> FTKLogData:
    """Parse raw text content of an FTK Imager summary log."""
    data = FTKLogData()

    ver_match = _VERSION_RE.search(text)
    if ver_match:
        data.imaging_tool_version = ver_match.group(2).strip()
        raw_tool = ver_match.group(1).strip()
        data.imaging_tool = "Exterro® FTK® Imager" if "exterro" in raw_tool.lower() else "FTK® Imager"

    for key, pattern in _KV_PATTERNS.items():
        if key == "source_path":
            continue
        match = pattern.search(text)
        if match:
            setattr(data, key, match.group(1).strip())

    size_match = _SIZE_MB_RE.search(text)
    if size_match:
        raw_num = size_match.group(1).replace(",", "")
        unit = size_match.group(2).upper()
        data.size = raw_num
        data.size_unit = "Bytes" if unit == "BYTES" else unit

    bytes_match = _BYTES_RE.search(text)
    if bytes_match:
        data.size_bytes = int(bytes_match.group(1).replace(",", ""))

    md5_matches = _MD5_RE.findall(text)
    if md5_matches:
        unique_md5 = {normalize_hash(m) for m in md5_matches}
        if len(unique_md5) > 1:
            data.warnings.append("Multiple different MD5 checksums found in log; using first valid value.")
        candidate = normalize_hash(md5_matches[0])
        if is_valid_hash(candidate, "md5"):
            data.md5 = candidate

    sha1_matches = _SHA1_RE.findall(text)
    if sha1_matches:
        unique_sha1 = {normalize_hash(s) for s in sha1_matches}
        if len(unique_sha1) > 1:
            data.warnings.append("Multiple different SHA-1 checksums found in log; using first valid value.")
        candidate = normalize_hash(sha1_matches[0])
        if is_valid_hash(candidate, "sha1"):
            data.sha1 = candidate

    sha256_matches = _SHA256_RE.findall(text)
    if sha256_matches:
        unique_sha256 = {normalize_hash(s) for s in sha256_matches}
        if len(unique_sha256) > 1:
            data.warnings.append("Multiple different SHA-256 checksums found in log; using first valid value.")
        candidate = normalize_hash(sha256_matches[0])
        if is_valid_hash(candidate, "sha256"):
            data.sha256 = candidate

    verify_match = _VERIFY_RE.search(text)
    if verify_match:
        data.verified = verify_match.group(1).strip().lower() == "verified"
        if not data.verified:
            data.warnings.append("FTK Imager log reports checksum MISMATCH during verification.")

    if not data.md5 and not data.sha1 and not data.sha256:
        data.warnings.append("No MD5, SHA-1, or SHA-256 checksum found in this log.")

    return data


def parse_ftk_log_file(path: str | Path) -> FTKLogData:
    """Read and parse an FTK Imager log file from disk."""
    file_path = Path(path)
    content = file_path.read_text(encoding="utf-8", errors="replace")
    return parse_ftk_log_text(content)


def build_ftk_diff(existing: EvidenceItem, parsed: FTKLogData) -> dict[str, dict[str, str]]:
    """Return field-by-field preview of proposed FTK log imports.

    Each entry has:
      {"current": <current value>, "proposed": <log value>, "conflict": "yes"|"no"}
    Never mutates `existing`.
    """
    candidates = {
        "md5": parsed.md5,
        "sha1": parsed.sha1,
        "sha256": parsed.sha256,
        "size": parsed.size,
        "size_unit": parsed.size_unit,
        "imaging_tool": parsed.imaging_tool,
        "imaging_tool_version": parsed.imaging_tool_version,
    }
    diff: dict[str, dict[str, str]] = {}
    for field_name, proposed in candidates.items():
        if not proposed:
            continue
        current = str(getattr(existing, field_name, "") or "").strip()
        if current == proposed:
            continue
        diff[field_name] = {
            "current": current,
            "proposed": proposed,
            "conflict": "yes" if current else "no",
        }
    return diff

