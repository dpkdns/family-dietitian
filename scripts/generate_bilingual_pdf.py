#!/usr/bin/env python3
"""Generate mobile-friendly (or A4 print) bilingual meal plan & prep PDFs with SVG icons."""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from config import resolve_data_dir

ROOT = resolve_data_dir()
PLANS_DIR = ROOT / "plans"
EXPORTS_DIR = ROOT / "exports"

# Consistent 1.85-stroke authored SVG icons (24x24 viewBox)
ICONS = {
    "basket": (
        '<path d="M5 10h14l-1.4 8.5a2 2 0 0 1-2 1.5H8.4a2 2 0 0 1-2-1.5L5 10Z"/>'
        '<path d="M8.5 10 12 4l3.5 6"/><path d="M3 10h18"/>'
    ),
    "target": (
        '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/>'
        '<circle cx="12" cy="12" r="1.5" fill="currentColor" stroke="none"/>'
    ),
    "utensils": (
        '<path d="M4 3v7a3 3 0 0 0 6 0V3"/><path d="M7 3v18"/>'
        '<path d="M16 3v18"/><path d="M16 3c2.5 0 4 2 4 5s-1.5 5-4 5"/>'
    ),
    "link": (
        '<path d="M10 13a5 5 0 0 0 7.07 0l2.83-2.83a5 5 0 0 0-7.07-7.07L11 4.93"/>'
        '<path d="M14 11a5 5 0 0 0-7.07 0L4.1 13.83a5 5 0 0 0 7.07 7.07L13 19.07"/>'
    ),
    "arrow_up_right": '<path d="M7 17 17 7"/><path d="M8 7h9v9"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "users": (
        '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 19.5a6.5 6.5 0 0 1 13 0"/>'
        '<circle cx="17" cy="9" r="2.5"/><path d="M16.5 14.5a5 5 0 0 1 5 5"/>'
    ),
    "leaf": (
        '<path d="M19 5c-7 0-12 4-12 11 0 1.5.5 2.5 1.5 3.5C15.5 19.5 19 14 19 5Z"/>'
        '<path d="M7 19c2-3 5-6 9-8"/>'
    ),
    "dairy": (
        '<path d="M8 4h8l1 4v10a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V8l1-4Z"/>'
        '<path d="M7 10h10"/><path d="M9 4v4"/>'
    ),
    "protein": (
        '<ellipse cx="12" cy="12" rx="7" ry="4.5" transform="rotate(-35 12 12)"/>'
        '<path d="M9 15c1.5-2 4-4 6-6"/>'
    ),
    "grain": (
        '<path d="M12 20V5"/><path d="M12 8c-2.5 0-4-1.5-4-3.5C10 4.5 12 6 12 8Z"/>'
        '<path d="M12 12c2.5 0 4-1.5 4-3.5-2 0-4 1.5-4 3.5Z"/>'
        '<path d="M12 15c-2.5 0-4-1.5-4-3.5 2 0 4 1.5 4 3.5Z"/>'
    ),
    "fruit": (
        '<path d="M12 7c2.8-1.8 6-.4 6 3.5 0 4.5-3 8.5-6 8.5s-6-4-6-8.5C6 6.6 9.2 5.2 12 7Z"/>'
        '<path d="M12 7c0-2 1.2-3.5 3-4"/>'
    ),
    "veg": (
        '<path d="M16 4c2 0 4 1.5 4 3.5S18 11 16 11s-3-1.5-3-3.5S14 4 16 4Z"/>'
        '<path d="M13.5 9.5 6 17a2.5 2.5 0 0 0 3.5 3.5l7.5-7.5"/>'
        '<path d="M17 3v2"/><path d="M20 6h-2"/>'
    ),
    "nut": (
        '<path d="M12 4c4.5 0 7.5 3.5 7.5 8 0 4.8-3.5 8-7.5 8s-7.5-3.2-7.5-8c0-4.5 3-8 7.5-8Z"/>'
        '<path d="M6.5 9.5c3.5 1.2 7.5 1.2 11 0"/><path d="M12 4V2"/>'
    ),
    "sunrise": (
        '<path d="M12 4v3"/><path d="m5.5 8.5 2 2"/><path d="m18.5 8.5-2 2"/>'
        '<path d="M7 15a5 5 0 0 1 10 0"/><path d="M3 15h18"/><path d="M5 19h14"/>'
    ),
    "sun": (
        '<circle cx="12" cy="12" r="4.5"/><path d="M12 2.5v2"/><path d="M12 19.5v2"/>'
        '<path d="M4.5 12h-2"/><path d="M21.5 12h-2"/><path d="m6.2 6.2-1.4-1.4"/>'
        '<path d="m19.2 19.2-1.4-1.4"/><path d="m17.8 6.2 1.4-1.4"/><path d="m4.8 19.2 1.4-1.4"/>'
    ),
    "cup": (
        '<path d="M4 10h12v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5v-5Z"/>'
        '<path d="M16 11h2a2.5 2.5 0 0 1 0 5h-2"/><path d="M8 5c0 1.5 1 2 1 3"/><path d="M12 5c0 1.5 1 2 1 3"/>'
    ),
    "flame": (
        '<path d="M12 3c2.5 3 5 5.5 5 9.5a5 5 0 0 1-10 0c0-2.5 1.3-4.5 2.5-6 .5 1.5 1.5 2 2.5 2 0-2 0-3.8 0-5.5Z"/>'
    ),
    "moon": '<path d="M19.5 14.5A7.5 7.5 0 0 1 9.5 4.5a7.5 7.5 0 1 0 10 10Z"/>',
    "globe": (
        '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/>'
        '<path d="M12 3a13 13 0 0 1 0 18"/><path d="M12 3a13 13 0 0 0 0 18"/>'
    ),
}


