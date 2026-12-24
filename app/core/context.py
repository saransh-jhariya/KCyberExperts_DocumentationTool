"""Build Jinja template rendering context from a validated CaseModel.

Developed by Saransh Jhariya.

Shared by both render/docx.py (v1) and render/latex.py (v1.1).
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any

from app.core.hashing import normalize_hash
from app.core.models import CaseModel, EvidenceItem, OfficerProfile

CHECKED = "☒"
UNCHECKED = "☐"


def _cb(flag: bool) -> str:
    return CHECKED if flag else UNCHECKED


def fmt_date_dot(value: date | datetime | None) -> str:
    return value.strftime("%d.%m.%Y") if value else ""


def fmt_date_dash(value: date | datetime | None) -> str:
    return value.strftime("%d-%m-%Y") if value else ""


def fmt_date_slash(value: date | datetime | None) -> str:
    return value.strftime("%d/%m/%Y") if value else ""


def fmt_time_12(value: datetime | None) -> str:
    return value.strftime("%I:%M %p") if value else ""


def fmt_time_12_lower(value: datetime | None) -> str:
    if not value:
        return ""
    return value.strftime("%I:%M %p").lstrip("0").lower()


def fmt_time_dot(value: datetime | None) -> str:
    return value.strftime("%I.%M %p") if value else ""


def _effective_end(start: datetime, end: datetime) -> datetime:
    if end < start and end.date() == start.date():
        return end + timedelta(days=1)
    return end


def compute_total_hours(time_in: datetime | None, time_out: datetime | None) -> str:
    if not time_in or not time_out:
        return ""
    end = _effective_end(time_in, time_out)
    minutes = int(round((end - time_in).total_seconds() / 60))
    if minutes < 0:
        return ""
    hrs, rem = divmod(minutes, 60)
    if rem == 0:
        return f"{hrs:02d} hr = {hrs:02d} hrs"
    return f"{hrs:02d} hr {rem:02d} min"


def derive_trade_name(case_name: str, explicit_trade_name: str) -> str:
    if explicit_trade_name.strip():
        return explicit_trade_name.strip()
    return re.sub(r"^\s*m/s\.?\s+", "", case_name.strip(), flags=re.IGNORECASE)


def _format_officer_full(officer: OfficerProfile) -> str:
    parts = [p for p in [f"{officer.salutation} {officer.name}".strip(), officer.designation, officer.office] if p]
    return ", ".join(parts)


def _format_officer_name(officer: OfficerProfile) -> str:
    return f"{officer.salutation} {officer.name}".strip()


def _format_tool_display(item: EvidenceItem) -> str:
    base = " ".join(p for p in [item.imaging_tool.strip(), item.imaging_tool_version.strip()] if p)
    if item.acquisition_method.strip() and item.acquisition_method.strip().lower() not in base.lower():
        return f"{base}, {item.acquisition_method.strip()}" if base else item.acquisition_method.strip()
    return base


def _format_evidence_dict(sr_no: int, item: EvidenceItem) -> dict[str, Any]:
    size_display = f"{item.size} {item.size_unit}".strip()
    id_line = f"{item.identifier_label}: {item.identifier_value}" if item.identifier_label else item.identifier_value
    short_label = item.identifier_value
    if item.description.strip().lower().startswith("folder"):
        short_label = f"Folder Name: {item.identifier_value}"
    elif "email" in item.description.strip().lower():
        short_label = f"Email {item.identifier_value}"
    elif item.description.strip():
        short_label = f"{item.description.strip()} {item.identifier_value}".strip()

    return {
        "sr_no": sr_no,
        "evidence_type": item.custom_type if item.evidence_type == "Other" and item.custom_type else item.evidence_type,
        "category_group": item.category_group,
        "description": item.description,
        "identifier_label": item.identifier_label,
        "identifier_value": item.identifier_value,
        "identifier_line": id_line,
        "short_label": short_label,
        "make": item.make,
        "model": item.model,
        "serial_no": item.serial_no,
        "size": item.size,
        "size_unit": item.size_unit,
        "size_display": size_display,
        "md5": normalize_hash(item.md5),
        "sha1": normalize_hash(item.sha1),
        "sha256": normalize_hash(item.sha256),
        "other_hash": item.other_hash.strip(),
        "imaging_tool": item.imaging_tool,
        "imaging_tool_version": item.imaging_tool_version,
        "acquisition_method": item.acquisition_method,
        "tool_display": _format_tool_display(item),
        "action_taken": item.action_taken,
    }


def _unique_tools(items: list[EvidenceItem]) -> list[str]:
    tools: list[str] = []
    for item in items:
        if item.acquisition_method.strip() and item.acquisition_method.strip() not in tools:
            tools.append(item.acquisition_method.strip())
        primary = " ".join(p for p in [item.imaging_tool.strip(), item.imaging_tool_version.strip()] if p)
        if primary and primary not in tools:
            tools.append(primary)
    return tools


def build_context(case_model: CaseModel) -> dict[str, Any]:
    """Convert a CaseModel into the Jinja rendering context dict."""
    c = case_model.case
    p = case_model.people
    d = case_model.dates
    opts = case_model.options
    scr = case_model.service_call

    case_premises = f"{c.case_name} (GSTIN- {c.gstin}), {c.address}"
    trade_name = derive_trade_name(c.case_name, p.party.trade_name)
    party_full_line = ", ".join(x for x in [p.party.name, p.party.role, trade_name] if x)

    officer = p.officer
    case_officer = p.case_officer if (p.case_officer and p.case_officer.name.strip()) else officer
    examiner = p.examiner
    examiner_salutation_name = f"{examiner.salutation} {examiner.name}".strip()

    evidence_rows = [_format_evidence_dict(i, item) for i, item in enumerate(case_model.evidence, start=1)]
    evidence_no_range = "1" if len(evidence_rows) == 1 else (f"1-{len(evidence_rows)}" if evidence_rows else "")

    dop = d.dop or d.dos
    part_a_date = d.part_a_date or d.dos

    extraction_date_display = ""
    if d.extraction_start and d.extraction_end:
        eff_end = _effective_end(d.extraction_start, d.extraction_end)
        if eff_end.date() != d.extraction_start.date():
            extraction_date_display = f"{fmt_date_slash(d.extraction_start)}-{fmt_date_slash(eff_end)}"
        else:
            extraction_date_display = fmt_date_slash(d.extraction_start)
    elif d.extraction_start:
        extraction_date_display = fmt_date_slash(d.extraction_start)

    has_md5 = any(bool(item.md5.strip()) for item in case_model.evidence)
    has_sha1 = any(bool(item.sha1.strip()) for item in case_model.evidence)
    has_sha256 = any(bool(item.sha256.strip()) for item in case_model.evidence)
    has_other_hash = any(bool(item.other_hash.strip()) for item in case_model.evidence)

    tools_list = _unique_tools(case_model.evidence)

    pd_rows = [
        {
            "size_gb": pd.size_gb,
            "total_used": pd.total_used,
            "issued_kcyber": pd.issued_kcyber,
            "issued_dept": pd.issued_dept,
            "issued_dept_display": str(pd.issued_dept) if pd.issued_dept > 0 else "-",
        }
        for pd in scr.pendrives
    ]

    scr_examiners = []
    for ex in scr.examiners:
        ti = ex.time_in or d.time_in
        to = ex.time_out or d.time_out
        if ti and to:
            ts = f"{fmt_date_dash(ti)} ({fmt_time_12(ti)}) to {fmt_date_dash(to)} ({fmt_time_12(to)})"
        else:
            ts = ""
        scr_examiners.append({"name": ex.name or examiner.name, "time_range_display": ts})
    if not scr_examiners and examiner.name:
        ts = ""
        if d.time_in and d.time_out:
            ts = f"{fmt_date_dash(d.time_in)} ({fmt_time_12(d.time_in)}) to {fmt_date_dash(d.time_out)} ({fmt_time_12(d.time_out)})"
        scr_examiners.append({"name": examiner.name, "time_range_display": ts})

    total_hours_text = d.total_hours_override.strip() or compute_total_hours(d.time_in, d.time_out)

    works = set(scr.works_performed)
    handling = set(opts.evidence_handling)
    src = set(opts.source_device_types)
    own = set(opts.ownership)

    cb = {
        "sys_on": _cb(opts.system_state == "On"),
        "sys_off": _cb(opts.system_state == "Off"),
        "sys_hibernation": _cb(opts.system_state == "Hibernation"),
        "shutdown_normal": _cb(opts.shutdown_type == "Normal"),
        "shutdown_power": _cb(opts.shutdown_type == "Power Plug pulled"),
        "shutdown_battery": _cb(opts.shutdown_type == "Battery Removed"),
        "encrypted_yes": _cb(opts.encrypted == "Yes"),
        "encrypted_no": _cb(opts.encrypted == "No"),
        "handle_seizure": _cb("Seizure" in handling),
        "handle_preview": _cb("Forensic Previewing" in handling or "Previewing" in handling),
        "handle_imaging": _cb("Backup & Imaging" in handling),
        "hash_yes": _cb(opts.hash_calculated),
        "hash_no": _cb(not opts.hash_calculated),
        "algo_md5": _cb(has_md5),
        "algo_sha1": _cb(has_sha1),
        "algo_sha256": _cb(has_sha256),
        "algo_other": _cb(has_other_hash),
        "src_computer": _cb("Computer / Storage Media" in src),
        "src_dvr": _cb("DVR" in src),
        "src_mobile": _cb("Mobile" in src),
        "src_flash": _cb("Flash Drive" in src),
        "src_cddvd": _cb("CD/DVD" in src),
        "src_server": _cb("Server" in src),
        "src_cloud": _cb("Cloud" in src),
        "src_other": _cb("Other" in src),
        "own_owned": _cb("Owned" in own),
        "own_maintained": _cb("Maintained" in own),
        "own_managed": _cb("Managed" in own),
        "own_operated": _cb("Operated" in own),
        "work_acquisition": _cb("Data Acquisition" in works),
        "work_extraction": _cb("Data Extraction" in works),
        "work_analysis": _cb("Data Analysis" in works),
        "work_recovery": _cb("Data Recovery" in works),
        "work_raw_backup": _cb("Data Raw Backup" in works),
        "work_email_backup": _cb("Email Backup" in works),
        "work_cloud_acq": _cb("Cloud Acquisition" in works),
        "work_other": _cb("Other Works" in works),
    }

    return {
        "file_no": c.file_no,
        "case_name": c.case_name,
        "gstin": c.gstin.upper(),
        "address": c.address,
        "case_premises": case_premises,
        "agency": c.office.agency_line,
        "office_label": c.office.label,
        "legal_section_wording": c.office.legal_section_wording,
        "company_city": case_model.company_city,
        "dos_dot": fmt_date_dot(d.dos),
        "dos_dash": fmt_date_dash(d.dos),
        "dos_slash": fmt_date_slash(d.dos),
        "dop_dot": fmt_date_dot(dop),
        "part_a_date_slash": fmt_date_slash(part_a_date),
        "coc_received_date_dash": fmt_date_dash(d.coc_received_at),
        "coc_received_date_slash": fmt_date_slash(d.coc_received_at),
        "coc_received_time_12": fmt_time_12(d.coc_received_at),
        "coc_received_time_12_lower": fmt_time_12_lower(d.coc_received_at),
        "coc_done_date_slash": fmt_date_slash(d.coc_done_at),
        "coc_done_time_12_lower": fmt_time_12_lower(d.coc_done_at),
        "extraction_date_display": extraction_date_display,
        "extraction_start_time": fmt_time_dot(d.extraction_start),
        "extraction_end_time": fmt_time_dot(d.extraction_end),
        "time_in_display": f"{fmt_date_dash(d.time_in)} {fmt_time_12(d.time_in)}".strip(),
        "time_out_display": f"{fmt_date_dash(d.time_out)} {fmt_time_12(d.time_out)}".strip(),
        "total_hours_text": total_hours_text,
        "total_devices_imaged": len(evidence_rows),
        "evidence": evidence_rows,
        "evidence_no_range": evidence_no_range,
        "imaging_tools_list": tools_list,
        "imaging_tools_summary": ", ".join(tools_list),
        "master": case_model.master_copy.model_dump(),
        "working": case_model.working_copy.model_dump(),
        "party": {
            "name": p.party.name,
            "role": p.party.role,
            "trade_name": trade_name,
            "full_line": party_full_line,
        },
        "officer": {
            "salutation": officer.salutation,
            "name": officer.name,
            "salutation_name": _format_officer_name(officer),
            "designation": officer.designation,
            "office": officer.office,
            "full_line": _format_officer_full(officer),
        },
        "case_officer": {
            "salutation": case_officer.salutation,
            "name": case_officer.name,
            "salutation_name": _format_officer_name(case_officer),
            "designation": case_officer.designation,
            "office": case_officer.office,
            "full_line": _format_officer_full(case_officer),
        },
        "examiner": {
            "salutation": examiner.salutation,
            "name": examiner.name,
            "salutation_name": examiner_salutation_name,
            "designation": examiner.designation,
            "company": examiner.company,
            "company_full": examiner.company_full,
        },
        "options": opts.model_dump(),
        "scr": {
            "job_form_no": scr.job_form_no,
            "pendrives": pd_rows,
            "pd_total_used": sum(r["total_used"] for r in pd_rows),
            "pd_total_kcyber": sum(r["issued_kcyber"] for r in pd_rows),
            "pd_total_dept": sum(r["issued_dept"] for r in pd_rows),
            "examiners": scr_examiners,
        },
        "cb": cb,
        "developer": "Saransh Jhariya",
    }
