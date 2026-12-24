"""DOCX renderer powered by docxtpl (Jinja2 inside Word files).

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from docxtpl import DocxTemplate

from app.core.validators import find_unfilled_tags
from app.render.base import BaseRenderer, DocumentSpec

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_ROOT = PROJECT_ROOT / "templates"


class UnfilledPlaceholderError(RuntimeError):
    """Raised when a rendered DOCX still contains an unfilled Jinja tag."""


def extract_docx_text(docx_path: Path) -> str:
    """Extract all text across body, headers, footers, footnotes, and tables."""
    chunks: list[str] = []
    with zipfile.ZipFile(docx_path, "r") as zf:
        for name in zf.namelist():
            if not (name.startswith("word/") and name.endswith(".xml")):
                continue
            if any(part in name for part in ("document", "header", "footer", "footnote", "endnote")):
                raw = zf.read(name)
                try:
                    root = ET.fromstring(raw)
                except ET.ParseError:
                    continue
                for elem in root.iter():
                    if elem.text:
                        chunks.append(elem.text)
    return "\n".join(chunks)


def resolve_template_dir(template_subdir: str) -> Path:
    """Locate templates/<office_type>/ folder, refusing missing folders loudly."""
    candidate = TEMPLATES_ROOT / (template_subdir or "cgst")
    if not candidate.exists():
        raise FileNotFoundError(
            f"Templates directory not found for office type '{template_subdir}': {candidate}"
        )
    return candidate


class DocxRenderer(BaseRenderer):
    """Render DOCX templates using docxtpl and assert zero unfilled tags."""

    def render_document(
        self,
        spec: DocumentSpec,
        context: dict[str, Any],
        output_dir: Path,
        template_dir: Path,
    ) -> Path:
        template_path = template_dir / spec.template_name
        if not template_path.exists():
            raise FileNotFoundError(
                f"Template file missing for '{spec.label}': {template_path}"
            )
        output_dir.mkdir(parents=True, exist_ok=True)
        out_path = output_dir / f"{spec.filename}.docx"

        tpl = DocxTemplate(str(template_path))
        tpl.render(context)
        tpl.save(str(out_path))

        # Safety check: fail immediately if any Jinja placeholder leaked through.
        rendered_text = extract_docx_text(out_path)
        leftover = find_unfilled_tags(rendered_text)
        if leftover:
            raise UnfilledPlaceholderError(
                f"Unfilled template tag(s) in {out_path.name}: {leftover}"
            )
        return out_path

