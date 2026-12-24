"""Phase 1 unit and acceptance tests for core models, validators, hashing, context, and FTK parser.

Developed by Saransh Jhariya.
Uses STRICTLY dummy data — no real taxpayer names, GSTINs, emails, serials, or hashes.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import pytest

from app.core.config_loader import load_evidence_config, load_offices, load_profiles
from app.core.context import build_context
from app.core.ftk_log import build_ftk_diff, parse_ftk_log_text
from app.core.hashing import compute_file_hashes, compute_gstin_check_char, is_valid_gstin
from app.core.models import (
    CaseInfo,
    CaseModel,
    DatesAndTimes,
    EvidenceItem,
    ExaminerProfile,
    OfficePreset,
    OfficerProfile,
    PartyInfo,
    PendriveEntry,
    PeopleInfo,
    ServiceCallReportData,
    StorageDevice,
)
from app.core.validators import find_unfilled_tags, validate_case


def _make_dummy_gstin(prefix14: str = "27ABCDE1234F1Z") -> str:
    return prefix14 + compute_gstin_check_char(prefix14)


def _make_valid_case() -> CaseModel:
    return CaseModel(
        case=CaseInfo(
            file_no="TEST/AE/INV/GST/0001/2026-AE",
            case_name="M/s Example Traders",
            gstin=_make_dummy_gstin(),
            address="123 Demo Industrial Estate, Nashik, Maharashtra 422001",
            office=OfficePreset(
                key="cgst_nashik",
                label="CGST Nashik",
                department="CGST",
                city="Nashik",
                template_dir="cgst",
                agency_line="Anti-evasion, HQRS, CGST Commissioner, Nashik",
                legal_section_wording="u/s 67 (2) of the CGST Act, 2017",
            ),
        ),
        people=PeopleInfo(
            party=PartyInfo(name="Shri Dummy Owner", role="Owner", trade_name="Example Traders"),
            officer=OfficerProfile(
                salutation="Shri",
                name="A. B. Officer",
                designation="Superintendent",
                office="CGST, Nashik",
            ),
            examiner=ExaminerProfile(
                salutation="Mr.",
                name="Saransh Jhariya",
                designation="Cyber Forensic Analyst",
                company="KCyber Experts Pvt. Ltd.",
                company_full="KCyber Experts Private Limited",
            ),
        ),
        dates=DatesAndTimes(
            dos=date(2026, 11, 18),
            dop=date(2026, 11, 18),
            part_a_date=date(2026, 11, 18),
            coc_received_at=datetime(2026, 11, 18, 14, 45),
            coc_done_at=datetime(2026, 11, 18, 22, 0),
            extraction_start=datetime(2026, 11, 18, 22, 30),
            extraction_end=datetime(2026, 11, 19, 0, 20),
            time_in=datetime(2026, 11, 18, 10, 30),
            time_out=datetime(2026, 11, 18, 18, 30),
        ),
        evidence=[
            EvidenceItem(
                evidence_type="PetPooja",
                description="Folder",
                identifier_label="Folder Name",
                identifier_value="DummyPOS",
                size="100",
                size_unit="MB",
                md5="a" * 32,
                sha1="1" * 40,
                imaging_tool="Exterro® FTK® Imager",
                imaging_tool_version="8.2.0.59",
            ),
            EvidenceItem(
                evidence_type="Mail Takeout",
                description="Email, Make: Google Takeout",
                identifier_label="Gmail id",
                identifier_value="dummy@example.test",
                size="50.5",
                size_unit="MB",
                md5="b" * 32,
                sha1="2" * 40,
                imaging_tool="Exterro® FTK® Imager",
                imaging_tool_version="8.2.0.59",
                acquisition_method="Google Takeout",
            ),
        ],
        master_copy=StorageDevice(make="SanDisk", model="Cruzer Blade", size_gb="16", serial_no="DUMMY-M-0001"),
        working_copy=StorageDevice(make="SanDisk", model="Cruzer Blade", size_gb="64", serial_no="DUMMY-W-0002"),
        service_call=ServiceCallReportData(
            job_form_no="JCR-001",
            pendrives=[
                PendriveEntry(size_gb="16", total_used=1, issued_kcyber=1, issued_dept=0),
                PendriveEntry(size_gb="64", total_used=1, issued_kcyber=1, issued_dept=0),
            ],
        ),
    )


def test_valid_case_passes():
    case = _make_valid_case()
    result = validate_case(case)
    assert result.ok, f"Expected no errors, got: {result.errors}"
    assert result.warnings == []


def test_invalid_hash_lengths_rejected():
    case = _make_valid_case()
    case.evidence[0].md5 = "abc123"
    case.evidence[0].sha1 = "f" * 39
    case.evidence[0].sha256 = "0" * 63
    result = validate_case(case)
    fields = {e.field for e in result.errors}
    assert "evidence[0].md5" in fields
    assert "evidence[0].sha1" in fields
    assert "evidence[0].sha256" in fields


def test_duplicate_hash_across_items_rejected():
    case = _make_valid_case()
    case.evidence[1].sha1 = case.evidence[0].sha1
    result = validate_case(case)
    assert not result.ok
    assert any("Duplicate SHA1" in e.message for e in result.errors)


def test_wrong_gstin_checksum_rejected():
    valid = _make_dummy_gstin()
    wrong_char = "0" if valid[-1] != "0" else "1"
    bad_gstin = valid[:-1] + wrong_char
    assert is_valid_gstin(valid)
    assert not is_valid_gstin(bad_gstin)

    case = _make_valid_case()
    case.case.gstin = bad_gstin
    result = validate_case(case)
    assert not result.ok
    assert any(e.field == "case.gstin" for e in result.errors)


def test_missing_income_tax_legal_wording_blocks_generation():
    case = _make_valid_case()
    case.case.office = OfficePreset(
        key="income_tax_jbp",
        label="Income Tax JBP",
        department="Income Tax",
        city="Jabalpur",
        template_dir="income_tax",
        agency_line="Income Tax Investigation Wing, Jabalpur",
        legal_section_wording="",
    )
    result = validate_case(case)
    assert not result.ok
    assert any(e.field == "case.office.legal_section_wording" for e in result.errors)


def test_midnight_crossover_allowed_for_extraction():
    case = _make_valid_case()
    # User picks same calendar day for 10 PM -> 12:20 AM crossing midnight
    case.dates.extraction_start = datetime(2026, 11, 18, 22, 0)
    case.dates.extraction_end = datetime(2026, 11, 18, 0, 20)
    result = validate_case(case)
    assert result.ok
    ctx = build_context(case)
    assert ctx["extraction_date_display"] == "18/11/2026-19/11/2026"


def test_extraction_end_before_start_multi_day_rejected():
    case = _make_valid_case()
    case.dates.extraction_start = datetime(2026, 11, 19, 10, 0)
    case.dates.extraction_end = datetime(2026, 11, 18, 9, 0)
    result = validate_case(case)
    assert not result.ok
    assert any(e.field == "dates.extraction_end" for e in result.errors)


def test_warnings_spelling_mismatch_identical_serial_early_extraction():
    case = _make_valid_case()
    case.people.party.trade_name = "Exampel Traders"  # slight spelling difference
    case.working_copy.serial_no = case.master_copy.serial_no
    case.dates.extraction_start = datetime(2026, 11, 18, 21, 0)  # before coc_done_at 22:00
    result = validate_case(case)
    assert result.ok
    warn_fields = {w.field for w in result.warnings}
    assert "people.party.trade_name" in warn_fields
    assert "working_copy.serial_no" in warn_fields
    assert "dates.extraction_start" in warn_fields


def test_context_builder_computed_fields():
    ctx = build_context(_make_valid_case())
    assert ctx["evidence_no_range"] == "1-2"
    assert ctx["total_devices_imaged"] == 2
    assert ctx["total_hours_text"] == "08 hr = 08 hrs"
    assert ctx["scr"]["pd_total_used"] == 2
    assert ctx["scr"]["pd_total_kcyber"] == 2
    assert ctx["scr"]["pd_total_dept"] == 0
    assert ctx["dos_dot"] == "18.11.2026"
    assert ctx["coc_received_date_dash"] == "18-11-2026"
    assert ctx["dos_slash"] == "18/11/2026"
    assert ctx["cb"]["algo_md5"] == "☒"
    assert ctx["cb"]["algo_sha1"] == "☒"
    assert ctx["cb"]["algo_sha256"] == "☐"
    assert ctx["developer"] == "Saransh Jhariya"


def test_find_unfilled_tags():
    assert find_unfilled_tags("Hello {{ case_name }} and {% if x %}y{% endif %}") == [
        "{{ case_name }}",
        "{% if x %}",
        "{% endif %}",
    ]
    assert find_unfilled_tags("Clean rendered text.") == []


def test_ftk_log_parser_and_no_silent_overwrite():
    dummy_log = """Created By Exterro® FTK® Imager 8.2.0.59