def svg_icon(name: str, cls: str = "ico") -> str:
    """Return an inline authored SVG icon with uniform 1.85 stroke weight."""
    paths = ICONS.get(name, ICONS["leaf"])
    return (
        f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f"{paths}</svg>"
    )


def icon_for_category(category: str, item: str) -> str:
    """Map ingredient category/name (EN or HI) to an appropriate SVG icon."""
    cat = category.lower()
    text = f"{category} {item}".lower()
    if any(k in text for k in ("dairy", "milk", "paneer", "curd", "dahi", "डेयरी", "पनीर", "दही", "दूध")):
        return "dairy"
    if any(k in text for k in ("snack", "nut", "almond", "makhana", "chana", "peanut", "क्रंची", "मेवे", "चना", "मखाना", "बादाम", "मूँगफली")):
        return "nut"
    if "fruit" in cat or "फल" == cat.strip() or any(k in text for k in ("apple", "banana", "papaya", "pomegranate", "anar", "अनार", "सेब", "पपीता")):
        return "fruit"
    if any(k in text for k in ("veg", "tomato", "tamatar", "shimla", "onion", "ginger", "सब्ज़", "टमाटर", "शिमला", "प्याज़", "अदरक")):
        return "veg"
    if any(k in text for k in ("grain", "atta", "wheat", "rice", "आटा", "चावल", "गेहूँ")):
        return "grain"
    if any(k in text for k in ("protein", "dal", "soya", "lentil", "दाल", "सोया", "प्रोटीन")):
        return "protein"
    return "leaf"


def icon_for_window(window_text: str) -> str:
    """Map meal window text (EN or HI) to a time-of-day SVG icon."""
    t = window_text.lower()
    if any(k in t for k in ("7:", "8:00 am", "8:30 am", "सुबह", "breakfast")):
        return "sunrise"
    if any(k in t for k in ("12:", "दोपहर 12", "pre-lunch")):
        return "fruit"
    if any(k in t for k in ("1:00", "1:45", "दोपहर 1", "lunch")):
        return "sun"
    if any(k in t for k in ("3:", "4:00", "शाम 3", "afternoon")):
        return "cup"
    if any(k in t for k in ("4:45", "5:", "शाम 4", "pickleball", "पिकलबॉल")):
        return "flame"
    if any(k in t for k in ("8:30", "8:45", "9:", "रात", "dinner")):
        return "moon"
    return "clock"


def find_chrome_bin() -> Path:
    """Locate Chrome/Chromium across macOS, Linux, Windows, or CHROME_BIN env var."""
    env_bin = os.environ.get("CHROME_BIN", "").strip()
    if env_bin and Path(env_bin).exists():
        return Path(env_bin)

    candidates = [
        Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
        Path("/Applications/Chromium.app/Contents/MacOS/Chromium"),
        Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
        Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    ]
    for path in candidates:
        if path.exists():
            return path

    for cmd in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(cmd)
        if found:
            return Path(found)

    raise FileNotFoundError(
        "Chrome/Chromium binary not found. Install Google Chrome/Chromium or set CHROME_BIN."
    )


def parse_md_table_with_headers(lines: list[str], start_idx: int) -> tuple[list[str], list[list[str]]]:
    """Extract header row and data rows from a markdown table starting at start_idx."""
    headers = [c.strip() for c in lines[start_idx].strip().strip("|").split("|")]
    rows: list[list[str]] = []
    idx = start_idx + 2
    while idx < len(lines):
        line = lines[idx].strip()
        if not line.startswith("|"):
            break
        rows.append([c.strip() for c in line.strip("|").split("|")])
        idx += 1
    return headers, rows


def clean_md(text: str) -> str:
    """Convert basic inline markdown (**bold**, *italic*, `code`) into clean HTML."""
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    return escaped.replace("`", "")


