#!/usr/bin/env python3
"""Shared data-directory resolution and persistence for family-diet scripts."""

from __future__ import annotations

import json
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = Path.home() / ".family-diet"
CONFIG_PATH = DEFAULT_DATA_DIR / "config.json"
DATA_DIR_ENV = "FAMILY_DIET_DATA_DIR"


def normalize_data_dir(raw_path: str | Path) -> Path:
    """Expand user home shortcuts and return an absolute resolved Path."""
    text = str(raw_path).strip()
    if not text:
        raise ValueError("Data directory path cannot be empty.")
    return Path(text).expanduser().resolve()


def load_saved_data_dir(config_path: Path = CONFIG_PATH) -> Path | None:
    """Read saved data_dir from config.json, or return None if not configured."""
    if not config_path.exists():
        return None
    try:
        payload = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in config file {config_path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"Expected JSON object in config file {config_path}.")
    saved = payload.get("data_dir")
    if not saved:
        return None
    return normalize_data_dir(saved)


def save_data_dir(data_dir: str | Path, config_path: Path = CONFIG_PATH) -> Path:
    """Persist the chosen data_dir in config.json without mutating other keys."""
    resolved = normalize_data_dir(data_dir)
    existing: dict[str, object] = {}
    if config_path.exists():
        try:
            loaded = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing = dict(loaded)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in config file {config_path}: {exc}") from exc

    updated = {**existing, "data_dir": str(resolved)}
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
    return resolved


def resolve_data_dir(
    explicit: str | Path | None = None,
    *,
    config_path: Path = CONFIG_PATH,
    repo_root: Path = REPO_ROOT,
    default_dir: Path = DEFAULT_DATA_DIR,
) -> Path:
    """Resolve the active data root in priority order.

    Order:
    1. Explicit argument (e.g., --data-dir CLI flag)
    2. FAMILY_DIET_DATA_DIR environment variable
    3. Saved data_dir in ~/.family-diet/config.json
    4. Existing <repo>/data/family_profile.md (backward compatibility)
    5. Default ~/.family-diet
    """
    if explicit is not None and str(explicit).strip():
        return normalize_data_dir(explicit)

    env_val = os.environ.get(DATA_DIR_ENV, "").strip()
    if env_val:
        return normalize_data_dir(env_val)

    saved = load_saved_data_dir(config_path)
    if saved is not None:
        return saved

    if (repo_root / "data" / "family_profile.md").exists():
        return repo_root.resolve()

    return default_dir.expanduser().resolve()
