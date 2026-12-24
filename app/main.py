"""Forensic Documentation Tool — Offline Streamlit Dashboard.

Developed by Saransh Jhariya.
Bind to 127.0.0.1 only with usage stats disabled. Zero external CDN assets.
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from app import __developer__, __version__
from app.db.store import CaseStore
from app.ui.case_page import render_case_tab
from app.ui.evidence_page import render_evidence_tab
from app.ui.people_dates_page import render_people_dates_tab
from app.ui.profiles_page import render_profiles_tab
from app.ui.review_page import render_review_tab
from app.ui.state import ensure_state, new_blank_case, set_case
from app.ui.storage_page import render_storage_options_tab

ICON_PATH = PROJECT_ROOT / "assets" / "icon.png"
LOGO_PATH = PROJECT_ROOT / "assets" / "logo.png"


def _inject_offline_css() -> None:
    st.markdown(
        """
        <style>
        .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1180px; }
        .kcyber-header {
            display: flex; align-items: center; gap: 1rem;
            background: #FFFFFF; border: 1px solid #E2E8F0; border-left: 5px solid #EA580C;
            border-radius: 10px; padding: 0.85rem 1.2rem; margin-bottom: 1rem;
        }
        .kcyber-title { margin: 0; font-size: 1.35rem; font-weight: 700; color: #0F172A; }
        .kcyber-sub { margin: 0; font-size: 0.86rem; color: #475569; }
        .kcyber-footer {
            margin-top: 2rem; padding-top: 0.75rem; border-top: 1px solid #E2E8F0;
            text-align: center; font-size: 0.82rem; color: #64748B;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    page_icon = str(ICON_PATH) if ICON_PATH.exists() else "⚖"
    st.set_page_config(
        page_title="Forensic Documentation Tool — KCyber Experts",
        page_icon=page_icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _inject_offline_css()

    store = CaseStore()
    case_model = ensure_state()

    # --- Sidebar: Branding & Case Manager ---
    with st.sidebar:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), width="stretch")
        st.markdown("### Case Manager")

        c1, c2 = st.columns(2)
        if c1.button("🆕 New Case", width="stretch"):
            set_case(new_blank_case())
            st.rerun()
        if c2.button("💾 Save Case", width="stretch"):
            cid = store.save_case(case_model)
            case_model.case_id = cid
            st.success("Case saved.")

        search = st.text_input("Search Saved Cases", placeholder="Name, File No., GSTIN...", key="sb_search")
        saved_cases = store.list_cases(search)
        if saved_cases:
            labels = [
                f"{row['case_name']} | {row['dos'] or 'no-date'} ({row['case_id'][:6]})"
                for row in saved_cases
            ]
            chosen = st.selectbox("Saved Cases", labels, key="sb_case_sel")
            sel_row = saved_cases[labels.index(chosen)]
            a1, a2, a3 = st.columns(3)
            if a1.button("Load", width="stretch", key="sb_load"):
                set_case(store.load_case(sel_row["case_id"]))
                st.rerun()
            if a2.button("Copy", width="stretch", key="sb_dup"):
                new_id = store.duplicate_case(sel_row["case_id"])
                set_case(store.load_case(new_id))
                st.rerun()
            if a3.button("Del", width="stretch", key="sb_del"):
                store.delete_case(sel_row["case_id"])
                if case_model.case_id == sel_row["case_id"]:
                    set_case(new_blank_case())
                st.rerun()
        else:
            st.caption("No saved cases yet.")

        st.divider()
        with st.expander("ℹ About"):
            st.markdown(
                f"**Forensic Documentation Tool** `v{__version__}`  \n"
                f"**Developed by {__developer__}**  \n"
                "Offline-only dashboard (`127.0.0.1`).  \n"
                "KCyber Experts Pvt. Ltd."
            )
        st.caption(f"Offline Mode • Developed by {__developer__}")

    # --- Main Header ---
    st.markdown(
        """
        <div class="kcyber-header">
            <div>
                <p class="kcyber-title">Forensic Documentation Tool</p>
                <p class="kcyber-sub">Single-entry offline generator for BSA s.63(4)(c) Certificates, Chain of Custody, DECF, Extraction Report, Labels & Service Call Report</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tabs = st.tabs([
        "1. Case & Office",
        "2. People & Dates",
        "3. Evidence & FTK Log",
        "4. Storage & Options",
        "5. Profiles Manager",
        "6. Review & Generate",
    ])
    with tabs[0]:
        render_case_tab(case_model)
    with tabs[1]:
        render_people_dates_tab(case_model)
    with tabs[2]:
        render_evidence_tab(case_model)
    with tabs[3]:
        render_storage_options_tab(case_model)
    with tabs[4]:
        render_profiles_tab()
    with tabs[5]:
        render_review_tab(case_model, store)

    st.markdown(
        f'<div class="kcyber-footer">Forensic Documentation Tool v{__version__} &bull; '
        f'Fully Offline (127.0.0.1) &bull; Developed by <strong>{__developer__}</strong></div>',
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