def split_prep_label(prep_text: str) -> tuple[str, str]:
    """Extract leading time/duration badge (e.g., '**12:30 PM (25 min parallel):**') from steps."""
    m = re.match(r"^\*\*([^*]+):\*\*\s*(.*)$", prep_text.strip())
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return "", prep_text.strip()


def split_portions(portion_text: str) -> list[str]:
    """Split middot-delimited portion strings into clean per-member items."""
    parts = [p.strip() for p in re.split(r"\s*·\s*", portion_text.strip()) if p.strip()]
    return parts if parts else ([portion_text.strip()] if portion_text.strip() else [])


def parse_plan(plan_path: Path) -> dict:
    """Parse materials, summary bullets, EN/HI schedules, and verified links from plans/YYYY-MM-DD.md."""
    lines = plan_path.read_text(encoding="utf-8").splitlines()
    title = lines[0].lstrip("# ").strip() if lines else f"Meal Plan — {plan_path.stem}"

    summary_bullets: list[str] = []
    materials_headers: list[str] = []
    materials_rows: list[list[str]] = []
    hi_materials_headers: list[str] = []
    hi_materials_rows: list[list[str]] = []
    en_headers: list[str] = []
    en_rows: list[list[str]] = []
    hi_headers: list[str] = []
    hi_rows: list[list[str]] = []
    links: list[tuple[str, str]] = []

    section = ""
    for idx, raw in enumerate(lines):
        s = raw.strip()
        if s.startswith("## Materials Needed"):
            section = "materials"
            continue
        if s.startswith("## आज की ज़रूरी सामग्री"):
            section = "hi_materials"
            continue
        if s.startswith("## Daily Macro"):
            section = "summary"
            continue
        if s.startswith("## Meal Schedule"):
            section = "en_table"
            continue
        if s.startswith("## Verified Recipe"):
            section = "links"
            continue
        if s.startswith("## हिन्दी"):
            section = "hi_table"
            continue

        if section == "materials" and s.startswith("|") and not materials_rows:
            if "Category" in s or "Item" in s:
                materials_headers, materials_rows = parse_md_table_with_headers(lines, idx)
        elif section == "hi_materials" and s.startswith("|") and not hi_materials_rows:
            if "श्रेणी" in s or "सामग्री" in s:
                hi_materials_headers, hi_materials_rows = parse_md_table_with_headers(lines, idx)
        elif section == "summary" and s.startswith("- "):
            summary_bullets.append(s[2:])
        elif section == "en_table" and s.startswith("| Window |") and not en_rows:
            en_headers, en_rows = parse_md_table_with_headers(lines, idx)
        elif section == "hi_table" and s.startswith("| समय |") and not hi_rows:
            hi_headers, hi_rows = parse_md_table_with_headers(lines, idx)
        elif section == "links" and s.startswith("- "):
            m = re.search(r"\*\*([^*]+)\*\*\s*\[([^\]]+)\]\(([^)]+)\)", s)
            if m:
                prefix = m.group(1).rstrip(":").strip()
                title_part = m.group(2).strip()
                label = title_part if prefix.lower() in title_part.lower() else f"{prefix} — {title_part}"
                links.append((label, m.group(3)))

    return {
        "date": plan_path.stem,
        "title": title,
        "materials_headers": materials_headers,
        "materials": materials_rows,
        "hi_materials_headers": hi_materials_headers,
        "hi_materials": hi_materials_rows,
        "summary": summary_bullets,
        "en_headers": en_headers,
        "en_rows": en_rows,
        "hi_headers": hi_headers,
        "hi_rows": hi_rows,
        "links": links,
    }


def render_mobile_materials(rows: list[list[str]], heading: str, count_suffix: str) -> str:
    """Render compact phone-friendly ingredient checklist with category icons and quantity pills."""
    if not rows:
        return ""
    items_html = []
    for r in rows:
        cols = (r + [""] * 4)[:4]
        ico_name = icon_for_category(cols[0], cols[1])
        items_html.append(
            f"""
            <div class="mat-row">
              <div class="mat-ico-wrap">{svg_icon(ico_name, "ico-sm")}</div>
              <div class="mat-main">
                <div class="mat-top">
                  <span class="mat-name">{clean_md(cols[1])}</span>
                  <span class="qty-pill">{clean_md(cols[2])}</span>
                </div>
                <div class="mat-note">{clean_md(cols[3])}</div>
              </div>
            </div>"""
        )
    return f"""
  <section class="section-card mat-card">
    <div class="section-head">
      <div class="head-left">
        <span class="head-ico head-ico-green">{svg_icon("basket", "ico-md")}</span>
        <h2>{html.escape(heading)}</h2>
      </div>
      <span class="count-pill">{len(rows)} {html.escape(count_suffix)}</span>
    </div>
    <div class="mat-list">
      {''.join(items_html)}
    </div>
  </section>"""


