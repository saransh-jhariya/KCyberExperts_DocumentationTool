"""Session state management for the Forensic Documentation Tool dashboard.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import streamlit as st

from app.core.config_loader import load_evidence_config, load_offices, load_profiles
from app.core.models import CaseModel, EvidenceItem, PendriveEntry


def new_blank_case() -> CaseModel:
    """Create a fresh, clean CaseModel with sensible non-sensitive UI defaults."""
    offices = load_offices()
    profiles = load_profiles()
    examiners = profiles.get("examiners", [])
    company = profiles.get("company", {})
    default_office = offices[0] if offices else {}
    default_examiner = examiners[0] if examiners else {}

    case = CaseModel(company_city=company.get("city", "Nagpur"))
    if default_office:
        case.case.office = case.case.office.model_validate(default_office)
    if default_examiner:
        case.people.examiner = case.people.examiner.model_validate(default_examiner)
    case.evidence = [
        EvidenceItem(
            evidence_type="PetPooja",
            description="Folder",
            identifier_label="Folder Name",
            imaging_tool=load_evidence_config().get("default_imaging_tool", "Exterro® FTK® Imager"),
        )
    ]
    case.service_call.pendrives = [
        PendriveEntry(size_gb="32", total_used=1, issued_kcyber=1, issued_dept=0),
        PendriveEntry(size_gb="64", total_used=1, issued_kcyber=1, issued_dept=0),
    ]
    return case


def ensure_state() -> CaseModel:
    if "case_model" not in st.session_state:
        st.session_state["case_model"] = new_blank_case()
    if "last_generation" not in st.session_state:
        st.session_state["last_generation"] = None
    return st.session_state["case_model"]


def set_case(case_model: CaseModel) -> None:
    st.session_state["case_model"] = case_model
    st.session_state["last_generation"] = None
    # Clear dynamic widget keys so loaded/new case values render freshly without cross-case residue.
    for key in list(st.session_state.keys()):
        if key.startswith(("ev_", "ftk_", "pd_", "ex_stamp_", "case_", "party_", "officer_", "examiner_", "master_", "working_", "opt_", "doc_", "scr_", "rev_")):
            del st.session_state[key]
