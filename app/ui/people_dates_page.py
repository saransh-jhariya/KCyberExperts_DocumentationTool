"""People & Dates tab for the Forensic Documentation Tool dashboard.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import re
from datetime import date, datetime, time

import streamlit as st

from app.core.config_loader import load_profiles
from app.core.context import compute_total_hours
from app.core.models import CaseModel, ExaminerProfile, OfficerProfile


def _combine(d: date | None, t: time | None) -> datetime | None:
    if d is None or t is None:
        return None
    return datetime.combine(d, t)


def render_people_dates_tab(case_model: CaseModel) -> None:
    st.subheader("2. People & Dates")
    profiles = load_profiles()
    saved_examiners = profiles.get("examiners", [])
    saved_officers = profiles.get("officers", [])

    # --- Party / Taxpayer ---
    st.markdown("#### Taxpayer / Party")
    p1, p2, p3 = st.columns([1.4, 1.0, 1.4])
    case_model.people.party.name = p1.text_input(
        "Party / Taxpayer Name *",
        value=case_model.people.party.name,
        placeholder="e.g. Shri Example Owner",
        key="party_name",
    )
    roles = ["Owner", "Partner", "Director", "Proprietor", "Manager", "Accountant", "Other"]
    cur_role = case_model.people.party.role if case_model.people.party.role in roles else "Owner"
    chosen_role = p2.selectbox("Role *", roles, index=roles.index(cur_role), key="party_role_sel")
    if chosen_role == "Other":
        case_model.people.party.role = p2.text_input("Specify Role", value=case_model.people.party.role, key="party_role_other")
    else:
        case_model.people.party.role = chosen_role

    default_trade = re.sub(r"^\s*m/s\.?\s+", "", case_model.case.case_name.strip(), flags=re.IGNORECASE)
    case_model.people.party.trade_name = p3.text_input(
        "Trade Name (signature blocks)",
        value=case_model.people.party.trade_name or default_trade,
        help="Defaults to Case Name without 'M/s'. Flags a warning if spelling differs.",
        key="party_trade_name",
    )

    st.divider()
    # --- Investigating / Authorised Officer ---
    st.markdown("#### Investigating / Authorised Officer")
    off_labels = ["(Type manually)"] + [f"{o.get('salutation', '')} {o['name']} — {o.get('designation', '')}".strip() for o in saved_officers]
    picked_off = st.selectbox("Load Saved Officer Profile", off_labels, key="officer_preset_sel")
    if picked_off != "(Type manually)":
        idx = off_labels.index(picked_off) - 1
        case_model.people.officer = OfficerProfile.model_validate(saved_officers[idx])

    o1, o2, o3, o4 = st.columns([0.7, 1.4, 1.2, 1.2])
    case_model.people.officer.salutation = o1.text_input("Salutation", value=case_model.people.officer.salutation, placeholder="Shri", key="officer_sal")
    case_model.people.officer.name = o2.text_input("Officer Name *", value=case_model.people.officer.name, key="officer_name")
    case_model.people.officer.designation = o3.text_input("Designation *", value=case_model.people.officer.designation, placeholder="Superintendent", key="officer_desig")
    case_model.people.officer.office = o4.text_input("Office *", value=case_model.people.officer.office, placeholder="CGST, Nashik", key="officer_office")

    diff_co = st.checkbox(
        "Case Officer differs from Authorised Officer (Service Call Report)",
        value=bool(case_model.people.case_officer and case_model.people.case_officer.name),
        key="officer_diff_co",
    )
    if diff_co:
        co = case_model.people.case_officer or OfficerProfile()
        c1, c2, c3, c4 = st.columns([0.7, 1.4, 1.2, 1.2])
        co.salutation = c1.text_input("CO Salutation", value=co.salutation, key="officer_co_sal")
        co.name = c2.text_input("Case Officer Name", value=co.name, key="officer_co_name")
        co.designation = c3.text_input("CO Designation", value=co.designation, key="officer_co_desig")
        co.office = c4.text_input("CO Office", value=co.office, key="officer_co_office")
        case_model.people.case_officer = co
    else:
        case_model.people.case_officer = None

    st.divider()
    # --- Digital Forensic Examiner ---
    st.markdown("#### Cyber Forensic Examiner")
    ex_labels = [e["name"] for e in saved_examiners] + ["Other"]
    cur_ex_idx = ex_labels.index(case_model.people.examiner.name) if case_model.people.examiner.name in ex_labels else 0
    picked_ex = st.selectbox("Select Examiner Profile", ex_labels, index=cur_ex_idx, key="examiner_preset_sel")
    if picked_ex != "Other":
        ex_data = next((e for e in saved_examiners if e["name"] == picked_ex), None)
        if ex_data:
            case_model.people.examiner = ExaminerProfile.model_validate(ex_data)
    e1, e2, e3, e4 = st.columns([0.6, 1.4, 1.4, 1.4])
    case_model.people.examiner.salutation = e1.text_input("Prefix", value=case_model.people.examiner.salutation, key="examiner_sal")
    case_model.people.examiner.name = e2.text_input("Examiner Name *", value=case_model.people.examiner.name, key="examiner_name")
    case_model.people.examiner.designation = e3.text_input("Designation *", value=case_model.people.examiner.designation, key="examiner_desig")
    case_model.people.examiner.company = e4.text_input("Company (short) *", value=case_model.people.examiner.company, key="examiner_comp")

    st.divider()
    # --- Dates & Times ---
    st.markdown("#### Dates & Times")
    d = case_model.dates
    today = date.today()
    c1, c2, c3 = st.columns(3)
    d.dos = c1.date_input("Date of Search (DOS) *", value=d.dos or today, key="case_dos")
    d.dop = c2.date_input("Date of Proceeding (DOP)", value=d.dop or d.dos or today, key="case_dop")
    d.part_a_date = c3.date_input("Part A Date", value=d.part_a_date or d.dos or today, key="case_part_a_date")

    st.markdown("**Chain of Custody Timestamps**")
    cc1, cc2, cc3, cc4 = st.columns(4)
    coc_r_d = cc1.date_input("Received Date", value=d.coc_received_at.date() if d.coc_received_at else d.dos or today, key="case_coc_r_d")
    coc_r_t = cc2.time_input("Received Time", value=d.coc_received_at.time() if d.coc_received_at else time(14, 0), key="case_coc_r_t")
    coc_d_d = cc3.date_input("Done Date", value=d.coc_done_at.date() if d.coc_done_at else d.dos or today, key="case_coc_d_d")
    coc_d_t = cc4.time_input("Done Time", value=d.coc_done_at.time() if d.coc_done_at else time(18, 0), key="case_coc_d_t")
    d.coc_received_at = _combine(coc_r_d, coc_r_t)
    d.coc_done_at = _combine(coc_d_d, coc_d_t)

    st.markdown("**Extraction Report Timestamps** *(crossing midnight is allowed)*")
    ex1, ex2, ex3, ex4 = st.columns(4)
    ext_s_d = ex1.date_input("Extraction Start Date", value=d.extraction_start.date() if d.extraction_start else d.dos or today, key="case_ext_s_d")
    ext_s_t = ex2.time_input("Start Time", value=d.extraction_start.time() if d.extraction_start else time(19, 0), key="case_ext_s_t")
    ext_e_d = ex3.date_input("Extraction End Date", value=d.extraction_end.date() if d.extraction_end else d.dos or today, key="case_ext_e_d")
    ext_e_t = ex4.time_input("End Time", value=d.extraction_end.time() if d.extraction_end else time(21, 0), key="case_ext_e_t")
    d.extraction_start = _combine(ext_s_d, ext_s_t)
    d.extraction_end = _combine(ext_e_d, ext_e_t)

    st.markdown("**Service Call Report — On Site**")
    sc1, sc2, sc3, sc4, sc5 = st.columns([1, 1, 1, 1, 1.2])
    in_d = sc1.date_input("Date In", value=d.time_in.date() if d.time_in else d.dos or today, key="case_in_d")
    in_t = sc2.time_input("Time In", value=d.time_in.time() if d.time_in else time(10, 30), key="case_in_t")
    out_d = sc3.date_input("Date Out", value=d.time_out.date() if d.time_out else d.dos or today, key="case_out_d")
    out_t = sc4.time_input("Time Out", value=d.time_out.time() if d.time_out else time(18, 30), key="case_out_t")
    d.time_in = _combine(in_d, in_t)
    d.time_out = _combine(out_d, out_t)
    auto_hrs = compute_total_hours(d.time_in, d.time_out)
    d.total_hours_override = sc5.text_input(
        "Total Hours (editable)",
        value=d.total_hours_override,
        placeholder=auto_hrs or "08 hr = 08 hrs",
        help=f"Auto-computed: {auto_hrs}" if auto_hrs else "",
        key="case_total_hrs",
    )

