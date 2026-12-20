#!/usr/bin/env python3
"""Generate/update exports/Family_Meal_Plan_and_Food_Log.xlsx idempotently."""

from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from config import resolve_data_dir

import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = resolve_data_dir()
PROFILE_PATH = ROOT / "data" / "family_profile.md"
INVENTORY_PATH = ROOT / "data" / "inventory.json"
FOOD_LOG_PATH = ROOT / "logs" / "food_log.csv"
PLANS_DIR = ROOT / "plans"
EXPORT_PATH = ROOT / "exports" / "Family_Meal_Plan_and_Food_Log.xlsx"


def configure_data_root(data_dir: Path) -> None:
    """Point module paths at the resolved household data directory."""
    global ROOT, PROFILE_PATH, INVENTORY_PATH, FOOD_LOG_PATH, PLANS_DIR, EXPORT_PATH
    ROOT = data_dir
    PROFILE_PATH = ROOT / "data" / "family_profile.md"
    INVENTORY_PATH = ROOT / "data" / "inventory.json"
    FOOD_LOG_PATH = ROOT / "logs" / "food_log.csv"
    PLANS_DIR = ROOT / "plans"
    EXPORT_PATH = ROOT / "exports" / "Family_Meal_Plan_and_Food_Log.xlsx"

FONT_NAME = "Calibri"
HEADER_FILL = PatternFill("solid", fgColor="1F4E5F")
SUBHEADER_FILL = PatternFill("solid", fgColor="D9EAEF")
ALT_ROW_FILL = PatternFill("solid", fgColor="F7FAFC")
KPI_BG_FILL = PatternFill("solid", fgColor="EEF6F8")
TOTAL_FILL = PatternFill("solid", fgColor="E2EEF2")
NOTE_FILL = PatternFill("solid", fgColor="FFF8E7")

STATUS_FILLS = {
    "Followed": PatternFill("solid", fgColor="DCFCE7"),
    "Modified": PatternFill("solid", fgColor="FEF3C7"),
    "Pending Confirmation": PatternFill("solid", fgColor="FFEDD5"),
    "Planned": PatternFill("solid", fgColor="DBEAFE"),
    "Skipped": PatternFill("solid", fgColor="FEE2E2"),
    "Extra/Unplanned": PatternFill("solid", fgColor="F3E8FF"),
    "in_stock": PatternFill("solid", fgColor="DCFCE7"),
    "low": PatternFill("solid", fgColor="FEF3C7"),
    "to_buy": PatternFill("solid", fgColor="FEE2E2"),
}

THIN_BORDER_SIDE = Side(style="thin", color="CBD5E1")
GRID_BORDER = Border(
    left=THIN_BORDER_SIDE,
    right=THIN_BORDER_SIDE,
    top=THIN_BORDER_SIDE,
    bottom=THIN_BORDER_SIDE,
)


def _to_number(value: str) -> float | None:
    """Convert numeric string to int/float if possible, else return None."""
    cleaned = (value or "").strip()
    if not cleaned:
        return None
    try:
        num = float(cleaned)
        return int(num) if num.is_integer() else num
    except ValueError:
        return None


def _midpoint_from_range(text: str) -> float | None:
    """Extract numeric midpoint from strings like '1950-2050' or '110–125'."""
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", text or "")]
    if not nums:
        return None
    if len(nums) == 1:
        return nums[0]
    return round((nums[0] + nums[1]) / 2, 1)