def render_mobile_meal_cards(rows: list[list[str]], heading: str, labels: dict[str, str], is_hindi: bool = False) -> str:
    """Render single-column stacked meal cards optimized for one-handed mobile reading."""
    if not rows:
        return ""
    cards_html = []
    for r in rows:
        cols = (r + [""] * 5)[:5]
        win_ico = icon_for_window(cols[0])
        prep_badge, prep_body = split_prep_label(cols[1])
        portion_items = split_portions(cols[3])
        portions_html = "".join(f"<li>{clean_md(p)}</li>" for p in portion_items)
        prep_pill_html = f'<span class="time-pill">{html.escape(prep_badge)}</span>' if prep_badge else ""

        cards_html.append(
            f"""
      <article class="meal-card">
        <div class="meal-head">
          <div class="win-wrap">
            <span class="win-ico">{svg_icon(win_ico, "ico-sm")}</span>
            <span class="win-label">{clean_md(cols[0])}</span>
          </div>
          {prep_pill_html}
        </div>
        <h3 class="dish-title">{clean_md(cols[2])}</h3>
        <div class="meal-block">
          <div class="blk-label">{svg_icon("clock", "ico-xs")}<span>{html.escape(labels['prep'])}</span></div>
          <p class="blk-text">{clean_md(prep_body)}</p>
        </div>
        <div class="meal-block">
          <div class="blk-label">{svg_icon("users", "ico-xs")}<span>{html.escape(labels['portions'])}</span></div>
          <ul class="portion-list">{portions_html}</ul>
        </div>
        <div class="rationale-box">
          <div class="blk-label blk-label-warm">{svg_icon("leaf", "ico-xs")}<span>{html.escape(labels['why'])}</span></div>
          <p class="blk-text">{clean_md(cols[4])}</p>
        </div>
      </article>"""
        )
    head_icon = "globe" if is_hindi else "utensils"
    return f"""
  <section class="meals-section">
    <div class="section-head standalone-head">
      <div class="head-left">
        <span class="head-ico head-ico-forest">{svg_icon(head_icon, "ico-md")}</span>
        <h2>{html.escape(heading)}</h2>
      </div>
    </div>
    <div class="meal-stack">
      {''.join(cards_html)}
    </div>
  </section>"""