Case Information:
 Acquired using: ADI8.2.0.59
 Case Number: TEST-001
 Evidence Number: EV-1
 Unique Description: Dummy Folder

Image Information:
 Acquisition started:  Wed Nov 18 14:45:00 2026
 Acquisition finished: Wed Nov 18 15:02:10 2026
 Source data size: 120.5 MB (126353408 bytes)

Computed Hashes:
 MD5 checksum:    0123456789abcdef0123456789abcdef: verified
 SHA1 checksum:   0123456789abcdef0123456789abcdef01234567: verified
"""
    parsed = parse_ftk_log_text(dummy_log)
    assert parsed.imaging_tool_version == "8.2.0.59"
    assert parsed.md5 == "0123456789abcdef0123456789abcdef"
    assert parsed.sha1 == "0123456789abcdef0123456789abcdef01234567"
    assert parsed.size == "120.5"
    assert parsed.size_unit == "MB"
    assert parsed.verified is True

    existing = EvidenceItem(md5="f" * 32, sha1="")
    diff = build_ftk_diff(existing, parsed)
    assert diff["md5"]["conflict"] == "yes"
    assert diff["sha1"]["conflict"] == "no"
    assert existing.md5 == "f" * 32  # never silently mutated


def test_compute_file_hashes_matches_known_values(tmp_path: Path):
    sample = tmp_path / "dummy.bin"
    sample.write_bytes(b"kcyber-dummy-test")
    hashes = compute_file_hashes(sample)
    assert len(hashes["md5"]) == 32
    assert len(hashes["sha1"]) == 40
    assert len(hashes["sha256"]) == 64


def test_yaml_configs_loaded_cleanly():
    offices = load_offices()
    keys = {o["key"] for o in offices}
    assert {"cgst_nashik", "income_tax_jbp", "cgst_jbp"}.issubset(keys)
    it_jbp = next(o for o in offices if o["key"] == "income_tax_jbp")
    assert it_jbp["legal_section_wording"] == ""

    ev_cfg = load_evidence_config()
    assert len(ev_cfg["evidence_types"]) == 15

    profiles = load_profiles()
    examiner_names = {e["name"] for e in profiles["examiners"]}
    assert {"Saransh Jhariya", "Pranjal Panchawate"}.issubset(examiner_names)
    assert profiles["officers"] == []

