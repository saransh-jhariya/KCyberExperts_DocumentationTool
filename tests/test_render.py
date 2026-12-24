"""Phase 2 template rendering tests: 1, 2, and 6 items + zero tag leaks + case isolation.

Developed by Saransh Jhariya.
Uses STRICTLY dummy data.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from app.core.context import build_context
from app.core.hashing import compute_gstin_check_char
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
from app.render.base import DOCUMENTS
from app.render.docx import DocxRenderer, extract_docx_text, resolve_template_dir


def _dummy_gstin(prefix14: str) -> str:
    return prefix14 + compute_gstin_check_char(prefix14)


def _make_evidence_list(count: int, seed: str = "a") -> list[EvidenceItem]:
    items = []
    for i in range(1, count + 1):
        md5_char = format((i + (0 if seed == "a" else 8)) % 16, "x")
        sha_char = format((i + (2 if seed == "a" else 10)) % 16, "x")
        items.append(
            EvidenceItem(
                evidence_type="PetPooja" if i % 2 == 1 else "Mail Takeout",
                description="Folder" if i % 2 == 1 else "Email, Make: Google Takeout",
                identifier_label="Folder Name" if i % 2 == 1 else "Gmail id",
                identifier_value=f"DummyItem_{seed}_{i}" if i % 2 == 1 else f"dummy.{seed}.{i}@example.test",
                size=f"{10 * i}.5",
                size_unit="MB",
                md5=md5_char * 32,
                sha1=sha_char * 40,
                sha256=(format((i + 4) % 16, "x") * 64) if i == 3 else "",
                imaging_tool="Exterro® FTK® Imager",
                imaging_tool_version="8.2.0.59",
                acquisition_method="Google Takeout" if i % 2 == 0 else "",
                action_taken="Forensic Imaging & Backup",
            )
        )
    return items


def _make_case(name: str, marker: str, gstin_prefix: str, item_count: int) -> CaseModel:
    return CaseModel(
        case=CaseInfo(
            file_no=f"DUMMY/{marker}/001/2026",
            case_name=f"M/s {name}",
            gstin=_dummy_gstin(gstin_prefix),
            address=f"Plot {marker}, Demo Road, Nashik 422001",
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
            party=PartyInfo(name=f"Shri Party {marker}", role="Owner", trade_name=name),
            officer=OfficerProfile(
                salutation="Shri",
                name=f"Officer {marker}",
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
        evidence=_make_evidence_list(item_count, seed=marker.lower()),
        master_copy=StorageDevice(make="SanDisk", model="Cruzer Blade", size_gb="32", serial_no=f"SER-M-{marker}"),
        working_copy=StorageDevice(make="SanDisk", model="Cruzer Blade", size_gb="64", serial_no=f"SER-W-{marker}"),
        service_call=ServiceCallReportData(
            job_form_no=f"JCR-{marker}",
            pendrives=[
                PendriveEntry(size_gb="32", total_used=1, issued_kcyber=1, issued_dept=0),
                PendriveEntry(size_gb="64", total_used=1, issued_kcyber=1, issued_dept=0),
            ],
        ),
    )


def test_render_all_7_docs_for_1_2_and_6_items(tmp_path: Path):
    renderer = DocxRenderer()
    tpl_dir = resolve_template_dir("cgst")

    for count in (1, 2, 6):
        case = _make_case(f"AlphaCorp{count}", f"A{count}", "27ABCDE1234F1Z", count)
        val = validate_case(case)
        assert val.ok, f"Case with {count} items failed validation: {val.errors}"
        ctx = build_context(case)
        out_dir = tmp_path / f"items_{count}"
        for spec in DOCUMENTS:
            out_path = renderer.render_document(spec, ctx, out_dir, tpl_dir)
            assert out_path.exists()
            text = extract_docx_text(out_path)
            assert find_unfilled_tags(text) == [], f"Leftover tag in {out_path}"
            assert f"AlphaCorp{count}" in text or spec.key == "service_call_report"
            # Verify all evidence items appear
            for idx in range(1, count + 1):
                needle = f"DummyItem_a{count}_{idx}" if idx % 2 == 1 else f"dummy.a{count}.{idx}@example.test"
                assert needle in text, f"Missing {needle} in {out_path.name}"


def test_zero_leakage_between_two_cases(tmp_path: Path):
    renderer = DocxRenderer()
    tpl_dir = resolve_template_dir("cgst")

    case1 = _make_case("FirstUniqueEntity", "ONE", "27ABCDE1111F1Z", 2)
    case2 = _make_case("SecondDistinctFirm", "TWO", "27XYZAB2222G1Z", 2)

    dir1 = tmp_path / "case1"
    dir2 = tmp_path / "case2"
    ctx1 = build_context(case1)
    ctx2 = build_context(case2)
    for spec in DOCUMENTS:
        renderer.render_document(spec, ctx1, dir1, tpl_dir)
        out2 = renderer.render_document(spec, ctx2, dir2, tpl_dir)
        text2 = extract_docx_text(out2)
        for forbidden in ("FirstUniqueEntity", "DUMMY/ONE/001/2026", "SER-M-ONE", "SER-W-ONE", "Shri Party ONE", "Officer ONE"):
            assert forbidden not in text2, f"Leakage! Found {forbidden!r} in {out2.name}"


def test_templates_contain_no_fixed_typos_or_mojibake():
    tpl_dir = resolve_template_dir("cgst")
    for spec in DOCUMENTS:
        text = extract_docx_text(tpl_dir / spec.template_name)
        assert "BHARTIYA SAKSHA" not in text
        assert "2023 (BSA)]" not in text
        assert "Â®" not in text
        assert "G\u0412" not in text  # Cyrillic В in GB
        assert "Sanskruti" not in text
        assert "Sanskriti" not in text
        assert "Pavitrum" not in text
        assert "Pavitram" not in text

