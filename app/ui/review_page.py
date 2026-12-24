"""Review, Validation & Generate tab.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import io
import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

from app.core.context import build_context
from app.core.generator import generate_case_documents
from app.core.models import CaseModel, ValidationOverride
from app.core.validators import validate_case
from app.db.store import CaseStore
from app.render.base import DOCUMENTS
from app.render.pdf import find_libreoffice


def _build_zip_bytes(folder: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(folder.iterdir()):
            if file_path.is_file():
                zf.write(file_path, arcname=file_path.name)
    return buf.getvalue()


def render_review_tab(case_model: CaseModel, store: CaseStore) -> None:
    st.subheader("6. Review & Generate Documents")

    ctx = build_context(case_model)
    validation = validate_case(case_model)

    m1, m2, m3, m4 = st.columns(4)
    selected_count = sum(1 for spec in DOCUMENTS if getattr(case_model.documents, spec.key, False))
    m1.metric("Documents Selected", selected_count)
    m2.metric("Evidence Items", len(case_model.evidence))
    m3.metric("Errors", len(validation.errors))
    m4.metric("Warnings", len(validation.warnings))

    with st.expander("Side-by-Side Case Summary", expanded=True):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f"**File No.:** {ctx['file_no'] or '*(empty)*'}")
            st.markdown(f"**Case Name:** {ctx['case_name'] or '*(empty)*'}")
            st.markdown(f"**GSTIN:** `{ctx['gstin'] or '(empty)'}`")
            st.markdown(f"**Office:** {ctx['office_label'] or '*(empty)*'}")
            st.markdown(f"**Legal Wording:** {ctx['legal_section_wording'] or '*(MISSING)*'}")
        with c2:
            st.markdown(f"**Party:** {ctx['party']['full_line'] or '*(empty)*'}")
            st.markdown(f"**Officer:** {ctx['officer']['full_line'] or '*(empty)*'}")
            st.markdown(f"**Examiner:** {ctx['examiner']['salutation_name']} ({ctx['examiner']['designation']})")
            st.markdown(f"**DOS / DOP:** {ctx['dos_dot']} / {ctx['dop_dot']}")
            st.markdown(f"**Master / Working:** {ctx['master']['serial_no'] or '(empty)'} / {ctx['working']['serial_no'] or '(empty)'}")

        if ctx["evidence"]:
            st.dataframe(
                [
                    {
                        "Sr": e["sr_no"],
                        "Description": e["description"],
                        "Identifier": e["identifier_value"],
                        "Size": e["size_display"],
                        "MD5": e["md5"],
                        "SHA-1": e["sha1"],
                    }
                    for e in ctx["evidence"]
                ],
                width="stretch",
                hide_index=True,
            )

    # Validation status
    if validation.errors:
        st.error(f"**{len(validation.errors)} blocking error(s) — fix before generating:**")
        for err in validation.errors:
            st.markdown(f"- `{err.field}`: {err.message}")
    else:
        st.success("All required fields, GSTIN checksum, hashes, and dates passed validation.")

    override_ok = False
    override_reason = ""
    if validation.warnings:
        st.warning(f"**{len(validation.warnings)} warning(s) detected:**")
        for w in validation.warnings:
            st.markdown(f"- `{w.field}`: {w.message}")
        override_ok = st.checkbox("I reviewed these warnings and want to proceed (logged to manifest.json)", key="rev_override_chk")
        if override_ok:
            override_reason = st.text_input("Override reason (optional)", key="rev_override_reason")

    st.divider()
    lo_path = find_libreoffice()
    g1, g2 = st.columns([1.4, 2.0])
    export_pdf = g1.checkbox(
        "Also export PDF (LibreOffice headless)",
        value=(lo_path is not None),
        disabled=(lo_path is None),
        key="rev_export_pdf",
    )
    if lo_path is None:
        g2.caption("LibreOffice not detected yet — DOCX export works offline immediately. Run `setup.ps1` to install LibreOffice for PDF.")

    can_generate = validation.ok and (not validation.warnings or override_ok) and selected_count > 0
    if st.button("🚀 Generate Selected Documents", type="primary", disabled=not can_generate, width="stretch", key="rev_generate_btn"):
        now_iso = datetime.now(timezone.utc).isoformat()
        case_model.warning_overrides = [
            ValidationOverride(field=w.field, message=w.message, reason=override_reason.strip(), timestamp=now_iso)
            for w in validation.warnings
        ]
        try:
            saved_id = store.save_case(case_model)
            case_model.case_id = saved_id
            result = generate_case_documents(
                case_model,
                export_pdf=export_pdf,
                allow_warning_override=override_ok,
            )
            store.log_generation(
                saved_id,
                result.output_dir,
                result.manifest_path,
                [ov.model_dump() for ov in case_model.warning_overrides],
            )
            st.session_state["last_generation"] = {
                "output_dir": str(result.output_dir),
                "manifest_path": str(result.manifest_path),
                "docx_count": len(result.docx_files),
                "pdf_count": len(result.pdf_files),
                "pdf_errors": result.pdf_errors,
            }
            st.success(f"Generated {len(result.docx_files)} DOCX file(s) in `{result.output_dir}`")
        except Exception as exc:  # noqa: BLE001
            st.error(f"Generation failed: {exc}")

    last = st.session_state.get("last_generation")
    if last and Path(last["output_dir"]).exists():
        out_dir = Path(last["output_dir"])
        manifest = json.loads(Path(last["manifest_path"]).read_text(encoding="utf-8"))
        if last.get("pdf_errors"):
            for pe in last["pdf_errors"]:
                st.warning(pe)
        st.markdown(f"**Output Folder:** `{out_dir}`")
        st.dataframe(manifest.get("outputs", []), width="stretch", hide_index=True)
        b1, b2 = st.columns(2)
        b1.download_button(
            "⬇ Download All as ZIP (with manifest.json)",
            data=_build_zip_bytes(out_dir),
            file_name=f"{out_dir.name}.zip",
            mime="application/zip",
            width="stretch",
        )
        if os.name == "nt" and b2.button("📂 Open Output Folder", width="stretch", key="rev_open_folder"):
            os.startfile(str(out_dir))  # noqa: S606
