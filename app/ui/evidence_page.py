"""Evidence list & FTK Imager log import tab.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import streamlit as st

from app.core.config_loader import load_evidence_config
from app.core.ftk_log import build_ftk_diff, parse_ftk_log_text
from app.core.hashing import is_valid_hash
from app.core.models import CaseModel, EvidenceItem


def render_evidence_tab(case_model: CaseModel) -> None:
    st.subheader("3. Evidence Items & FTK Imager Log Import")
    cfg = load_evidence_config()
    type_defs = cfg.get("evidence_types", [])
    type_labels = [t["label"] for t in type_defs]
    type_by_label = {t["label"]: t for t in type_defs}
    size_units = cfg.get("size_units", ["KB", "MB", "GB", "TB"])
    actions_list = cfg.get("default_actions_taken", ["Forensic Imaging & Backup", "Other"])
    default_tool = cfg.get("default_imaging_tool", "Exterro® FTK® Imager")

    top1, top2, top3 = st.columns([1.2, 1.2, 2.0])
    if top1.button("➕ Add Evidence Item", width="stretch", key="ev_add_btn"):
        case_model.evidence.append(EvidenceItem(evidence_type="PetPooja", description="Folder", identifier_label="Folder Name", imaging_tool=default_tool))
        st.rerun()
    top3.caption(f"Total items: **{len(case_model.evidence)}** — tables and labels scale automatically for any number of items.")

    if not case_model.evidence:
        st.warning("Add at least one evidence item to generate documents.")
        return

    for idx, item in enumerate(list(case_model.evidence)):
        title_label = item.identifier_value or item.evidence_type or "New Item"
        with st.expander(f"Evidence {idx + 1}: {item.description or item.evidence_type} — {title_label}", expanded=(idx == 0 or len(case_model.evidence) <= 3)):
            b1, b2, b3, b4 = st.columns([1, 1, 1, 5])
            if b1.button("⬆", key=f"ev_up_{idx}", disabled=(idx == 0), help="Move up"):
                case_model.evidence[idx - 1], case_model.evidence[idx] = case_model.evidence[idx], case_model.evidence[idx - 1]
                st.rerun()
            if b2.button("⬇", key=f"ev_dn_{idx}", disabled=(idx == len(case_model.evidence) - 1), help="Move down"):
                case_model.evidence[idx + 1], case_model.evidence[idx] = case_model.evidence[idx], case_model.evidence[idx + 1]
                st.rerun()
            if b3.button("🗑", key=f"ev_del_{idx}", help="Remove item", disabled=(len(case_model.evidence) <= 1)):
                case_model.evidence.pop(idx)
                st.rerun()

            r1c1, r1c2, r1c3 = st.columns([1.2, 1.2, 1.6])
            cur_type = item.evidence_type if item.evidence_type in type_labels else "Other"
            new_type = r1c1.selectbox("Evidence Type", type_labels, index=type_labels.index(cur_type), key=f"ev_type_{idx}")
            if new_type != item.evidence_type:
                prev_meta = type_by_label.get(item.evidence_type, {})
                meta = type_by_label.get(new_type, {})
                if not item.description.strip() or item.description.strip() == prev_meta.get("default_description", ""):
                    item.description = meta.get("default_description", "")
                    st.session_state.pop(f"ev_desc_{idx}", None)
                item.evidence_type = new_type
                item.category_group = meta.get("group", "")
                item.identifier_label = meta.get("identifier_label", "Identifier")
                st.rerun()
            if new_type == "Other":
                item.custom_type = r1c1.text_input("Specify Type", value=item.custom_type, key=f"ev_ctype_{idx}")

            item.description = r1c2.text_input("Description *", value=item.description, placeholder="Folder / Email / Laptop", key=f"ev_desc_{idx}")
            item.identifier_value = r1c3.text_input(
                f"{item.identifier_label or 'Identifier'} *",
                value=item.identifier_value,
                placeholder="Folder name, Gmail ID, or IMEI/Serial",
                key=f"ev_idval_{idx}",
            )

            r2c1, r2c2, r2c3, r2c4 = st.columns(4)
            item.make = r2c1.text_input("Make (optional)", value=item.make, key=f"ev_make_{idx}")
            item.model = r2c2.text_input("Model (optional)", value=item.model, key=f"ev_model_{idx}")
            item.serial_no = r2c3.text_input("Serial / IMEI (optional)", value=item.serial_no, key=f"ev_ser_{idx}")
            s_col, u_col = r2c4.columns([1.2, 1])
            item.size = s_col.text_input("Size *", value=item.size, placeholder="100", key=f"ev_size_{idx}")
            cur_u = item.size_unit if item.size_unit in size_units else "MB"
            item.size_unit = u_col.selectbox("Unit", size_units, index=size_units.index(cur_u), key=f"ev_unit_{idx}")  # type: ignore[assignment]

            # FTK Imager log import (never silently overwrites!)
            uploaded = st.file_uploader(
                f"Import FTK Imager Summary Log (.txt) for Evidence {idx + 1}",
                type=["txt", "log"],
                key=f"ftk_up_{idx}",
            )
            if uploaded is not None:
                raw_text = uploaded.getvalue().decode("utf-8", errors="replace")
                parsed = parse_ftk_log_text(raw_text)
                for w in parsed.warnings:
                    st.warning(w)
                diff = build_ftk_diff(item, parsed)
                if not diff:
                    st.info("No new values to import from this log (all matching values already match).")
                else:
                    st.markdown("**Review values found in FTK log (tick which fields to apply):**")
                    apply_map: dict[str, str] = {}
                    for fname, info in diff.items():
                        flag_txt = " ⚠️ *(will overwrite typed value)*" if info["conflict"] == "yes" else ""
                        checked_default = info["conflict"] == "no"
                        if st.checkbox(
                            f"`{fname}`: `{info['current'] or '(empty)'}` → **`{info['proposed']}`**{flag_txt}",
                            value=checked_default,
                            key=f"ftk_chk_{idx}_{fname}",
                        ):
                            apply_map[fname] = info["proposed"]
                    if st.button("Apply Selected FTK Values", key=f"ftk_apply_{idx}"):
                        for fname, val in apply_map.items():
                            setattr(item, fname, val)
                            # Clear widget cache for updated fields
                            for suffix in ("md5", "sha1", "sha256", "size", "unit", "tool", "toolver"):
                                st.session_state.pop(f"ev_{suffix}_{idx}", None)
                        st.success(f"Applied {len(apply_map)} field(s) to Evidence {idx + 1}.")
                        st.rerun()

            h1, h2 = st.columns(2)
            item.md5 = h1.text_input("MD5 (32 hex chars) *", value=item.md5, key=f"ev_md5_{idx}").strip()
            if item.md5 and not is_valid_hash(item.md5, "md5"):
                h1.error(f"Invalid MD5 ({len(item.md5)}/32 hex chars).")
            item.sha1 = h2.text_input("SHA-1 (40 hex chars) *", value=item.sha1, key=f"ev_sha1_{idx}").strip()
            if item.sha1 and not is_valid_hash(item.sha1, "sha1"):
                h2.error(f"Invalid SHA-1 ({len(item.sha1)}/40 hex chars).")

            item.sha256 = st.text_input("SHA-256 (optional, 64 hex chars)", value=item.sha256, key=f"ev_sha256_{idx}").strip()
            if item.sha256 and not is_valid_hash(item.sha256, "sha256"):
                st.error(f"Invalid SHA-256 ({len(item.sha256)}/64 hex chars).")

            t1, t2, t3, t4 = st.columns([1.3, 0.9, 1.0, 1.2])
            item.imaging_tool = t1.text_input("Imaging Tool", value=item.imaging_tool, key=f"ev_tool_{idx}")
            item.imaging_tool_version = t2.text_input("Tool Version", value=item.imaging_tool_version, placeholder="8.2.0.59", key=f"ev_toolver_{idx}")
            item.acquisition_method = t3.text_input("Extra Method/Tool", value=item.acquisition_method, placeholder="e.g. Google Takeout", key=f"ev_acq_{idx}")
            cur_act = item.action_taken if item.action_taken in actions_list else "Other"
            sel_act = t4.selectbox("Action Taken (SCR)", actions_list, index=actions_list.index(cur_act), key=f"ev_act_sel_{idx}")
            item.action_taken = t4.text_input("Specify Action", value=item.action_taken, key=f"ev_act_oth_{idx}") if sel_act == "Other" else sel_act