def render_mobile_html(plan: dict) -> str:
    """Build portrait mobile-first HTML document with consistent SVG icons."""
    hi_rows = plan["hi_rows"]
    subtitle = (
        "Mobile Kitchen Sheet · English + हिन्दी"
        if hi_rows
        else "Mobile Kitchen Sheet · Daily Plan & Prep"
    )

    en_materials = render_mobile_materials(
        plan["materials"],
        "Materials Needed Today",
        "items",
    )
    summary_items = "".join(f"<li>{clean_md(b)}</li>" for b in plan["summary"])
    summary_html = f"""
  <section class="section-card summary-card">
    <div class="section-head">
      <div class="head-left">
        <span class="head-ico head-ico-warm">{svg_icon("target", "ico-md")}</span>
        <h2>Daily Targets &amp; Notes</h2>
      </div>
    </div>
    <ul class="summary-list">{summary_items}</ul>
  </section>""" if plan["summary"] else ""

    en_meals = render_mobile_meal_cards(
        plan["en_rows"],
        "Meal Schedule & Prep",
        {"prep": "Prep Steps", "portions": "Portions", "why": "Why It Fits"},
        is_hindi=False,
    )

    hi_block = ""
    if hi_rows:
        hi_mat = render_mobile_materials(
            plan["hi_materials"],
            "आज के लिए ज़रूरी सामग्री",
            "सामग्री",
        )
        hi_meals = render_mobile_meal_cards(
            hi_rows,
            f"हिन्दी रसोई प्लान ({plan['date']})",
            {"prep": "कब क्या करें", "portions": "परिवार के हिस्से", "why": "पोषण का कारण"},
            is_hindi=True,
        )
        hi_block = f'<div class="page-break"></div>{hi_mat}{hi_meals}'

    links_html = ""
    if plan["links"]:
        pills = "".join(
            f'<a class="link-pill" href="{html.escape(url)}">'
            f'<span>{html.escape(label)}</span>{svg_icon("arrow_up_right", "ico-xs")}</a>'
            for label, url in plan["links"]
        )
        links_title = "Verified Recipe Links / रेसिपी लिंक" if hi_rows else "Verified Recipe Links"
        links_html = f"""
  <section class="section-card links-card">
    <div class="section-head">
      <div class="head-left">
        <span class="head-ico head-ico-forest">{svg_icon("link", "ico-md")}</span>
        <h2>{links_title}</h2>
      </div>
    </div>
    <div class="link-stack">{pills}</div>
  </section>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(plan['title'])}</title>
  <style>
    @page {{
      size: 122mm 216mm;
      margin: 6mm 6mm 8mm 6mm;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 0;
      background: #faf8f4;
      color: #1c1917;
      font-family: "Kohinoor Devanagari", "Tiro Devanagari Hindi", "Noto Sans Devanagari", "Nirmala UI", "Mangal", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      font-size: 10.5pt;
      line-height: 1.44;
      font-variant-numeric: tabular-nums;
      -webkit-font-smoothing: antialiased;
    }}
    .ico-md {{ width: 16px; height: 16px; display: block; }}
    .ico-sm {{ width: 14px; height: 14px; display: block; }}
    .ico-xs {{ width: 12px; height: 12px; display: block; flex-shrink: 0; }}
    header.hero {{
      background: #1b4332;
      color: #ffffff;
      padding: 10px 13px;
      border-radius: 14px;
      margin-bottom: 8px;
    }}
    header.hero h1 {{
      margin: 0 0 2px 0;
      font-size: 13pt;
      line-height: 1.22;
      font-weight: 700;
      letter-spacing: -0.02em;
    }}
    header.hero p {{
      margin: 0;
      font-size: 8.8pt;
      color: #d8f3dc;
    }}
    .section-card {{
      background: #ffffff;
      border: 1px solid #e5dfd3;
      border-radius: 14px;
      padding: 10px 11px;
      margin-bottom: 10px;
    }}
    .mat-card {{
      border-color: #cfe3d4;
    }}
    .summary-card {{
      background: #fdf8ec;
      border-color: #ead9b7;
      break-inside: avoid;
    }}
    .links-card {{
      break-inside: avoid;
      margin-top: 10px;
    }}
    .section-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 7px;
      break-after: avoid;
      page-break-after: avoid;
    }}
    .standalone-head {{
      margin: 12px 2px 8px 2px;
      break-after: avoid;
      page-break-after: avoid;
    }}
    .head-left {{
      display: flex;
      align-items: center;
      gap: 7px;
      min-width: 0;
    }}
    .head-left h2 {{
      margin: 0;
      font-size: 11.5pt;
      font-weight: 700;
      color: #1c1917;
      letter-spacing: -0.01em;
    }}
    .head-ico {{
      width: 26px;
      height: 26px;
      border-radius: 8px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }}
    .head-ico-green {{ background: #e6f4ea; color: #1b4332; }}
    .head-ico-forest {{ background: #e8efe9; color: #1b4332; }}
    .head-ico-warm {{ background: #f6e7c8; color: #7c4a03; }}
    .count-pill {{
      background: #e6f4ea;
      color: #1b4332;
      font-size: 8.5pt;
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 999px;
      white-space: nowrap;
    }}
    .mat-list {{
      display: flex;
      flex-direction: column;
      gap: 4.5px;
    }}
    .mat-row {{
      display: flex;
      align-items: flex-start;
      gap: 7px;
      padding: 4.5px 7px;
      background: #f8fbf9;
      border: 1px solid #e1ece4;
      border-radius: 10px;
      break-inside: avoid;
    }}
    .mat-ico-wrap {{
      width: 22px;
      height: 22px;
      border-radius: 6px;
      background: #e6f4ea;
      color: #1b4332;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      margin-top: 1px;
      flex-shrink: 0;
    }}
    .mat-main {{ flex: 1; min-width: 0; }}
    .mat-top {{
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 6px;
    }}
    .mat-name {{
      font-size: 9.4pt;
      font-weight: 700;
      color: #1c1917;
      line-height: 1.25;
    }}
    .qty-pill {{
      background: #1b4332;
      color: #ffffff;
      font-size: 8.1pt;
      font-weight: 700;
      padding: 1.5px 6.5px;
      border-radius: 999px;
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .mat-note {{
      font-size: 8.3pt;
      color: #57534e;
      margin-top: 1.5px;
      line-height: 1.3;
    }}
    .summary-list {{
      margin: 0;
      padding-left: 16px;
    }}
    .summary-list li {{
      font-size: 9.5pt;
      color: #3f3628;
      margin-bottom: 4px;
    }}
    .summary-list li:last-child {{ margin-bottom: 0; }}
    .meal-stack {{
      display: flex;
      flex-direction: column;
      gap: 9px;
    }}
    .meal-card {{
      background: #ffffff;
      border: 1px solid #e5dfd3;
      border-radius: 14px;
      padding: 11px 12px;
      break-inside: avoid;
    }}
    .meal-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
      margin-bottom: 6px;
      flex-wrap: wrap;
    }}
    .win-wrap {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      color: #1b4332;
      font-size: 9.2pt;
      font-weight: 700;
    }}
    .win-ico {{
      width: 22px;
      height: 22px;
      border-radius: 7px;
      background: #eef5f0;
      color: #1b4332;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }}
    .time-pill {{
      background: #f2ede4;
      color: #44403c;
      border: 1px solid #e2d9ca;
      font-size: 8.2pt;
      font-weight: 600;
      padding: 2px 7px;
      border-radius: 999px;
    }}
    .dish-title {{
      margin: 0 0 8px 0;
      font-size: 11.2pt;
      line-height: 1.28;
      font-weight: 700;
      color: #1c1917;
    }}
    .meal-block {{
      margin-bottom: 7px;
    }}
    .blk-label {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 8.3pt;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.03em;
      color: #1b4332;
      margin-bottom: 2px;
    }}
    .blk-label-warm {{
      color: #7c4a03;
    }}
    .blk-text {{
      margin: 0;
      font-size: 9.6pt;
      color: #292524;
      line-height: 1.42;
    }}
    .portion-list {{
      margin: 2px 0 0 0;
      padding-left: 15px;
    }}
    .portion-list li {{
      font-size: 9.5pt;
      color: #1c1917;
      margin-bottom: 2.5px;
      line-height: 1.38;
    }}
    .portion-list li:last-child {{ margin-bottom: 0; }}
    .rationale-box {{
      background: #fdf6e7;
      border: 1px solid #ebd8b7;
      border-radius: 10px;
      padding: 7px 9px;
      margin-top: 6px;
    }}
    .rationale-box .blk-text {{
      font-size: 9.1pt;
      color: #5c3d0e;
    }}
    .link-stack {{
      display: flex;
      flex-direction: column;
      gap: 6px;
    }}
    .link-pill {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      padding: 8px 10px;
      border-radius: 10px;
      background: #f4f7f5;
      border: 1px solid #d5e2da;
      color: #1b4332;
      font-size: 9.4pt;
      font-weight: 600;
      text-decoration: none;
    }}
    .page-break {{ page-break-before: always; }}
  </style>
</head>
<body>
  <header class="hero">
    <h1>{html.escape(plan['title'])}</h1>
    <p>{subtitle}</p>
  </header>

  {en_materials}
  {summary_html}
  {en_meals}
  {hi_block}
  {links_html}
</body>
</html>
"""


