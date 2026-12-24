"""YAML configuration loader for offices, evidence types, and profiles.

Developed by Saransh Jhariya.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = PROJECT_ROOT / "config"


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML mapping in {path}")
    return data


def _save_yaml(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        yaml.safe_dump(data, handle, sort_keys=False, allow_unicode=True)


def load_offices(config_dir: Path = CONFIG_DIR) -> list[dict[str, Any]]:
    return list(_load_yaml(config_dir / "offices.yaml").get("offices", []))


def save_offices(offices: list[dict[str, Any]], config_dir: Path = CONFIG_DIR) -> None:
    _save_yaml(config_dir / "offices.yaml", {"offices": offices})


def load_evidence_config(config_dir: Path = CONFIG_DIR) -> dict[str, Any]:
    return _load_yaml(config_dir / "evidence_types.yaml")


def load_profiles(config_dir: Path = CONFIG_DIR) -> dict[str, Any]:
    return _load_yaml(config_dir / "profiles.yaml")


def save_profiles(profiles: dict[str, Any], config_dir: Path = CONFIG_DIR) -> None:
    _save_yaml(config_dir / "profiles.yaml", profiles)

