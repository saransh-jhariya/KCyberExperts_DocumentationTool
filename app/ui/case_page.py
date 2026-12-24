"""Case & Office tab for the Forensic Documentation Tool dashboard.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import re

import streamlit as st

from app.core.config_loader import load_offices, save_offices
from app.core.hashing import is_valid_gstin
from app.core.models import CaseModel, OfficePreset


def _slug(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", label.strip().lower()).strip("_") or "custom_office"


def render_case_tab(case_model: CaseModel) -> None:
    st.subheader("1. Case & Office Details")
    st.caption("Enter case details once — they populate every selected document automatically.")

    offices = load_offices()
    office_labels = [o["label"] for o in offices] + ["+ Other (type new office)"]

    current_label = case_model.case.office.label
    default_idx = office_labels.index(current_label) if current_label in office_labels else 0

    col_off1, col_off2 = st.columns([1.2, 1.8])
    with col_off1:
        selected_office_label = st.selectbox(
            "Office Preset",
            options=office_labels,
            index=default_idx,
            key="case_office_select",
        )
    if selected_office_label == "+ Other (type new office)":
        with col_off2:
            new_label = st.text_input("New Office Name", placeholder="e.g. CGST Pune", key="case_new_office_name")
        c1, c2, c3 = st.columns(3)
        dept = c1.selectbox("Department", ["CGST", "Income Tax", "Other"], key="case_new_office_dept")
        city = c2.text_input("City", key="case_new_office_city")
        agency = c3.text_input("Agency Line ('on behalf of')", key="case_new_office_agency")
        legal = st.text_input(
            "Legal Section Wording (required before generating Part B)",
            placeholder="e.g. u/s 67 (2) of the CGST Act, 2017",
            key="case_new_office_legal",
        )
        case_model.case.office = OfficePreset(
            key=_slug(new_label),
            label=new_label.strip(),
            department=dept,
            city=city.strip(),
            template_dir="income_tax" if dept == "Income Tax" else "cgst",
            agency_line=agency.strip(),
            legal_section_wording=legal.strip(),
        )
        if st.button("Save New Office Preset", key="case_save_office_btn"):
            if not new_label.strip():
                st.error("Please enter an office name first.")
            else:
                offices.append(case_model.case.office.model_dump())
                save_offices(offices)
                st.success(f"Saved office preset: {new_label.strip()}")
                st.rerun()
    else:
        preset = next((o for o in offices if o["label"] == selected_office_label), None)
        if preset:
            case_model.case.office = OfficePreset.model_validate(preset)
        with col_off2:
            st.text_input(
                "On Behalf Of (Agency Line)",
                value=case_model.case.office.agency_line,
                disabled=True,
                help="Edit agency lines and statutory wording in the Profiles Manager tab.",
            )

    if not case_model.case.office.legal_section_wording.strip():
        st.warning(
            f"Legal section wording is not configured for **{case_model.case.office.label or 'this office'}**. "
            "Part B generation will stay blocked until you supply the correct statutory wording in **Profiles Manager**."
        )
    else:
        st.info(f"Legal citation active: **{case_model.case.office.legal_section_wording}**")

    st.divider()
    c1, c2 = st.columns(2)
    case_model.case.file_no = c1.text_input(
        "File No. *",
        value=case_model.case.file_no,
        placeholder="e.g. GEXCOM/AE/INV/GST/0000/2026-AE",
        key="case_file_no",
    )
    case_model.case.case_name = c2.text_input(
        "Case Name (include M/s if applicable) *",
        value=case_model.case.case_name,
        placeholder="e.g. M/s Example Traders",
        key="case_name",
    )

    g1, g2 = st.columns([1.2, 1.8])
    raw_gstin = g1.text_input(
        "GSTIN (15 characters, checksum verified) *",
        value=case_model.case.gstin,
        max_chars=15,
        placeholder="27ABCDE1234F1Z5",
        key="case_gstin",
    ).strip().upper()
    case_model.case.gstin = raw_gstin
    with g2:
        st.write("")
        st.write("")
        if not raw_gstin:
            st.caption("Enter 15-character GSTIN to validate check digit.")
        elif is_valid_gstin(raw_gstin):
            st.success("GSTIN format & check digit valid.")
        else:
            st.error("Invalid GSTIN format or check digit.")

    case_model.case.address = st.text_area(
        "Premises Address *",
        value=case_model.case.address,
        height=80,
        placeholder="Full search premises address, City, State, PIN",
        key="case_address",
    )

    premises_preview = f"{case_model.case.case_name} (GSTIN- {case_model.case.gstin}), {case_model.case.address}"
    st.markdown("**Computed `case_premises` preview:**")
    st.code(premises_preview, language=None)

