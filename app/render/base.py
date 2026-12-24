"""Abstract renderer interface shared by DOCX (v1) and LaTeX (v1.1).

Developed by Saransh Jhariya.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DocumentSpec:
    key: str
    filename: str
    label: str
    template_name: str


DOCUMENTS: tuple[DocumentSpec, ...] = (
    DocumentSpec("part_b", "01_Certificate_Part_B", "Certificate Part B u/s 63(4)(c) BSA", "part_b.docx"),
    DocumentSpec("chain_of_custody", "02_Chain_of_Custody", "Chain of Custody Form", "chain_of_custody.docx"),
    DocumentSpec("decf", "03_Digital_Evidence_Collection_Form", "Digital Evidence Collection Form", "decf.docx"),
    DocumentSpec("part_a", "04_Certificate_Part_A", "Certificate Part A (Party)", "part_a.docx"),
    DocumentSpec("extraction_report", "05_Extraction_Report", "Extraction Report", "extraction_report.docx"),
    DocumentSpec("labels", "06_Labels_Master_Working", "Labels (Master & Working Copy)", "labels.docx"),
    DocumentSpec("service_call_report", "07_Service_Call_Report", "Service Call Report", "service_call_report.docx"),
)

DOC_BY_KEY: dict[str, DocumentSpec] = {spec.key: spec for spec in DOCUMENTS}


class BaseRenderer(ABC):
    """Common interface so DOCX and LaTeX engines stay completely swappable."""

    @abstractmethod
    def render_document(
        self,
        spec: DocumentSpec,
        context: dict[str, Any],
        output_dir: Path,
        template_dir: Path,
    ) -> Path:
        """Render a single document and return the written file path."""
        raise NotImplementedError