def load_existing_manual_notes() -> dict[tuple[str, str, str, str], str]:
    """Preserve user-entered Manual Notes from an existing workbook on rerun."""
    if not EXPORT_PATH.exists():
        return {}
    notes: dict[tuple[str, str, str, str], str] = {}
    try:
        wb = openpyxl.load_workbook(EXPORT_PATH, data_only=True)
        if "Daily Food Log" not in wb.sheetnames:
            return {}
        ws = wb["Daily Food Log"]
        header_row = None
        for row_idx in range(1, min(25, ws.max_row + 1)):
            if ws.cell(row_idx, 1).value == "Date" and ws.cell(row_idx, 3).value == "Member":
                header_row = row_idx
                break
        if not header_row:
            return {}
        headers = [ws.cell(header_row, c).value for c in range(1, ws.max_column + 1)]
        if "Manual Notes" not in headers:
            return {}
        manual_col = headers.index("Manual Notes") + 1
        for r in range(header_row + 1, ws.max_row + 1):
            date_val = str(ws.cell(r, 1).value or "").strip()
            member_val = str(ws.cell(r, 3).value or "").strip()
            slot_val = str(ws.cell(r, 4).value or "").strip()
            actual_val = str(ws.cell(r, 6).value or "").strip()
            manual_val = str(ws.cell(r, manual_col).value or "").strip()
            if date_val and manual_val:
                notes[(date_val, member_val, slot_val, actual_val)] = manual_val
    except Exception:
        return {}
    return notes


def parse_markdown_table(lines: list[str], start_idx: int) -> tuple[list[str], list[list[str]]]:
    """Parse a GitHub-flavored markdown table starting at start_idx."""
    headers = [c.strip() for c in lines[start_idx].strip().strip("|").split("|")]
    rows: list[list[str]] = []
    idx = start_idx + 2  # skip separator row
    while idx < len(lines):
        line = lines[idx].strip()
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < len(headers):
            cells.extend([""] * (len(headers) - len(cells)))
        rows.append(cells[: len(headers)])
        idx += 1
    return headers, rows


def load_latest_plan() -> dict[str, Any]:
    """Load latest plans/YYYY-MM-DD.md (English table, summary, and verified links)."""
    plan_files = sorted(PLANS_DIR.glob("20*.md"))
    if not plan_files:
        return {"date": "N/A", "summary": [], "rows": [], "links": []}
    latest = plan_files[-1]
    text = latest.read_text(encoding="utf-8")
    lines = text.splitlines()

    summary: list[str] = []
    plan_headers: list[str] = []
    plan_rows: list[list[str]] = []
    links: list[tuple[str, str]] = []

    in_summary = False
    in_links = False
    for idx, raw in enumerate(lines):
        stripped = raw.strip()
        if stripped.startswith("## "):
            in_summary = stripped.startswith("## Daily Macro")
            in_links = stripped.startswith("## Verified Recipe")
            if stripped.startswith("## हिन्दी"):
                break
            continue

        if in_summary and stripped.startswith("- "):
            summary.append(re.sub(r"\*\*|`", "", stripped[2:]))
        if stripped.startswith("| Window |") and not plan_rows:
            plan_headers, plan_rows = parse_markdown_table(lines, idx)
        if in_links and stripped.startswith("- "):
            m = re.search(r"\*\*([^*]+)\*\*\s*\[([^\]]+)\]\(([^)]+)\)", stripped)
            if m:
                links.append((f"{m.group(1).rstrip(':')} — {m.group(2)}", m.group(3)))

    return {
        "date": latest.stem,
        "summary": summary,
        "headers": plan_headers,
        "rows": plan_rows,
        "links": links,
    }


def load_profile_members() -> list[dict[str, Any]]:
    """Parse member target rows from data/family_profile.md."""
    if not PROFILE_PATH.exists():
        return []
    lines = PROFILE_PATH.read_text(encoding="utf-8").splitlines()
    for idx, line in enumerate(lines):
        if line.strip().startswith("| Member |"):
            _, rows = parse_markdown_table(lines, idx)
            members = []
            for r in rows:
                name_raw = r[0].strip()
                short_name = name_raw
                members.append(
                    {
                        "display_name": name_raw,
                        "log_name": short_name,
                        "age_sex": r[1],
                        "stats": r[2],
                        "activity": r[3],
                        "goals": r[4],
                        "kcal_target": r[5],
                        "kcal_mid": _midpoint_from_range(r[5]),
                        "protein_target": r[6],
                        "protein_mid": _midpoint_from_range(r[6]),
                        "tea_cap": r[7],
                    }
                )
            return members
    return []


