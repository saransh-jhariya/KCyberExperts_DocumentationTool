"""SQLite store for cases, history search, duplication, and warning override logs.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.models import CaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "cases.db"


class CaseStore:
    """Offline single-file SQLite store for saved cases and generation audit logs."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS cases (
                    case_id TEXT PRIMARY KEY,
                    case_name TEXT NOT NULL,
                    file_no TEXT NOT NULL DEFAULT '',
                    gstin TEXT NOT NULL DEFAULT '',
                    office_label TEXT NOT NULL DEFAULT '',
                    dos TEXT NOT NULL DEFAULT '',
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS generation_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT,
                    output_dir TEXT NOT NULL,
                    manifest_path TEXT NOT NULL,
                    overrides_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save_case(self, case_model: CaseModel) -> str:
        """Insert or update a case and return its case_id."""
        case_id = case_model.case_id or str(uuid.uuid4())
        case_model = case_model.model_copy(update={"case_id": case_id})
        now = datetime.now(timezone.utc).isoformat()
        payload = json.dumps(case_model.model_dump(mode="json"), ensure_ascii=False)
        dos_str = case_model.dates.dos.isoformat() if case_model.dates.dos else ""

        with self._connect() as conn:
            existing = conn.execute("SELECT created_at FROM cases WHERE case_id = ?", (case_id,)).fetchone()
            created_at = existing["created_at"] if existing else now
            conn.execute(
                """
                INSERT INTO cases (
                    case_id, case_name, file_no, gstin, office_label, dos,
                    payload_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(case_id) DO UPDATE SET
                    case_name = excluded.case_name,
                    file_no = excluded.file_no,
                    gstin = excluded.gstin,
                    office_label = excluded.office_label,
                    dos = excluded.dos,
                    payload_json = excluded.payload_json,
                    updated_at = excluded.updated_at
                """,
                (
                    case_id,
                    case_model.case.case_name or "Untitled Case",
                    case_model.case.file_no,
                    case_model.case.gstin,
                    case_model.case.office.label,
                    dos_str,
                    payload,
                    created_at,
                    now,
                ),
            )
            conn.commit()
        return case_id

    def load_case(self, case_id: str) -> CaseModel:
        """Load a saved case by ID."""
        with self._connect() as conn:
            row = conn.execute("SELECT payload_json FROM cases WHERE case_id = ?", (case_id,)).fetchone()
        if not row:
            raise KeyError(f"Case not found: {case_id}")
        data = json.loads(row["payload_json"])
        return CaseModel.model_validate(data)

    def duplicate_case(self, case_id: str, new_name_suffix: str = " (Copy)") -> str:
        """Clone an existing case under a new ID and suffix."""
        original = self.load_case(case_id)
        cloned_case = original.case.model_copy(
            update={"case_name": f"{original.case.case_name}{new_name_suffix}".strip()}
        )
        cloned = original.model_copy(
            update={"case_id": None, "case": cloned_case, "warning_overrides": []}
        )
        return self.save_case(cloned)

    def delete_case(self, case_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM cases WHERE case_id = ?", (case_id,))
            conn.commit()

    def list_cases(self, search: str = "") -> list[dict[str, Any]]:
        """List saved cases newest-first, optionally filtered by keyword."""
        query = search.strip()
        with self._connect() as conn:
            if query:
                like = f"%{query}%"
                rows = conn.execute(
                    """
                    SELECT case_id, case_name, file_no, gstin, office_label, dos, updated_at
                    FROM cases
                    WHERE case_name LIKE ? OR file_no LIKE ? OR gstin LIKE ? OR office_label LIKE ?
                    ORDER BY updated_at DESC
                    """,
                    (like, like, like, like),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT case_id, case_name, file_no, gstin, office_label, dos, updated_at
                    FROM cases
                    ORDER BY updated_at DESC
                    """
                ).fetchall()
        return [dict(row) for row in rows]

    def log_generation(
        self,
        case_id: str | None,
        output_dir: Path,
        manifest_path: Path,
        overrides: list[dict[str, Any]],
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO generation_logs (case_id, output_dir, manifest_path, overrides_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (case_id, str(output_dir), str(manifest_path), json.dumps(overrides), now),
            )
            conn.commit()

