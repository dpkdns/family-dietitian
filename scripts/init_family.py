#!/usr/bin/env python3
"""Initialize local private household SSOT files from templates/ safely and idempotently."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from config import (
    CONFIG_PATH,
    DEFAULT_DATA_DIR,
    REPO_ROOT,
    load_saved_data_dir,
    normalize_data_dir,
    save_data_dir,
)

TEMPLATES_DIR = REPO_ROOT / "templates"

TEMPLATE_TARGETS = [
    ("family_profile.template.md", ("data", "family_profile.md")),
    ("inventory.template.json", ("data", "inventory.json")),
    ("recipes.template.json", ("data", "recipes.json")),
    ("food_log.template.csv", ("logs", "food_log.csv")),
]


def _choose_data_dir(explicit: str | None) -> Path:
    """Determine the target data directory, prompting interactively when unset."""
    if explicit is not None and explicit.strip():
        return normalize_data_dir(explicit)

    saved = load_saved_data_dir()
    suggested = saved if saved is not None else DEFAULT_DATA_DIR
    repo_profile = REPO_ROOT / "data" / "family_profile.md"

    if sys.stdin.isatty():
        if saved is None and repo_profile.exists():
            print(f"Note: existing household data detected at {REPO_ROOT / 'data'}.")
            print("It will NOT be moved or deleted automatically.")
        reply = input(
            f"Where should family-diet keep your private data? [{suggested}]: "
        ).strip()
        return normalize_data_dir(reply) if reply else suggested.resolve()

    return suggested.resolve()


def initialize_data_dir(data_dir: Path, *, force: bool = False) -> tuple[list[str], list[str]]:
    """Create household subdirectories and copy missing template files idempotently."""
    for subdir in ("data", "plans", "logs", "exports"):
        (data_dir / subdir).mkdir(parents=True, exist_ok=True)

    today_str = date.today().isoformat()
    created: list[str] = []
    skipped: list[str] = []

    for tpl_name, rel_parts in TEMPLATE_TARGETS:
        src = TEMPLATES_DIR / tpl_name
        if not src.exists():
            raise FileNotFoundError(f"Missing template: {src}")
        target = data_dir.joinpath(*rel_parts)
        rel_label = "/".join(rel_parts)
        if target.exists() and not force:
            skipped.append(rel_label)
            continue
        content = src.read_text(encoding="utf-8").replace("YYYY-MM-DD", today_str)
        target.write_text(content, encoding="utf-8")
        created.append(rel_label)

    return created, skipped


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Choose where family-diet stores private household data (default: ~/.family-diet) "
            "and initialize data/ and logs/ files from templates/ without overwriting existing data."
        )
    )
    parser.add_argument(
        "--data-dir",
        help=f"Directory to store private data/plans/logs/exports (default: {DEFAULT_DATA_DIR}).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing data/ and logs/food_log.csv files with clean templates.",
    )
    args = parser.parse_args()

    data_dir = _choose_data_dir(args.data_dir)
    saved_path = save_data_dir(data_dir)
    created, skipped = initialize_data_dir(saved_path, force=args.force)

    print(f"Data directory: {saved_path}")
    print(f"Saved config:   {CONFIG_PATH}")
    if created:
        print("Created:", ", ".join(created))
    if skipped:
        print("Already exists (kept intact):", ", ".join(skipped))
    if not created and not skipped:
        print("Nothing to do.")


if __name__ == "__main__":
    main()
