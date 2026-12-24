"""Pydantic v2 data schema for the Forensic Documentation Tool.

Developed by Saransh Jhariya.

Design rules:
- One schema drives the Streamlit dashboard, validation, DOCX renderer (v1),
  and LaTeX renderer (v1.1).
- Never invent, autocorrect, or silently default hashes, serial numbers, GSTINs,
  dates, or legal section wording.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class OfficePreset(StrictModel):
    key: str = ""
    label: str = ""
    department: str = ""
    city: str = ""
    template_dir: str = "cgst"
    agency_line: str = ""
    legal_section_wording: str = ""


class CaseInfo(StrictModel):
    file_no: str = ""
    case_name: str = ""
    gstin: str = ""
    address: str = ""
    office: OfficePreset = Field(default_factory=OfficePreset)


class PartyInfo(StrictModel):
    name: str = ""
    role: str = ""
    trade_name: str = ""


class OfficerProfile(StrictModel):
    salutation: str = ""
    name: str = ""
    designation: str = ""
    office: str = ""


class ExaminerProfile(StrictModel):
    salutation: str = "Mr."
    name: str = ""
    designation: str = "Cyber Forensic Analyst"
    company: str = "KCyber Experts Pvt. Ltd."
    company_full: str = "KCyber Experts Private Limited"


class PeopleInfo(StrictModel):
    party: PartyInfo = Field(default_factory=PartyInfo)
    officer: OfficerProfile = Field(default_factory=OfficerProfile)
    case_officer: OfficerProfile | None = None
    examiner: ExaminerProfile = Field(default_factory=ExaminerProfile)


class DatesAndTimes(StrictModel):
    dos: date | None = None
    dop: date | None = None
    part_a_date: date | None = None
    coc_received_at: datetime | None = None
    coc_done_at: datetime | None = None
    extraction_start: datetime | None = None
    extraction_end: datetime | None = None
    time_in: datetime | None = None
    time_out: datetime | None = None
    total_hours_override: str = ""


class EvidenceItem(StrictModel):
    evidence_type: str = ""
    custom_type: str = ""
    category_group: str = ""
    description: str = ""
    identifier_label: str = "Folder Name"
    identifier_value: str = ""
    make: str = ""
    model: str = ""
    serial_no: str = ""
    size: str = ""
    size_unit: Literal["KB", "MB", "GB", "TB", "Bytes"] = "MB"
    md5: str = ""
    sha1: str = ""
    sha256: str = ""
    other_hash: str = ""
    imaging_tool: str = "Exterro® FTK® Imager"
    imaging_tool_version: str = ""
    acquisition_method: str = ""
    action_taken: str = "Forensic Imaging & Backup"


class StorageDevice(StrictModel):
    make: str = ""
    model: str = ""
    size_gb: str = ""
    serial_no: str = ""


class PendriveEntry(StrictModel):
    size_gb: str = ""
    total_used: int = 0
    issued_kcyber: int = 0
    issued_dept: int = 0


class ExaminerStamp(StrictModel):
    name: str = ""
    time_in: datetime | None = None
    time_out: datetime | None = None


class ServiceCallReportData(StrictModel):
    job_form_no: str = ""
    works_performed: list[str] = Field(
        default_factory=lambda: [
            "Data Acquisition",
            "Data Raw Backup",
        ]
    )
    pendrives: list[PendriveEntry] = Field(default_factory=list)
    examiners: list[ExaminerStamp] = Field(default_factory=list)


class FormOptions(StrictModel):
    system_state: Literal["On", "Off", "Hibernation", "N.A."] = "N.A."
    visible_on_screen: str = "N/A"
    volatile_memory_collected: str = "NA"
    shutdown_type: Literal["Normal", "Power Plug pulled", "Battery Removed", "N/A"] = "N/A"
    encrypted: Literal["Yes", "No", "N/A"] = "N/A"
    encryption_software: str = "N/A"
    evidence_handling: list[str] = Field(default_factory=lambda: ["Backup & Imaging"])
    source_device_types: list[str] = Field(default_factory=list)
    source_device_other: str = ""
    ownership: list[str] = Field(default_factory=lambda: ["Owned"])
    hash_calculated: bool = True
    include_extraction_on_labels: bool = True


class DocumentSelection(StrictModel):
    part_b: bool = True
    chain_of_custody: bool = True
    decf: bool = True
    part_a: bool = True
    extraction_report: bool = True
    labels: bool = True
    service_call_report: bool = True


class ValidationOverride(StrictModel):
    field: str
    message: str
    reason: str = ""
    timestamp: str = ""


class CaseModel(StrictModel):
    case_id: str | None = None
    case: CaseInfo = Field(default_factory=CaseInfo)
    people: PeopleInfo = Field(default_factory=PeopleInfo)
    dates: DatesAndTimes = Field(default_factory=DatesAndTimes)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    master_copy: StorageDevice = Field(default_factory=StorageDevice)
    working_copy: StorageDevice = Field(default_factory=StorageDevice)
    service_call: ServiceCallReportData = Field(default_factory=ServiceCallReportData)
    options: FormOptions = Field(default_factory=FormOptions)
    documents: DocumentSelection = Field(default_factory=DocumentSelection)
    warning_overrides: list[ValidationOverride] = Field(default_factory=list)
    company_city: str = "Nagpur"
    notes: str = ""