def render_a4_html(plan: dict) -> str:
    """Build landscape A4 print HTML document with consistent SVG icons."""
    summary_html = "".join(f"<li>{clean_md(b)}</li>" for b in plan["summary"])
    hi_rows = plan["hi_rows"]

    materials_html = ""
    if plan["materials"]:
        m_headers = (plan["materials_headers"] + ["Category", "Item", "Total Qty Needed", "Used In & Stock Note"])[:4]
        mat_rows_html = []
        for r in plan["materials"]:
            cols = (r + [""] * 4)[:4]
            ico = svg_icon(icon_for_category(cols[0], cols[1]), "ico-xs")
            mat_rows_html.append(
                "<tr>"
                f"<td class='col-cat'><span class='inline-ico'>{ico}{clean_md(cols[0])}</span></td>"
                f"<td class='col-dish'>{clean_md(cols[1])}</td>"
                f"<td class='col-qty'>{clean_md(cols[2])}</td>"
                f"<td>{clean_md(cols[3])}</td>"
                "</tr>"
            )
        mat_title = "Materials Needed for the Day (Quantities) / आज के लिए ज़रूरी सामग्री" if hi_rows else "Materials Needed for the Day (Quantities)"
        materials_html = f"""
  <section class="card materials">
    <h2><span class="inline-ico">{svg_icon("basket", "ico-sm")}{mat_title}</span></h2>
    <table>
      <thead><tr><th>{html.escape(m_headers[0])}</th><th>{html.escape(m_headers[1])}</th><th>{html.escape(m_headers[2])}</th><th>{html.escape(m_headers[3])}</th></tr></thead>
      <tbody>{''.join(mat_rows_html)}</tbody>
    </table>
  </section>"""

    hi_materials_html = ""
    if plan["hi_materials"]:
        hm_headers = (plan["hi_materials_headers"] + ["श्रेणी", "सामग्री", "कुल मात्रा", "कहाँ उपयोग और स्टॉक स्थिति"])[:4]
        hi_mat_rows_html = []
        for r in plan["hi_materials"]:
            cols = (r + [""] * 4)[:4]
            ico = svg_icon(icon_for_category(cols[0], cols[1]), "ico-xs")
            hi_mat_rows_html.append(
                "<tr>"
                f"<td class='col-cat'><span class='inline-ico'>{ico}{clean_md(cols[0])}</span></td>"
                f"<td class='col-dish'>{clean_md(cols[1])}</td>"
                f"<td class='col-qty'>{clean_md(cols[2])}</td>"
                f"<td>{clean_md(cols[3])}</td>"
                "</tr>"
            )
        hi_materials_html = f"""
          <h3><span class="inline-ico">{svg_icon("basket", "ico-sm")}आज के लिए ज़रूरी सामग्री (मात्रा सहित)</span></h3>
          <table class="hi-mat-table">
            <thead><tr><th>{html.escape(hm_headers[0])}</th><th>{html.escape(hm_headers[1])}</th><th>{html.escape(hm_headers[2])}</th><th>{html.escape(hm_headers[3])}</th></tr></thead>
            <tbody>{''.join(hi_mat_rows_html)}</tbody>
          </table>"""

    en_body_parts = []
    for r in plan["en_rows"]:
        cols = (r + [""] * 5)[:5]
        ico = svg_icon(icon_for_window(cols[0]), "ico-xs")
        en_body_parts.append(
            "<tr>"
            f"<td class='col-win'><span class='inline-ico'>{ico}{clean_md(cols[0])}</span></td>"
            f"<td>{clean_md(cols[1])}</td>"
            f"<td class='col-dish'>{clean_md(cols[2])}</td>"
            f"<td>{clean_md(cols[3])}</td>"
            f"<td>{clean_md(cols[4])}</td>"
            "</tr>"
        )

    hi_section_html = ""
    if hi_rows:
        hi_hdrs = (plan["hi_headers"] + ["समय", "कब क्या तैयारी करें", "व्यंजन", "परिवार के हिस्से", "पोषण का कारण"])[:5]
        hi_body_parts = []
        for r in hi_rows:
            cols = (r + [""] * 5)[:5]
            ico = svg_icon(icon_for_window(cols[0]), "ico-xs")
            hi_body_parts.append(
                "<tr>"
                f"<td class='col-win'><span class='inline-ico'>{ico}{clean_md(cols[0])}</span></td>"
                f"<td>{clean_md(cols[1])}</td>"
                f"<td class='col-dish'>{clean_md(cols[2])}</td>"
                f"<td>{clean_md(cols[3])}</td>"
                f"<td>{clean_md(cols[4])}</td>"
                "</tr>"
            )
        hi_section_html = f"""
        <div class="page-break"></div>
        <section class="card hi-section">
          <h2>हिन्दी योजना — परिवार का दैनिक भोजन व तैयारी प्लान ({html.escape(plan['date'])})</h2>
          <p class="subtitle">घर पर ताज़ा बना भोजन · पहले से तय समय के अनुसार तैयारी</p>
          {hi_materials_html}
          <table>
            <thead><tr><th>{html.escape(hi_hdrs[0])}</th><th>{html.escape(hi_hdrs[1])}</th><th>{html.escape(hi_hdrs[2])}</th><th>{html.escape(hi_hdrs[3])}</th><th>{html.escape(hi_hdrs[4])}</th></tr></thead>
            <tbody>{''.join(hi_body_parts)}</tbody>
          </table>
        </section>"""

    links_html = "".join(
        f"<li><a href='{html.escape(url)}'>{html.escape(label)}</a></li>"
        for label, url in plan["links"]
    )
    en_hdrs = (plan["en_headers"] + ["Window", "Prep Block (What to do when)", "Dish", "Family Portions", "Nutritional Rationale"])[:5]
    subtitle_text = (
        "Bilingual Family Meal Plan &amp; Prep Timeline (English + हिन्दी)"
        if hi_rows
        else "Family Meal Plan &amp; Prep Timeline"
    )
    links_title = "Verified Recipe Links / रेसिपी लिंक" if hi_rows else "Verified Recipe Links"
    links_section_html = (
        f'<section class="card links"><h2>{links_title}</h2><ul>{links_html}</ul></section>'
        if links_html
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(plan['title'])}</title>
  <style>
    @page {{ size: A4 landscape; margin: 12mm 12mm 14mm 12mm; }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Kohinoor Devanagari", "Tiro Devanagari Hindi", "Noto Sans Devanagari", "Nirmala UI", "Mangal", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      color: #1c1917;
      font-size: 9.5pt;
      line-height: 1.42;
      background: #ffffff;
      font-variant-numeric: tabular-nums;
    }}
    .ico-sm {{ width: 14px; height: 14px; flex-shrink: 0; }}
    .ico-xs {{ width: 12px; height: 12px; flex-shrink: 0; }}
    .inline-ico {{ display: inline-flex; align-items: center; gap: 5px; }}
    header {{ background: #1b4332; color: #ffffff; padding: 12px 16px; border-radius: 10px; margin-bottom: 10px; }}
    header h1 {{ margin: 0 0 3px 0; font-size: 14pt; font-weight: 700; }}
    header p {{ margin: 0; font-size: 9pt; color: #d8f3dc; }}
    .card {{ border: 1px solid #e5dfd3; border-radius: 10px; padding: 10px 12px; margin-bottom: 10px; background: #ffffff; }}
    .summary {{ background: #fdf8ec; border-color: #ead9b7; }}
    .materials {{ background: #f8fbf9; border-color: #cfe3d4; }}
    .materials th {{ background: #1b4332; }}
    .col-cat {{ width: 16%; font-weight: 600; color: #1b4332; }}
    .col-qty {{ width: 22%; font-weight: 600; color: #1c1917; }}
    .hi-mat-table {{ margin-bottom: 10px; }}
    .hi-section h3 {{ margin: 4px 0 6px 0; font-size: 10pt; color: #1b4332; }}
    .summary ul {{ margin: 4px 0 0 0; padding-left: 18px; }}
    .summary li {{ margin-bottom: 2px; }}
    h2 {{ margin: 0 0 6px 0; font-size: 11.5pt; color: #1b4332; }}
    .subtitle {{ margin: 0 0 8px 0; font-size: 8.8pt; color: #57534e; }}
    table {{ width: 100%; border-collapse: collapse; table-layout: fixed; }}
    th, td {{ border: 1px solid #e5dfd3; padding: 5px 6px; vertical-align: top; text-align: left; word-wrap: break-word; }}
    th {{ background: #1b4332; color: #ffffff; font-weight: 600; font-size: 8.8pt; }}
    tbody tr:nth-child(even) {{ background: #faf8f4; }}
    .col-win {{ width: 14%; font-weight: 600; color: #1b4332; }}
    .col-dish {{ width: 18%; font-weight: 600; }}
    .page-break {{ page-break-before: always; }}
    .links {{ break-inside: avoid; }}
    .links ul {{ margin: 4px 0 0 0; padding-left: 0; display: flex; flex-wrap: wrap; gap: 18px; list-style: none; }}
    .links a {{ color: #1b4332; text-decoration: none; font-weight: 600; }}
  </style>
</head>
<body>
  <header><h1>{html.escape(plan['title'])}</h1><p>{subtitle_text}</p></header>
  {materials_html}
  <section class="card summary"><h2>Daily Macro &amp; Household Snapshot</h2><ul>{summary_html}</ul></section>
  <section class="card">
    <h2>Meal Schedule, Prep Timeline &amp; Nutritional Rationale</h2>
    <table>
      <thead><tr><th>{html.escape(en_hdrs[0])}</th><th>{html.escape(en_hdrs[1])}</th><th>{html.escape(en_hdrs[2])}</th><th>{html.escape(en_hdrs[3])}</th><th>{html.escape(en_hdrs[4])}</th></tr></thead>
      <tbody>{''.join(en_body_parts)}</tbody>
    </table>
  </section>
  {hi_section_html}
  {links_section_html}
</body>
</html>
"""


def html_to_pdf_chrome(html_content: str, output_pdf: Path) -> None:
    """Render HTML to PDF via headless Chrome/Chromium."""
    chrome_bin = find_chrome_bin()

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        html_file = tmp_path / "plan.html"
        profile_dir = tmp_path / "chrome_profile"
        html_file.write_text(html_content, encoding="utf-8")

        cmd = [
            str(chrome_bin),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--user-data-dir={profile_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={output_pdf}",
            html_file.as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if result.returncode != 0 or not output_pdf.exists():
            raise RuntimeError(
                f"Chrome PDF generation failed (code {result.returncode}): {result.stderr}"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate mobile-friendly or A4 bilingual meal plan PDF.")
    parser.add_argument("--date", help="Plan date YYYY-MM-DD (defaults to latest plans/*.md)")
    parser.add_argument("--data-dir", help="Optional override for household data directory.")
    parser.add_argument("--output", help="Optional output PDF path")
    parser.add_argument(
        "--layout",
        choices=("mobile", "a4"),
        default="mobile",
        help="Page layout: 'mobile' (portrait phone-friendly cards, default) or 'a4' (landscape print).",
    )
    args = parser.parse_args()

    data_root = resolve_data_dir(args.data_dir)
    plans_dir = data_root / "plans"
    exports_dir = data_root / "exports"

    if args.date:
        plan_path = plans_dir / f"{args.date}.md"
    else:
        candidates = sorted(plans_dir.glob("20*.md"))
        if not candidates:
            raise FileNotFoundError(f"No plans/YYYY-MM-DD.md files found in {plans_dir}.")
        plan_path = candidates[-1]

    if not plan_path.exists():
        raise FileNotFoundError(f"Plan file not found: {plan_path}")

    exports_dir.mkdir(parents=True, exist_ok=True)
    out_pdf = Path(args.output) if args.output else exports_dir / f"Meal_Plan_{plan_path.stem}_EN_HI.pdf"

    plan = parse_plan(plan_path)
    html_content = render_mobile_html(plan) if args.layout == "mobile" else render_a4_html(plan)
    html_to_pdf_chrome(html_content, out_pdf)
    print(f"Generated {args.layout} PDF: {out_pdf}")


if __name__ == "__main__":
    main()