def load_inventory() -> tuple[str, str, list[dict[str, Any]], str]:
    """Load stock data and optional budget/location metadata from data/inventory.json."""
    if not INVENTORY_PATH.exists():
        return ("N/A", "", [], "")
    payload = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    meta_parts: list[str] = []
    if payload.get("location"):
        meta_parts.append(str(payload["location"]))
    budget_val = payload.get("monthly_inventory_budget_inr") or payload.get("monthly_inventory_budget")
    if budget_val:
        currency = payload.get("currency", "₹")
        meta_parts.append(f"Monthly Budget: {currency}{budget_val:,}" if isinstance(budget_val, (int, float)) else f"Monthly Budget: {budget_val}")
    return (
        payload.get("last_updated", "N/A"),
        payload.get("weekly_fruit_budget_note", ""),
        payload.get("items", []),
        " | ".join(meta_parts),
    )


def load_food_log() -> tuple[list[str], list[dict[str, str]]]:
    """Read append-only ledger from logs/food_log.csv."""
    if not FOOD_LOG_PATH.exists():
        return ([], [])
    with FOOD_LOG_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return (list(reader.fieldnames or []), list(reader))


def style_cell(
    cell: openpyxl.cell.Cell,
    *,
    font: Font | None = None,
    fill: PatternFill | None = None,
    align: Alignment | None = None,
    border: Border | None = GRID_BORDER,
) -> None:
    """Apply consistent formatting to a worksheet cell."""
    if font:
        cell.font = font
    if fill:
        cell.fill = fill
    if align:
        cell.alignment = align
    if border:
        cell.border = border


def build_meal_plan_sheet(wb: openpyxl.Workbook, plan: dict[str, Any]) -> None:
    """Populate Sheet 1: Meal Plan."""
    ws = wb.active
    ws.title = "Meal Plan"
    ws.views.sheetView[0].showGridLines = True

    ws.merge_cells("A1:E1")
    ws["A1"] = f"Co-Designed Family Meal Plan — {plan['date']}"
    style_cell(
        ws["A1"],
        font=Font(name=FONT_NAME, size=15, bold=True, color="FFFFFF"),
        fill=HEADER_FILL,
        align=Alignment(horizontal="left", vertical="center", indent=1),
        border=None,
    )
    ws.row_dimensions[1].height = 32

    row_idx = 3
    ws.merge_cells(f"A{row_idx}:E{row_idx}")
    ws.cell(row_idx, 1, "Daily Targets & Active Household Notes").font = Font(
        name=FONT_NAME, size=11, bold=True, color="1F4E5F"
    )
    ws.cell(row_idx, 1).fill = SUBHEADER_FILL
    row_idx += 1

    for bullet in plan["summary"]:
        ws.merge_cells(f"A{row_idx}:E{row_idx}")
        c = ws.cell(row_idx, 1, f"• {bullet}")
        style_cell(
            c,
            font=Font(name=FONT_NAME, size=10, color="1E293B"),
            fill=NOTE_FILL,
            align=Alignment(horizontal="left", vertical="center", wrap_text=True),
        )
        ws.row_dimensions[row_idx].height = 22
        row_idx += 1

    row_idx += 1
    plan_headers = plan.get("headers") or []
    portions_header = plan_headers[3] if len(plan_headers) >= 4 else "Family Portions"
    headers = [
        "Eating Window",
        "Prep Timeline (What to do when)",
        "Planned Dish",
        portions_header,
        "Nutritional Rationale",
    ]
    for col_idx, h in enumerate(headers, start=1):
        c = ws.cell(row_idx, col_idx, h)
        style_cell(
            c,
            font=Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF"),
            fill=HEADER_FILL,
            align=Alignment(horizontal="center", vertical="center", wrap_text=True),
        )
    ws.row_dimensions[row_idx].height = 28
    header_row = row_idx
    row_idx += 1

    clean = lambda s: re.sub(r"\*\*|\*", "", s)
    for idx, p_row in enumerate(plan["rows"]):
        fill = ALT_ROW_FILL if idx % 2 == 1 else PatternFill(fill_type=None)
        for col_idx, val in enumerate(p_row[:5], start=1):
            c = ws.cell(row_idx, col_idx, clean(val))
            style_cell(
                c,
                font=Font(name=FONT_NAME, size=10, bold=(col_idx == 1), color="0F172A"),
                fill=fill,
                align=Alignment(horizontal="left", vertical="top", wrap_text=True),
            )
        ws.row_dimensions[row_idx].height = 68
        row_idx += 1

    row_idx += 1
    ws.merge_cells(f"A{row_idx}:E{row_idx}")
    c = ws.cell(row_idx, 1, "Verified Recipe Links (Click to Open)")
    style_cell(
        c,
        font=Font(name=FONT_NAME, size=11, bold=True, color="1F4E5F"),
        fill=SUBHEADER_FILL,
        align=Alignment(horizontal="left", vertical="center"),
    )
    row_idx += 1

    for label, url in plan["links"]:
        ws.cell(row_idx, 1, label).font = Font(name=FONT_NAME, size=10, bold=True)
        ws.merge_cells(f"B{row_idx}:E{row_idx}")
        link_cell = ws.cell(row_idx, 2, url)
        link_cell.hyperlink = url
        link_cell.font = Font(name=FONT_NAME, size=10, color="0369A1", underline="single")
        ws.row_dimensions[row_idx].height = 20
        row_idx += 1

    ws.freeze_panes = f"A{header_row + 1}"
    widths = [20, 38, 28, 40, 44]
    for col_idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = w


