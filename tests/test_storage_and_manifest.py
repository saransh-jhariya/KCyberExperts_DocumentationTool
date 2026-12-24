"""Phase 4 tests: SQLite store, case duplication, generator folder layout, and manifest.json.

Developed by Saransh Jhariya.
Uses STRICTLY dummy data.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.core.generator import generate_case_documents
from app.core.hashing import compute_sha256
from app.core.models import ValidationOverride
from app.db.store import CaseStore
from tests.test_render import _make_case


def test_sqlite_save_load_search_duplicate_delete(tmp_path: Path):
    store = CaseStore(tmp_path / "test_cases.db")
    case = _make_case("AlphaStoreCo", "ST1", "27ABCDE1234F1Z", 2)
    cid = store.save_case(case)

    loaded = store.load_case(cid)
    assert loaded.case.case_name == "M/s AlphaStoreCo"
    assert len(loaded.evidence) == 2

    matches = store.list_cases("AlphaStore")
    assert len(matches) == 1
    assert store.list_cases("NoSuchCompany") == []

    dup_id = store.duplicate_case(cid)
    assert dup_id != cid
    dup = store.load_case(dup_id)
    assert dup.case.case_name.endswith("(Copy)")

    store.delete_case(dup_id)
    assert len(store.list_cases()) == 1


def test_generate_creates_case_folder_and_valid_manifest(tmp_path: Path):
    case = _make_case("ManifestDemo", "MD1", "27ABCDE1234F1Z", 2)
    res = generate_case_documents(case, output_root=tmp_path / "out", export_pdf=False)

    assert len(res.docx_files) == 7
    assert res.manifest_path.exists()
    manifest = json.loads(res.manifest_path.read_text(encoding="utf-8"))
    assert manifest["developer"] == "Saransh Jhariya"
    assert len(manifest["outputs"]) == 7

    # Verify every recorded SHA-256 matches actual file on disk
    for entry in manifest["outputs"]:
        fp = res.output_dir / entry["filename"]
        assert fp.exists()
        assert compute_sha256(fp) == entry["sha256"]


def test_warning_blocks_without_override_and_logs_with_override(tmp_path: Path):
    case = _make_case("WarnDemo", "WD1", "27ABCDE1234F1Z", 2)
    case.working_copy.serial_no = case.master_copy.serial_no

    with pytest.raises(ValueError, match="warning"):
        generate_case_documents(case, output_root=tmp_path / "out", allow_warning_override=False)

    case.warning_overrides.append(
        ValidationOverride(field="working_copy.serial_no", message="Same serial", reason="Dummy test", timestamp="2026-12-25T00:00:00Z")
    )
    res = generate_case_documents(case, output_root=tmp_path / "out", allow_warning_override=True)
    manifest = json.loads(res.manifest_path.read_text(encoding="utf-8"))
    assert len(manifest["warning_overrides"]) == 1

