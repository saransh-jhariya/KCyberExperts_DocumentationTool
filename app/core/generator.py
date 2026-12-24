"""End-to-end document generation pipeline with validation, output folders, and manifest.json.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app import __developer__, __version__
from app.core.context import build_context
from app.core.hashing import compute_sha256
from app.core.models import CaseModel
from app.core.validators import ValidationResult, validate_case
from app.render.base import DOCUMENTS, BaseRenderer
from app.render.docx import DocxRenderer, resolve_template_dir
from app.render.pdf import convert_docx_to_pdf, find_libreoffice

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT_ROOT = PROJECT_ROOT / "output"


def safe_folder_slug(text: str, max_len: int = 48) -> str:
    """Create a Windows-safe directory segment from case name."""
    cleaned = re.sub(r"^\s*m/s\.?\s+", "", text.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", cleaned).strip("_")
    return (cleaned[:max_len] or "Untitled_Case")


@dataclass
class GenerationResult:
    output_dir: Path
    manifest_path: Path
    docx_files: list[Path] = field(default_factory=list)
    pdf_files: list[Path] = field(default_factory=list)
    pdf_errors: list[str] = field(default_factory=list)
    validation: ValidationResult = field(default_factory=ValidationResult)


def generate_case_documents(
    case_model: CaseModel,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    export_pdf: bool = False,
    allow_warning_override: bool = False,
    renderer: BaseRenderer | None = None,
) -> GenerationResult:
    """Validate, render selected documents, optionally export PDF, and write manifest.json."""
    validation = validate_case(case_model)
    if not validation.ok:
        msgs = "; ".join(e.message for e in validation.errors)
        raise ValueError(f"Case validation failed: {msgs}")
    if validation.warnings and not allow_warning_override:
        msgs = "; ".join(w.message for w in validation.warnings)
        raise ValueError(f"Unacknowledged validation warning(s): {msgs}")

    date_prefix = (case_model.dates.dos or datetime.now().date()).isoformat()
    folder_name = f"{date_prefix}_{safe_folder_slug(case_model.case.case_name)}"
    output_dir = output_root / folder_name
    output_dir.mkdir(parents=True, exist_ok=True)

    active_renderer = renderer or DocxRenderer()
    template_dir = resolve_template_dir(case_model.case.office.template_dir)
    context = build_context(case_model)

    selected_specs = [
        spec for spec in DOCUMENTS if getattr(case_model.documents, spec.key, False)
    ]
    if not selected_specs:
        raise ValueError("No documents selected for generation.")

    docx_files: list[Path] = []
    pdf_files: list[Path] = []
    pdf_errors: list[str] = []

    for spec in selected_specs:
        docx_path = active_renderer.render_document(spec, context, output_dir, template_dir)
        docx_files.append(docx_path)

    if export_pdf:
        if find_libreoffice() is None:
            pdf_errors.append(
                "LibreOffice is not installed. DOCX files were generated; install LibreOffice to enable PDF export."
            )
        else:
            for docx_path in docx_files:
                try:
                    pdf_files.append(convert_docx_to_pdf(docx_path, output_dir))
                except Exception as exc:  # noqa: BLE001
                    pdf_errors.append(f"{docx_path.name}: {exc}")

    # Build manifest.json with input snapshot, overrides, and SHA-256 hashes of all outputs
    output_hashes: list[dict[str, Any]] = []
    for file_path in (*docx_files, *pdf_files):
        output_hashes.append(
            {
                "filename": file_path.name,
                "size_bytes": file_path.stat().st_size,
                "sha256": compute_sha256(file_path),
            }
        )

    manifest = {
        "app_name": "Forensic Documentation Tool",
        "app_version": __version__,
        "developer": __developer__,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "case_id": case_model.case_id,
        "output_dir": str(output_dir),
        "warnings": [{"field": w.field, "message": w.message} for w in validation.warnings],
        "warning_overrides": [ov.model_dump() for ov in case_model.warning_overrides],
        "outputs": output_hashes,
        "pdf_errors": pdf_errors,
        "input_snapshot": case_model.model_dump(mode="json"),
    }

    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    return GenerationResult(
        output_dir=output_dir,
        manifest_path=manifest_path,
        docx_files=docx_files,
        pdf_files=pdf_files,
        pdf_errors=pdf_errors,
        validation=validation,
    )