def build_food_log_sheet(
    wb: openpyxl.Workbook,
    csv_headers: list[str],
    rows: list[dict[str, str]],
    manual_notes: dict[tuple[str, str, str, str], str],
    profile_members: list[dict[str, Any]],
) -> tuple[int, int]:
    """Populate Sheet 2: Daily Food Log with live KPIs, dropdowns & conditional formatting."""
    ws = wb.create_sheet("Daily Food Log")
    ws.views.sheetView[0].showGridLines = True

    latest_date = max((r.get("Date", "") for r in rows), default=date.today().isoformat())

    ws.merge_cells("A1:M1")
    ws["A1"] = "Family Food Log & Live Nutrition KPIs"
    style_cell(
        ws["A1"],
        font=Font(name=FONT_NAME, size=15, bold=True, color="FFFFFF"),
        fill=HEADER_FILL,
        align=Alignment(horizontal="left", vertical="center", indent=1),
        border=None,
    )
    ws.row_dimensions[1].height = 32

    ws.merge_cells("A2:M2")
    ws["A2"] = (
        f"Active Audit Date: {latest_date}  |  Note: Est. kcal & Est. Protein g show conservative "
        "numeric midpoints for logged items only (excluding 'Planned' rows). Check Notes/Rationale for realistic ranges & pending items."
    )
    style_cell(
        ws["A2"],
        font=Font(name=FONT_NAME, size=9.5, italic=True, color="78350F"),
        fill=NOTE_FILL,
        align=Alignment(horizontal="left", vertical="center", wrap_text=True),
    )
    ws.row_dimensions[2].height = 24

    kpi_headers = [
        "Member",
        "Audit Date",
        "Logged Est. kcal",
        "Logged Est. Protein (g)",
        "Tea Cups Today",
        "Logged Entries",
        "Pending / Planned Rows",
    ]
    kpi_header_row = 4
    for col_idx, title in enumerate(kpi_headers, start=1):
        c = ws.cell(kpi_header_row, col_idx, title)
        style_cell(
            c,
            font=Font(name=FONT_NAME, size=10, bold=True, color="1F4E5F"),
            fill=SUBHEADER_FILL,
            align=Alignment(horizontal="center", vertical="center", wrap_text=True),
        )
    ws.row_dimensions[kpi_header_row].height = 24

    members = [m["log_name"] for m in profile_members if m.get("log_name")]
    if not members:
        seen: list[str] = []
        for r in rows:
            m_name = (r.get("Member") or "").strip()
            if m_name and m_name not in seen:
                seen.append(m_name)
        members = seen or ["Member 1"]

    table_header_row = max(11, kpi_header_row + len(members) + 3)
    data_start_row = table_header_row + 1
    data_end_row = max(data_start_row + len(rows) - 1, data_start_row)
    formula_end_row = max(data_end_row + 200, 500)

    for idx, member in enumerate(members):
        r = kpi_header_row + 1 + idx
        ws.cell(r, 1, member)
        ws.cell(r, 2, latest_date)
        ws.cell(
            r, 3,
            f'=SUMIFS($I${data_start_row}:$I${formula_end_row},$A${data_start_row}:$A${formula_end_row},B{r},$C${data_start_row}:$C${formula_end_row},A{r})',
        )
        ws.cell(
            r, 4,
            f'=SUMIFS($J${data_start_row}:$J${formula_end_row},$A${data_start_row}:$A${formula_end_row},B{r},$C${data_start_row}:$C${formula_end_row},A{r})',
        )
        ws.cell(
            r, 5,
            f'=SUMIFS($G${data_start_row}:$G${formula_end_row},$A${data_start_row}:$A${formula_end_row},B{r},$C${data_start_row}:$C${formula_end_row},A{r})',
        )
        ws.cell(
            r, 6,
            f'=COUNTIFS($A${data_start_row}:$A${formula_end_row},B{r},$C${data_start_row}:$C${formula_end_row},A{r})',
        )
        ws.cell(
            r, 7,
            f'=COUNTIFS($A${data_start_row}:$A${formula_end_row},B{r},$C${data_start_row}:$C${formula_end_row},A{r},$K${data_start_row}:$K${formula_end_row},"Pending Confirmation")'
            f'+COUNTIFS($A${data_start_row}:$A${formula_end_row},B{r},$C${data_start_row}:$C${formula_end_row},A{r},$K${data_start_row}:$K${formula_end_row},"Planned")',
        )
        for col_idx in range(1, 8):
            c = ws.cell(r, col_idx)
            style_cell(
                c,
                font=Font(name=FONT_NAME, size=10, bold=(col_idx == 1)),
                fill=KPI_BG_FILL,
                align=Alignment(
                    horizontal="left" if col_idx == 1 else "center",
                    vertical="center",
                ),
            )
            if col_idx in (3, 4, 5, 6, 7):
                c.number_format = "#,##0"

    total_row = kpi_header_row + 1 + len(members)
    ws.cell(total_row, 1, "Family Total / Active Ledger")
    ws.cell(total_row, 2, f'=COUNTA(A{data_start_row}:A{formula_end_row})&" total log rows"')
    ws.cell(total_row, 3, f"=SUM(C{kpi_header_row+1}:C{total_row-1})")
    ws.cell(total_row, 4, f"=SUM(D{kpi_header_row+1}:D{total_row-1})")
    ws.cell(total_row, 5, f"=SUM(E{kpi_header_row+1}:E{total_row-1})")
    ws.cell(total_row, 6, f"=SUM(F{kpi_header_row+1}:F{total_row-1})")
    ws.cell(total_row, 7, f"=SUM(G{kpi_header_row+1}:G{total_row-1})")
    for col_idx in range(1, 8):
        c = ws.cell(total_row, col_idx)
        style_cell(
            c,
            font=Font(name=FONT_NAME, size=10, bold=True, color="0F172A"),
            fill=TOTAL_FILL,
            align=Alignment(horizontal="left" if col_idx == 1 else "center", vertical="center"),
        )
        if col_idx in (3, 4, 5, 6, 7):
            c.number_format = "#,##0"

    full_headers = csv_headers + ["Manual Notes"]
    for col_idx, h in enumerate(full_headers, start=1):
        c = ws.cell(table_header_row, col_idx, h)
        style_cell(
            c,
            font=Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF"),
            fill=HEADER_FILL,
            align=Alignment(horizontal="center", vertical="center", wrap_text=True),
        )
    ws.row_dimensions[table_header_row].height = 28

    for idx, row_dict in enumerate(rows):
        r = data_start_row + idx
        key = (
            row_dict.get("Date", "").strip(),
            row_dict.get("Member", "").strip(),
            row_dict.get("Meal Slot", "").strip(),
            row_dict.get("Actual Food & Portion", "").strip(),
        )
        values: list[Any] = [row_dict.get(h, "") for h in csv_headers] + [manual_notes.get(key, "")]
        base_fill = ALT_ROW_FILL if idx % 2 == 1 else PatternFill(fill_type=None)
        for col_idx, raw_val in enumerate(values, start=1):
            val: Any = raw_val
            if col_idx in (7, 9, 10):
                num = _to_number(str(raw_val))
                val = num if num is not None else ""
            c = ws.cell(r, col_idx, val)
            cell_fill = base_fill
            if col_idx == 11 and str(val) in STATUS_FILLS:
                cell_fill = STATUS_FILLS[str(val)]
            style_cell(
                c,
                font=Font(name=FONT_NAME, size=10, bold=(col_idx == 11)),
                fill=cell_fill,
                align=Alignment(
                    horizontal="center" if col_idx in (1, 2, 7, 9, 10, 11) else "left",
                    vertical="top",
                    wrap_text=True,
                ),
            )
            if col_idx in (7, 9, 10) and isinstance(val, (int, float)):
                c.number_format = "#,##0"
        ws.row_dimensions[r].height = 42

    dv_member = DataValidation(
        type="list",
        formula1='"' + ",".join(members) + '"',
        allow_blank=True,
    )
    dv_slot = DataValidation(
        type="list",
        formula1='"Breakfast / School Box,Breakfast,Pre-Lunch,Lunch (incl. Pre-Lunch),Afternoon Fruit,Evening Snack,Daily Tea,Dinner (Planned / Chosen),Dinner"',
        allow_blank=True,
    )
    dv_status = DataValidation(
        type="list",
        formula1='"Followed,Modified,Pending Confirmation,Planned,Skipped,Extra/Unplanned"',
        allow_blank=True,
    )
    ws.add_data_validation(dv_member)
    ws.add_data_validation(dv_slot)
    ws.add_data_validation(dv_status)
    dv_member.add(f"C{data_start_row}:C{formula_end_row}")
    dv_slot.add(f"D{data_start_row}:D{formula_end_row}")
    dv_status.add(f"K{data_start_row}:K{formula_end_row}")

    status_range = f"K{data_start_row}:K{formula_end_row}"
    for status_label, fill in STATUS_FILLS.items():
        if status_label in ("in_stock", "low", "to_buy"):
            continue
        ws.conditional_formatting.add(
            status_range,
            CellIsRule(operator="equal", formula=[f'"{status_label}"'], fill=fill),
        )

    ws.auto_filter.ref = f"A{table_header_row}:M{data_end_row}"
    ws.freeze_panes = f"A{data_start_row}"

    widths = [12, 11, 18, 22, 34, 34, 10, 26, 11, 13, 21, 46, 26]
    for col_idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = w

    return data_start_row, data_end_row


