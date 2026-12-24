"""Offline PDF export via LibreOffice headless.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

_COMMON_WINDOWS_PATHS = (
    Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
    Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"),
)


def find_libreoffice() -> Path | None:
    """Locate LibreOffice soffice executable if installed offline."""
    on_path = shutil.which("soffice") or shutil.which("soffice.exe")
    if on_path:
        return Path(on_path)
    for candidate in _COMMON_WINDOWS_PATHS:
        if candidate.exists():
            return candidate
    return None


def convert_docx_to_pdf(docx_path: Path, output_dir: Path | None = None, timeout: int = 120) -> Path:
    """Convert a DOCX file to PDF using LibreOffice headless mode."""
    soffice = find_libreoffice()
    if soffice is None:
        raise FileNotFoundError(
            "LibreOffice is not installed. Run `winget install --id TheDocumentFoundation.LibreOffice` "
            "(or `setup.ps1`) to enable offline PDF export."
        )
    target_dir = output_dir or docx_path.parent
    target_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        str(soffice),
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        str(target_dir),
        str(docx_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"LibreOffice PDF conversion failed ({proc.returncode}): {proc.stderr or proc.stdout}")
    pdf_path = target_dir / f"{docx_path.stem}.pdf"
    if not pdf_path.exists():
        raise FileNotFoundError(f"Expected PDF was not produced: {pdf_path}")
    return pdf_path

