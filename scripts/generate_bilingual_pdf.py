#!/usr/bin/env python3
"""Generate shareable bilingual English + Hindi (हिन्दी) meal plan & prep PDFs."""

from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLANS_DIR = ROOT / "plans"
EXPORTS_DIR = ROOT / "exports"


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

# Fallback everyday Hindi labels if a future plan omits the Hindi section
WINDOW_HI_FALLBACK = {
    "breakfast": "सुबह का नाश्ता",
    "lunch": "दोपहर का खाना",
    "dinner": "रात का खाना",
    "evening": "शाम का नाश्ता",
    "pre-lunch": "लंच से पहले फल",
}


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
    """Strip inline markdown markers for clean HTML text rendering."""
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", html.escape(text))
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    return text.replace("`", "")


def parse_plan(plan_path: Path) -> dict:
    """Parse summary bullets, EN table, HI table, and verified links from plans/YYYY-MM-DD.md."""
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
                links.append((f"{m.group(1).rstrip(':')} — {m.group(2)}", m.group(3)))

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


def render_html(plan: dict) -> str:
    """Build print-ready bilingual A4 HTML document with Devanagari fonts."""
    summary_html = "".join(f"<li>{clean_md(b)}</li>" for b in plan["summary"])

    materials_html = ""
    if plan["materials"]:
        m_headers = (plan["materials_headers"] + ["Category", "Item", "Total Qty Needed", "Used In & Stock Note"])[:4]
        mat_rows_html = []
        for r in plan["materials"]:
            cols = (r + [""] * 4)[:4]
            mat_rows_html.append(
                "<tr>"
                f"<td class='col-cat'>{clean_md(cols[0])}</td>"
                f"<td class='col-dish'>{clean_md(cols[1])}</td>"
                f"<td class='col-qty'>{clean_md(cols[2])}</td>"
                f"<td>{clean_md(cols[3])}</td>"
                "</tr>"
            )
        mat_title = "Materials Needed for the Day (Quantities) / आज के लिए ज़रूरी सामग्री" if plan["hi_rows"] else "Materials Needed for the Day (Quantities)"
        materials_html = f"""
  <section class="card materials">
    <h2>{mat_title}</h2>
    <table>
      <thead>
        <tr>
          <th>{html.escape(m_headers[0])}</th>
          <th>{html.escape(m_headers[1])}</th>
          <th>{html.escape(m_headers[2])}</th>
          <th>{html.escape(m_headers[3])}</th>
        </tr>
      </thead>
      <tbody>
        {''.join(mat_rows_html)}
      </tbody>
    </table>
  </section>"""

    hi_materials_html = ""
    if plan["hi_materials"]:
        hm_headers = (plan["hi_materials_headers"] + ["श्रेणी", "सामग्री", "कुल मात्रा", "कहाँ उपयोग और स्टॉक स्थिति"])[:4]
        hi_mat_rows_html = []
        for r in plan["hi_materials"]:
            cols = (r + [""] * 4)[:4]
            hi_mat_rows_html.append(
                "<tr>"
                f"<td class='col-cat'>{clean_md(cols[0])}</td>"
                f"<td class='col-dish'>{clean_md(cols[1])}</td>"
                f"<td class='col-qty'>{clean_md(cols[2])}</td>"
                f"<td>{clean_md(cols[3])}</td>"
                "</tr>"
            )
        hi_materials_html = f"""
          <h3>आज के लिए ज़रूरी सामग्री (मात्रा सहित)</h3>
          <table class="hi-mat-table">
            <thead>
              <tr>
                <th>{html.escape(hm_headers[0])}</th>
                <th>{html.escape(hm_headers[1])}</th>
                <th>{html.escape(hm_headers[2])}</th>
                <th>{html.escape(hm_headers[3])}</th>
              </tr>
            </thead>
            <tbody>
              {''.join(hi_mat_rows_html)}
            </tbody>
          </table>"""

    en_body_parts = []
    for r in plan["en_rows"]:
        cols = (r + [""] * 5)[:5]
        en_body_parts.append(
            "<tr>"
            f"<td class='col-win'>{clean_md(cols[0])}</td>"
            f"<td>{clean_md(cols[1])}</td>"
            f"<td class='col-dish'>{clean_md(cols[2])}</td>"
            f"<td>{clean_md(cols[3])}</td>"
            f"<td>{clean_md(cols[4])}</td>"
            "</tr>"
        )
    en_rows_html = "\n".join(en_body_parts)

    hi_rows = plan["hi_rows"]
    if hi_rows:
        hi_hdrs = (plan["hi_headers"] + ["समय", "कब क्या तैयारी करें", "व्यंजन", "परिवार के हिस्से", "पोषण का कारण"])[:5]
        hi_body_parts = []
        for r in hi_rows:
            cols = (r + [""] * 5)[:5]
            hi_body_parts.append(
                "<tr>"
                f"<td class='col-win'>{clean_md(cols[0])}</td>"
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
            <thead>
              <tr>
                <th>{html.escape(hi_hdrs[0])}</th>
                <th>{html.escape(hi_hdrs[1])}</th>
                <th>{html.escape(hi_hdrs[2])}</th>
                <th>{html.escape(hi_hdrs[3])}</th>
                <th>{html.escape(hi_hdrs[4])}</th>
              </tr>
            </thead>
            <tbody>
              {''.join(hi_body_parts)}
            </tbody>
          </table>
        </section>
        """
    else:
        hi_section_html = ""

    links_html = "".join(
        f"<li><a href='{html.escape(url)}'>{html.escape(label)} &#8599;</a></li>"
        for label, url in plan["links"]
    )

    en_hdrs = (plan["en_headers"] + ["Window", "Prep Block (What to do when)", "Dish", "Family Portions", "Nutritional Rationale"])[:5]
    subtitle_text = (
        "Bilingual Family Meal Plan &amp; Prep Timeline (English + हिन्दी) · Single-Source Kitchen Sheet"
        if hi_rows
        else "Family Meal Plan &amp; Prep Timeline · Single-Source Kitchen Sheet"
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
    @page {{
      size: A4 landscape;
      margin: 12mm 12mm 14mm 12mm;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Kohinoor Devanagari", "Tiro Devanagari Hindi", "Noto Sans Devanagari", "Nirmala UI", "Mangal", -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
      color: #0f172a;
      font-size: 9.5pt;
      line-height: 1.42;
      background: #ffffff;
    }}
    header {{
      background: #1f4e5f;
      color: #ffffff;
      padding: 12px 16px;
      border-radius: 8px;
      margin-bottom: 10px;
    }}
    header h1 {{
      margin: 0 0 3px 0;
      font-size: 14pt;
      font-weight: 700;
    }}
    header p {{
      margin: 0;
      font-size: 9pt;
      color: #dbeafe;
    }}
    .card {{
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      padding: 10px 12px;
      margin-bottom: 10px;
      background: #ffffff;
    }}
    .summary {{
      background: #fffbeb;
      border-color: #fde68a;
    }}
    .materials {{
      background: #f0fdf4;
      border-color: #bbf7d0;
    }}
    .materials th {{
      background: #166534;
    }}
    .col-cat {{ width: 15%; font-weight: 600; color: #166534; }}
    .col-qty {{ width: 22%; font-weight: 600; color: #0f172a; }}
    .hi-mat-table {{ margin-bottom: 10px; }}
    .hi-section h3 {{ margin: 4px 0 6px 0; font-size: 10pt; color: #166534; }}
    .summary ul {{
      margin: 4px 0 0 0;
      padding-left: 18px;
    }}
    .summary li {{ margin-bottom: 2px; }}
    h2 {{
      margin: 0 0 6px 0;
      font-size: 11.5pt;
      color: #1f4e5f;
    }}
    .subtitle {{
      margin: 0 0 8px 0;
      font-size: 8.8pt;
      color: #475569;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      table-layout: fixed;
    }}
    th, td {{
      border: 1px solid #cbd5e1;
      padding: 5px 6px;
      vertical-align: top;
      text-align: left;
      word-wrap: break-word;
    }}
    th {{
      background: #1f4e5f;
      color: #ffffff;
      font-weight: 600;
      font-size: 8.8pt;
    }}
    tbody tr:nth-child(even) {{ background: #f8fafc; }}
    .col-win {{ width: 13%; font-weight: 600; color: #1f4e5f; }}
    .col-dish {{ width: 18%; font-weight: 600; }}
    .page-break {{ page-break-before: always; }}
    .links {{ break-inside: avoid; }}
    .links ul {{
      margin: 4px 0 0 0;
      padding-left: 18px;
      display: flex;
      flex-wrap: wrap;
      gap: 18px;
      list-style: none;
      padding-left: 0;
    }}
    .links li {{
      margin-bottom: 0;
      font-size: 9pt;
    }}
    .links a {{ color: #0369a1; text-decoration: none; font-weight: 600; }}
  </style>
</head>
<body>
  <header>
    <h1>{html.escape(plan['title'])}</h1>
    <p>{subtitle_text}</p>
  </header>

  {materials_html}

  <section class="card summary">
    <h2>Daily Macro &amp; Household Snapshot</h2>
    <ul>{summary_html}</ul>
  </section>

  <section class="card">
    <h2>Meal Schedule, Prep Timeline &amp; Nutritional Rationale</h2>
    <table>
      <thead>
        <tr>
          <th>{html.escape(en_hdrs[0])}</th>
          <th>{html.escape(en_hdrs[1])}</th>
          <th>{html.escape(en_hdrs[2])}</th>
          <th>{html.escape(en_hdrs[3])}</th>
          <th>{html.escape(en_hdrs[4])}</th>
        </tr>
      </thead>
      <tbody>
        {en_rows_html}
      </tbody>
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
    parser = argparse.ArgumentParser(description="Generate bilingual EN/HI meal plan PDF.")
    parser.add_argument("--date", help="Plan date YYYY-MM-DD (defaults to latest plans/*.md)")
    parser.add_argument("--output", help="Optional output PDF path")
    args = parser.parse_args()

    if args.date:
        plan_path = PLANS_DIR / f"{args.date}.md"
    else:
        candidates = sorted(PLANS_DIR.glob("20*.md"))
        if not candidates:
            raise FileNotFoundError("No plans/YYYY-MM-DD.md files found.")
        plan_path = candidates[-1]

    if not plan_path.exists():
        raise FileNotFoundError(f"Plan file not found: {plan_path}")

    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_pdf = Path(args.output) if args.output else EXPORTS_DIR / f"Meal_Plan_{plan_path.stem}_EN_HI.pdf"

    plan = parse_plan(plan_path)
    html_content = render_html(plan)
    html_to_pdf_chrome(html_content, out_pdf)
    print(f"Generated bilingual PDF: {out_pdf}")


if __name__ == "__main__":
    main()