def build_profile_and_stock_sheet(
    wb: openpyxl.Workbook,
    members: list[dict[str, Any]],
    inv_updated: str,
    fruit_note: str,
    items: list[dict[str, Any]],
    inv_meta: str = "",
) -> None:
    """Populate Sheet 3: Family Profile & Stock with target vs logged BarCharts."""
    ws = wb.create_sheet("Family Profile & Stock")
    ws.views.sheetView[0].showGridLines = True

    ws.merge_cells("A1:J1")
    ws["A1"] = "Family Nutrition Targets & Kitchen Inventory"
    style_cell(
        ws["A1"],
        font=Font(name=FONT_NAME, size=15, bold=True, color="FFFFFF"),
        fill=HEADER_FILL,
        align=Alignment(horizontal="left", vertical="center", indent=1),
        border=None,
    )
    ws.row_dimensions[1].height = 32

    profile_headers = [
        "Member",
        "Age / Sex",
        "Height / Weight",
        "Activity",
        "Target kcal",
        "Target kcal (Mid)",
        "Logged kcal",
        "Target Protein (g)",
        "Target Protein (Mid)",
        "Logged Protein (g)",
    ]
    p_header_row = 3
    for col_idx, h in enumerate(profile_headers, start=1):
        c = ws.cell(p_header_row, col_idx, h)
        style_cell(
            c,
            font=Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF"),
            fill=HEADER_FILL,
            align=Alignment(horizontal="center", vertical="center", wrap_text=True),
        )
    ws.row_dimensions[p_header_row].height = 28

    for idx, m in enumerate(members):
        r = p_header_row + 1 + idx
        kpi_row = 5 + idx
        vals = [
            m["log_name"],
            m["age_sex"],
            m["stats"],
            m["activity"],
            m["kcal_target"],
            m["kcal_mid"] if m["kcal_mid"] is not None else "",
            f"='Daily Food Log'!C{kpi_row}",
            m["protein_target"],
            m["protein_mid"] if m["protein_mid"] is not None else "",
            f"='Daily Food Log'!D{kpi_row}",
        ]
        for col_idx, v in enumerate(vals, start=1):
            c = ws.cell(r, col_idx, v)
            style_cell(
                c,
                font=Font(name=FONT_NAME, size=10, bold=(col_idx == 1)),
                fill=ALT_ROW_FILL if idx % 2 == 1 else PatternFill(fill_type=None),
                align=Alignment(
                    horizontal="center" if col_idx in (2, 5, 6, 7, 8, 9, 10) else "left",
                    vertical="center",
                    wrap_text=True,
                ),
            )
            if col_idx in (6, 7, 9, 10):
                c.number_format = "#,##0"
        ws.row_dimensions[r].height = 28

    targeted_rows = [
        p_header_row + 1 + idx
        for idx, m in enumerate(members)
        if m.get("kcal_mid") is not None
    ]
    chart_anchor_row = p_header_row + len(members) + 2
    if targeted_rows:
        chart_min_row = targeted_rows[0]
        chart_max_row = targeted_rows[-1]
        kcal_chart = BarChart()
        kcal_chart.type = "col"
        kcal_chart.style = 10
        kcal_chart.title = "Energy: Target Midpoint vs Logged (kcal)"
        kcal_chart.y_axis.title = "kcal"
        kcal_data = Reference(ws, min_col=6, max_col=7, min_row=p_header_row, max_row=chart_max_row)
        kcal_cats = Reference(ws, min_col=1, min_row=chart_min_row, max_row=chart_max_row)
        kcal_chart.add_data(kcal_data, titles_from_data=True)
        kcal_chart.set_categories(kcal_cats)
        kcal_chart.height = 7.5
        kcal_chart.width = 12.5
        ws.add_chart(kcal_chart, f"A{chart_anchor_row}")

        prot_chart = BarChart()
        prot_chart.type = "col"
        prot_chart.style = 11
        prot_chart.title = "Protein: Target Midpoint vs Logged (g)"
        prot_chart.y_axis.title = "grams"
        prot_data = Reference(ws, min_col=9, max_col=10, min_row=p_header_row, max_row=chart_max_row)
        prot_chart.add_data(prot_data, titles_from_data=True)
        prot_chart.set_categories(kcal_cats)
        prot_chart.height = 7.5
        prot_chart.width = 12.5
        ws.add_chart(prot_chart, f"F{chart_anchor_row}")

    inv_title_row = chart_anchor_row + (15 if targeted_rows else 0)
    ws.merge_cells(f"A{inv_title_row}:F{inv_title_row}")
    meta_suffix = f" | {inv_meta}" if inv_meta else ""
    note_suffix = f" — {fruit_note}" if fruit_note else ""
    ws.cell(
        inv_title_row,
        1,
        f"Rolling Kitchen & Fruit Inventory (Last Updated: {inv_updated}{meta_suffix}){note_suffix}",
    )
    style_cell(
        ws.cell(inv_title_row, 1),
        font=Font(name=FONT_NAME, size=10.5, bold=True, color="1F4E5F"),
        fill=SUBHEADER_FILL,
        align=Alignment(horizontal="left", vertical="center", wrap_text=True),
    )
    ws.row_dimensions[inv_title_row].height = 24

    inv_header_row = inv_title_row + 1
    inv_headers = ["Item", "Category", "Quantity / Status Detail", "Stock Status", "Last Updated", "Notes"]
    for col_idx, h in enumerate(inv_headers, start=1):
        c = ws.cell(inv_header_row, col_idx, h)
        style_cell(
            c,
            font=Font(name=FONT_NAME, size=10, bold=True, color="FFFFFF"),
            fill=HEADER_FILL,
            align=Alignment(horizontal="center", vertical="center"),
        )
    ws.row_dimensions[inv_header_row].height = 24

    for idx, item in enumerate(items):
        r = inv_header_row + 1 + idx
        status = item.get("status", "")
        vals = [
            item.get("name", ""),
            item.get("category", ""),
            item.get("quantity", ""),
            status,
            item.get("last_updated", ""),
            item.get("notes", ""),
        ]
        for col_idx, v in enumerate(vals, start=1):
            fill = STATUS_FILLS.get(status) if col_idx == 4 else (
                ALT_ROW_FILL if idx % 2 == 1 else PatternFill(fill_type=None)
            )
            c = ws.cell(r, col_idx, v)
            style_cell(
                c,
                font=Font(name=FONT_NAME, size=10, bold=(col_idx in (1, 4))),
                fill=fill,
                align=Alignment(
                    horizontal="center" if col_idx in (2, 4, 5) else "left",
                    vertical="center",
                    wrap_text=True,
                ),
            )
        ws.row_dimensions[r].height = 24

    inv_end_row = inv_header_row + max(len(items), 1)
    for st_val in ("in_stock", "low", "to_buy"):
        ws.conditional_formatting.add(
            f"D{inv_header_row + 1}:D{inv_end_row}",
            CellIsRule(operator="equal", formula=[f'"{st_val}"'], fill=STATUS_FILLS[st_val]),
        )

    widths = [26, 16, 28, 22, 14, 24, 13, 18, 18, 16]
    for col_idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = w


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate/update Family_Meal_Plan_and_Food_Log.xlsx.")
    parser.add_argument("--data-dir", help="Optional override for household data directory.")
    args = parser.parse_args()

    configure_data_root(resolve_data_dir(args.data_dir))
    EXPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    manual_notes = load_existing_manual_notes()
    plan = load_latest_plan()
    members = load_profile_members()
    inv_updated, fruit_note, items, inv_meta = load_inventory()
    csv_headers, log_rows = load_food_log()

    wb = openpyxl.Workbook()
    build_meal_plan_sheet(wb, plan)
    build_food_log_sheet(wb, csv_headers, log_rows, manual_notes, members)
    build_profile_and_stock_sheet(wb, members, inv_updated, fruit_note, items, inv_meta)

    wb.save(EXPORT_PATH)
    print(f"Updated workbook: {EXPORT_PATH}")


if __name__ == "__main__":
    main()
