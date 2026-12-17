#!/usr/bin/env python3
"""Initialize local private household SSOT files from templates/ safely and idempotently."""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT / "templates"

MAPPINGS = [
    ("family_profile.template.md", ROOT / "data" / "family_profile.md"),
    ("inventory.template.json", ROOT / "data" / "inventory.json"),
    ("recipes.template.json", ROOT / "data" / "recipes.json"),
    ("food_log.template.csv", ROOT / "logs" / "food_log.csv"),
]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Initialize private data/ and logs/ files from templates/ without overwriting existing data."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing data/ and logs/food_log.csv files with clean templates.",
    )
    args = parser.parse_args()

    for subdir in ("data", "plans", "logs", "exports"):
        (ROOT / subdir).mkdir(parents=True, exist_ok=True)

    today_str = date.today().isoformat()
    created, skipped = [], []

    for tpl_name, target in MAPPINGS:
        src = TEMPLATES_DIR / tpl_name
        if not src.exists():
            raise FileNotFoundError(f"Missing template: {src}")
        if target.exists() and not args.force:
            skipped.append(str(target.relative_to(ROOT)))
            continue
        content = src.read_text(encoding="utf-8").replace("YYYY-MM-DD", today_str)
        target.write_text(content, encoding="utf-8")
        created.append(str(target.relative_to(ROOT)))

    if created:
        print("Created:", ", ".join(created))
    if skipped:
        print("Already exists (kept intact):", ", ".join(skipped))
    if not created and not skipped:
        print("Nothing to do.")


if __name__ == "__main__":
    main()
