"""Storage Copies, Form Options, Service Call Report & Document Selection tab.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import streamlit as st

from app.core.models import CaseModel, PendriveEntry
from app.render.base import DOCUMENTS


def render_storage_options_tab(case_model: CaseModel) -> None:
    st.subheader("4. Storage Copies, Options & Documents")

    # --- Master & Working Copies ---
    c_m, c_w = st.columns(2)
    with c_m:
        st.markdown("#### Master Copy Storage Device")
        case_model.master_copy.make = st.text_input("Master Make *", value=case_model.master_copy.make, placeholder="SanDisk", key="master_make")
        case_model.master_copy.model = st.text_input("Master Model *", value=case_model.master_copy.model, placeholder="Cruzer Blade", key="master_model")
        case_model.master_copy.size_gb = st.text_input("Master Size (GB) *", value=case_model.master_copy.size_gb, placeholder="32", key="master_size")
        case_model.master_copy.serial_no = st.text_input("Master Serial No. *", value=case_model.master_copy.serial_no, key="master_serial")
    with c_w:
        st.markdown("#### Working Copy Storage Device")
        case_model.working_copy.make = st.text_input("Working Make *", value=case_model.working_copy.make, placeholder="SanDisk", key="working_make")
        case_model.working_copy.model = st.text_input("Working Model *", value=case_model.working_copy.model, placeholder="Cruzer Blade", key="working_model")
        case_model.working_copy.size_gb = st.text_input("Working Size (GB) *", value=case_model.working_copy.size_gb, placeholder="64", key="working_size")
        case_model.working_copy.serial_no = st.text_input("Working Serial No. *", value=case_model.working_copy.serial_no, key="working_serial")

    if (
        case_model.master_copy.serial_no.strip()
        and case_model.master_copy.serial_no.strip().lower() == case_model.working_copy.serial_no.strip().lower()
    ):
        st.warning("Master and Working copy serial numbers are identical.")

    st.divider()
    # --- Form Options (Tick Boxes) ---
    st.markdown("#### Form Tick Boxes (DECF & Part A)")
    opts = case_model.options
    o1, o2, o3, o4 = st.columns(4)
    states = ["On", "Off", "Hibernation", "N.A."]
    opts.system_state = o1.selectbox("System State", states, index=states.index(opts.system_state), key="opt_sys_state")  # type: ignore[assignment]
    opts.visible_on_screen = o2.text_input("Visible on Screen", value=opts.visible_on_screen, key="opt_vis")
    opts.volatile_memory_collected = o3.text_input("Volatile Memory Collected", value=opts.volatile_memory_collected, key="opt_ram")
    sd_opts = ["Normal", "Power Plug pulled", "Battery Removed", "N/A"]
    opts.shutdown_type = o4.selectbox("Shutdown Type", sd_opts, index=sd_opts.index(opts.shutdown_type), key="opt_sd")  # type: ignore[assignment]

    e1, e2, e3 = st.columns([1, 1.4, 1.6])
    enc_opts = ["Yes", "No", "N/A"]
    opts.encrypted = e1.selectbox("Media Encrypted?", enc_opts, index=enc_opts.index(opts.encrypted), key="opt_enc")  # type: ignore[assignment]
    opts.encryption_software = e2.text_input("Encryption Software", value=opts.encryption_software, key="opt_enc_sw")
    opts.evidence_handling = e3.multiselect(
        "Evidence Handling",
        ["Seizure", "Forensic Previewing", "Backup & Imaging"],
        default=[h for h in opts.evidence_handling if h in {"Seizure", "Forensic Previewing", "Backup & Imaging"}] or ["Backup & Imaging"],
        key="opt_handling",
    )

    s1, s2 = st.columns([1.8, 1.2])
    src_choices = ["Computer / Storage Media", "DVR", "Mobile", "Flash Drive", "CD/DVD", "Server", "Cloud", "Other"]
    opts.source_device_types = s1.multiselect(
        "Source Device Type (Part A)",
        src_choices,
        default=[x for x in opts.source_device_types if x in src_choices],
        key="opt_src_types",
    )
    opts.source_device_other = s2.text_input("If 'Other', specify", value=opts.source_device_other, placeholder="e.g. Folder", key="opt_src_other")

    own1, own2 = st.columns([2, 1])
    own_choices = ["Owned", "Maintained", "Managed", "Operated"]
    opts.ownership = own1.multiselect(
        "Ownership (Part A)",
        own_choices,
        default=[x for x in opts.ownership if x in own_choices] or ["Owned"],
        key="opt_own",
    )
    opts.include_extraction_on_labels = own2.checkbox(
        "Include 'Extraction of...' lines on Labels",
        value=opts.include_extraction_on_labels,
        key="opt_lbl_ext",
    )

    st.divider()
    # --- Service Call Report ---
    st.markdown("#### Service Call Report Details")
    scr = case_model.service_call
    sc1, sc2 = st.columns([1, 2.2])
    scr.job_form_no = sc1.text_input("Job Form No.", value=scr.job_form_no, key="scr_job_no")
    all_works = [
        "Data Acquisition",
        "Data Extraction",
        "Data Analysis",
        "Data Recovery",
        "Data Raw Backup",
        "Email Backup",
        "Cloud Acquisition",
        "Other Works",
    ]
    scr.works_performed = sc2.multiselect(
        "Forensic Works Performed",
        all_works,
        default=[w for w in scr.works_performed if w in all_works],
        key="scr_works",
    )

    st.markdown("**Pendrives Utilized**")
    if st.button("➕ Add Pendrive Size Row", key="pd_add_btn"):
        scr.pendrives.append(PendriveEntry(size_gb="64", total_used=1, issued_kcyber=1, issued_dept=0))
        st.rerun()

    for idx, pd in enumerate(list(scr.pendrives)):
        p1, p2, p3, p4, p5 = st.columns([1.2, 1, 1, 1, 0.5])
        pd.size_gb = p1.text_input("Size (GB)", value=pd.size_gb, key=f"pd_size_{idx}")
        pd.total_used = int(p2.number_input("Total Used", min_value=0, value=pd.total_used, step=1, key=f"pd_used_{idx}"))
        pd.issued_kcyber = int(p3.number_input("By KCyber", min_value=0, value=pd.issued_kcyber, step=1, key=f"pd_kc_{idx}"))
        pd.issued_dept = int(p4.number_input("By Dept.", min_value=0, value=pd.issued_dept, step=1, key=f"pd_dept_{idx}"))
        if p5.button("🗑", key=f"pd_del_{idx}", help="Remove row"):
            scr.pendrives.pop(idx)
            st.rerun()
    st.caption(
        f"Totals — Used: **{sum(p.total_used for p in scr.pendrives)}** | "
        f"KCyber: **{sum(p.issued_kcyber for p in scr.pendrives)}** | "
        f"Department: **{sum(p.issued_dept for p in scr.pendrives)}**"
    )

    st.divider()
    # --- Document Selection ---
    st.markdown("#### Documents to Generate")
    cols = st.columns(2)
    for i, spec in enumerate(DOCUMENTS):
        col = cols[i % 2]
        val = col.checkbox(
            spec.label,
            value=bool(getattr(case_model.documents, spec.key, True)),
            key=f"doc_sel_{spec.key}",
        )
        setattr(case_model.documents, spec.key, val)

