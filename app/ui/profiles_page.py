"""Profiles Manager tab — Offices, Officers, and Examiners persisted to YAML.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import re

import streamlit as st

from app.core.config_loader import load_offices, load_profiles, save_offices, save_profiles


def render_profiles_tab() -> None:
    st.subheader("5. Profiles Manager")
    st.caption("Saved locally in `config/offices.yaml` and `config/profiles.yaml` for instant reuse across cases.")

    t_off, t_io, t_ex = st.tabs(["Offices & Legal Wording", "Officers", "Examiners"])

    with t_off:
        offices = load_offices()
        for idx, off in enumerate(offices):
            with st.expander(f"{off['label']} ({off.get('department', '')})", expanded=(not off.get("legal_section_wording"))):
                off["agency_line"] = st.text_input("Agency Line ('on behalf of')", value=off.get("agency_line", ""), key=f"pm_off_ag_{idx}")
                off["legal_section_wording"] = st.text_input(
                    "Legal Section Wording",
                    value=off.get("legal_section_wording", ""),
                    placeholder="Required before Part B generation (e.g. u/s 67 (2) of the CGST Act, 2017)",
                    key=f"pm_off_lw_{idx}",
                )
                if st.button("Save Office", key=f"pm_off_save_{idx}"):
                    save_offices(offices)
                    st.success(f"Updated {off['label']}.")
                    st.rerun()

        st.markdown("**Add New Office Preset**")
        c1, c2, c3 = st.columns(3)
        nl = c1.text_input("Office Label", key="pm_new_off_lbl")
        nd = c2.selectbox("Department", ["CGST", "Income Tax", "Other"], key="pm_new_off_dept")
        nc = c3.text_input("City", key="pm_new_off_city")
        na = st.text_input("Agency Line", key="pm_new_off_ag")
        nw = st.text_input("Legal Section Wording", key="pm_new_off_lw")
        if st.button("Add Office Preset", key="pm_new_off_btn"):
            if not nl.strip():
                st.error("Office Label is required.")
            else:
                key = re.sub(r"[^a-z0-9]+", "_", nl.strip().lower()).strip("_")
                offices.append({
                    "key": key,
                    "label": nl.strip(),
                    "department": nd,
                    "city": nc.strip(),
                    "template_dir": "income_tax" if nd == "Income Tax" else "cgst",
                    "agency_line": na.strip(),
                    "legal_section_wording": nw.strip(),
                })
                save_offices(offices)
                st.success(f"Added office preset: {nl.strip()}")
                st.rerun()

    with t_io:
        profiles = load_profiles()
        officers = profiles.get("officers", [])
        if officers:
            for idx, o in enumerate(list(officers)):
                c1, c2 = st.columns([5, 1])
                c1.write(f"**{o.get('salutation', '')} {o['name']}** — {o.get('designation', '')}, {o.get('office', '')}")
                if c2.button("Delete", key=f"pm_io_del_{idx}"):
                    officers.pop(idx)
                    profiles["officers"] = officers
                    save_profiles(profiles)
                    st.rerun()
        else:
            st.info("No saved officers yet. Add one below.")

        st.markdown("**Add Officer Profile**")
        c1, c2, c3, c4 = st.columns([0.7, 1.4, 1.2, 1.2])
        osal = c1.text_input("Salutation", value="Shri", key="pm_io_sal")
        oname = c2.text_input("Name", key="pm_io_name")
        odesig = c3.text_input("Designation", value="Superintendent", key="pm_io_desig")
        ooffice = c4.text_input("Office", placeholder="CGST, Nashik", key="pm_io_off")
        if st.button("Save Officer", key="pm_io_add"):
            if not oname.strip():
                st.error("Officer name is required.")
            else:
                officers.append({"salutation": osal.strip(), "name": oname.strip(), "designation": odesig.strip(), "office": ooffice.strip()})
                profiles["officers"] = officers
                save_profiles(profiles)
                st.success(f"Saved officer: {oname.strip()}")
                st.rerun()

    with t_ex:
        profiles = load_profiles()
        examiners = profiles.get("examiners", [])
        for idx, ex in enumerate(list(examiners)):
            c1, c2 = st.columns([5, 1])
            c1.write(f"**{ex.get('salutation', '')} {ex['name']}** — {ex.get('designation', '')}, {ex.get('company', '')}")
            if c2.button("Delete", key=f"pm_ex_del_{idx}", disabled=(len(examiners) <= 1)):
                examiners.pop(idx)
                profiles["examiners"] = examiners
                save_profiles(profiles)
                st.rerun()

        st.markdown("**Add Examiner Profile**")
        c1, c2, c3 = st.columns([0.7, 1.5, 1.5])
        esal = c1.text_input("Prefix", value="Mr.", key="pm_ex_sal")
        ename = c2.text_input("Examiner Name", key="pm_ex_name")
        edesig = c3.text_input("Designation", value="Cyber Forensic Analyst", key="pm_ex_desig")
        if st.button("Save Examiner", key="pm_ex_add"):
            if not ename.strip():
                st.error("Examiner name is required.")
            else:
                company = profiles.get("company", {})
                examiners.append({
                    "salutation": esal.strip(),
                    "name": ename.strip(),
                    "designation": edesig.strip(),
                    "company": company.get("name", "KCyber Experts Pvt. Ltd."),
                    "company_full": company.get("full_name", "KCyber Experts Private Limited"),
                })
                profiles["examiners"] = examiners
                save_profiles(profiles)
                st.success(f"Saved examiner: {ename.strip()}")
                st.rerun()

