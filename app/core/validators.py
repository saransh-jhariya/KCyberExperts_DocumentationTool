"""Case and output validation rules for the Forensic Documentation Tool.

Developed by Saransh Jhariya.

Errors block document generation. Warnings can be overridden by the analyst
with an audit entry recorded in warning_overrides / manifest.json.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from typing import Literal

from app.core.hashing import is_valid_gstin, is_valid_hash, normalize_hash
from app.core.models import CaseModel

_UNFILLED_TAG_RE = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\}", re.DOTALL)


@dataclass(frozen=True)
class ValidationIssue:
    severity: Literal["error", "warning"]
    field: str
    message: str


@dataclass
class ValidationResult:
    errors: list[ValidationIssue] = field(default_factory=list)
    warnings: list[ValidationIssue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return len(self.errors) == 0

    def add_error(self, field_name: str, message: str) -> None:
        self.errors.append(ValidationIssue("error", field_name, message))

    def add_warning(self, field_name: str, message: str) -> None:
        self.warnings.append(ValidationIssue("warning", field_name, message))


def find_unfilled_tags(text: str) -> list[str]:
    """Return any unfilled Jinja placeholders left in rendered output text."""
    return [match.group(0) for match in _UNFILLED_TAG_RE.finditer(text)]


def _normalize_business_name(name: str) -> str:
    cleaned = re.sub(r"^\s*m/s\.?\s+", "", name.strip(), flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).lower()


def _is_end_before_start(start: datetime, end: datetime, allow_midnight_wrap: bool) -> bool:
    if end >= start:
        return False
    if allow_midnight_wrap and start.date() == end.date():
        # Only wrap when crossing midnight (e.g., 10:00 PM -> 12:20 AM same picked date)
        wrapped_end = end + timedelta(days=1)
        if wrapped_end - start <= timedelta(hours=24):
            return False
    return True


def _require(result: ValidationResult, value: str | None, field_name: str, label: str) -> None:
    if not value or not value.strip():
        result.add_error(field_name, f"{label} is required.")


def validate_case(case_model: CaseModel) -> ValidationResult:
    """Validate a CaseModel against all PRD error and warning rules."""
    result = ValidationResult()
    docs = case_model.documents

    # 1. Core case details
    _require(result, case_model.case.case_name, "case.case_name", "Case Name")
    _require(result, case_model.case.address, "case.address", "Premises Address")
    if docs.part_b or docs.chain_of_custody or docs.extraction_report:
        _require(result, case_model.case.file_no, "case.file_no", "File No.")

    # GSTIN format & checksum
    if not case_model.case.gstin.strip():
        result.add_error("case.gstin", "GSTIN is required.")
    elif not is_valid_gstin(case_model.case.gstin):
        result.add_error(
            "case.gstin",
            f"Invalid GSTIN format or check digit: {case_model.case.gstin!r}.",
        )

    # Office & legal wording (blocks generation for presets missing legal wording)
    _require(result, case_model.case.office.label, "case.office.label", "Office")
    if docs.part_b:
        _require(
            result,
            case_model.case.office.agency_line,
            "case.office.agency_line",
            "Office agency line ('on behalf of')",
        )
        if not case_model.case.office.legal_section_wording.strip():
            result.add_error(
                "case.office.legal_section_wording",
                f"Legal section wording is missing for office '{case_model.case.office.label or 'Unknown'}'. "
                "Generation is blocked until the correct statutory wording is supplied.",
            )

    # 2. People
    _require(result, case_model.people.party.name, "people.party.name", "Party / Taxpayer Name")
    _require(result, case_model.people.party.role, "people.party.role", "Party Role")
    _require(result, case_model.people.officer.name, "people.officer.name", "Officer Name")
    _require(result, case_model.people.officer.designation, "people.officer.designation", "Officer Designation")
    _require(result, case_model.people.officer.office, "people.officer.office", "Officer Office")
    _require(result, case_model.people.examiner.name, "people.examiner.name", "Examiner Name")
    _require(result, case_model.people.examiner.designation, "people.examiner.designation", "Examiner Designation")
    _require(result, case_model.people.examiner.company, "people.examiner.company", "Examiner Company")

    # Warning: business name mismatch (e.g. Example Traders vs Exampel Traders)
    trade_name = case_model.people.party.trade_name.strip()
    case_name = case_model.case.case_name.strip()
    if trade_name and case_name:
        norm_case = _normalize_business_name(case_name)
        norm_trade = _normalize_business_name(trade_name)
        if norm_case != norm_trade:
            ratio = SequenceMatcher(None, norm_case, norm_trade).ratio()
            if ratio >= 0.70:
                result.add_warning(
                    "people.party.trade_name",
                    f"Possible spelling mismatch between Case Name ({case_name!r}) "
                    f"and Trade Name ({trade_name!r}).",
                )
            else:
                result.add_warning(
                    "people.party.trade_name",
                    f"Trade Name ({trade_name!r}) differs from Case Name ({case_name!r}).",
                )

    # 3. Dates & times
    dates = case_model.dates
    if docs.part_b or docs.decf:
        if dates.dos is None:
            result.add_error("dates.dos", "Date of search (DOS) is required.")
    if docs.part_a and dates.part_a_date is None and dates.dos is None:
        result.add_error("dates.part_a_date", "Part A date (or Date of Search) is required.")
    if docs.chain_of_custody:
        if dates.coc_received_at is None:
            result.add_error("dates.coc_received_at", "Chain of Custody 'Received for imaging' date/time is required.")
        if dates.coc_done_at is None:
            result.add_error("dates.coc_done_at", "Chain of Custody 'Imaging and backup done' date/time is required.")
        if dates.coc_received_at and dates.coc_done_at:
            if _is_end_before_start(dates.coc_received_at, dates.coc_done_at, allow_midnight_wrap=True):
                result.add_error(
                    "dates.coc_done_at",
                    "Chain of Custody completion time is before received time.",
                )

    if docs.extraction_report:
        if dates.extraction_start is None:
            result.add_error("dates.extraction_start", "Extraction start date/time is required.")
        if dates.extraction_end is None:
            result.add_error("dates.extraction_end", "Extraction end date/time is required.")
        if dates.extraction_start and dates.extraction_end:
            if _is_end_before_start(dates.extraction_start, dates.extraction_end, allow_midnight_wrap=True):
                result.add_error(
                    "dates.extraction_end",
                    "Extraction end time is before start time.",
                )
        if dates.extraction_start and dates.coc_done_at and dates.extraction_start < dates.coc_done_at:
            result.add_warning(
                "dates.extraction_start",
                "Extraction starts before imaging is recorded as done in Chain of Custody.",
            )

    if docs.service_call_report:
        if dates.time_in is None:
            result.add_error("dates.time_in", "Service Call Report Time In is required.")
        if dates.time_out is None:
            result.add_error("dates.time_out", "Service Call Report Time Out is required.")
        if dates.time_in and dates.time_out:
            if _is_end_before_start(dates.time_in, dates.time_out, allow_midnight_wrap=True):
                result.add_error(
                    "dates.time_out",
                    "Service Call Report Time Out is before Time In.",
                )

    # 4. Storage copies
    needs_master = docs.part_b or docs.decf or docs.labels
    needs_working = docs.part_b or docs.decf or docs.extraction_report or docs.labels
    if needs_master:
        _require(result, case_model.master_copy.make, "master_copy.make", "Master copy make")
        _require(result, case_model.master_copy.model, "master_copy.model", "Master copy model")
        _require(result, case_model.master_copy.size_gb, "master_copy.size_gb", "Master copy size (GB)")
        _require(result, case_model.master_copy.serial_no, "master_copy.serial_no", "Master copy serial no.")
    if needs_working:
        _require(result, case_model.working_copy.make, "working_copy.make", "Working copy make")
        _require(result, case_model.working_copy.model, "working_copy.model", "Working copy model")
        _require(result, case_model.working_copy.size_gb, "working_copy.size_gb", "Working copy size (GB)")
        _require(result, case_model.working_copy.serial_no, "working_copy.serial_no", "Working copy serial no.")

    if (
        case_model.master_copy.serial_no.strip()
        and case_model.working_copy.serial_no.strip()
        and case_model.master_copy.serial_no.strip().lower()
        == case_model.working_copy.serial_no.strip().lower()
    ):
        result.add_warning(
            "working_copy.serial_no",
            "Master and Working copy serial numbers are identical.",
        )

    # 5. Evidence items & hash checks
    if not case_model.evidence:
        result.add_error("evidence", "At least one evidence item is required.")
        return result

    needs_hashes = (docs.part_b or docs.decf or docs.part_a) and case_model.options.hash_calculated
    seen_hashes: dict[tuple[str, str], int] = {}

    for idx, item in enumerate(case_model.evidence, start=1):
        prefix = f"evidence[{idx - 1}]"
        _require(result, item.description, f"{prefix}.description", f"Evidence {idx} description")
        _require(result, item.identifier_value, f"{prefix}.identifier_value", f"Evidence {idx} name/identifier")
        _require(result, item.size, f"{prefix}.size", f"Evidence {idx} size")

        if needs_hashes:
            if not item.md5.strip() and not item.sha1.strip() and not item.sha256.strip():
                result.add_error(
                    f"{prefix}.md5",
                    f"Evidence {idx} requires at least MD5 or SHA-1 (or SHA-256) hash.",
                )

        for algo in ("md5", "sha1", "sha256"):
            raw = getattr(item, algo, "")
            if not raw.strip():
                if algo in ("md5", "sha1") and needs_hashes:
                    result.add_error(
                        f"{prefix}.{algo}",
                        f"Evidence {idx} {algo.upper()} hash is required.",
                    )
                continue
            if not is_valid_hash(raw, algo):
                expected_len = {"md5": 32, "sha1": 40, "sha256": 64}[algo]
                result.add_error(
                    f"{prefix}.{algo}",
                    f"Evidence {idx} {algo.upper()} hash must be exactly {expected_len} hex characters.",
                )
                continue
            norm = normalize_hash(raw)
            key = (algo, norm)
            if key in seen_hashes:
                prev_idx = seen_hashes[key]
                result.add_error(
                    f"{prefix}.{algo}",
                    f"Duplicate {algo.upper()} hash detected: Evidence {idx} has the same hash as Evidence {prev_idx}.",
                )
            else:
                seen_hashes[key] = idx

    return result

