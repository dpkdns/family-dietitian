# Local Family Dietitian & Co-Designed Meal System

An open-source, file-based AI dietitian and household meal co-design workspace where local Markdown, JSON, and CSV files act as the **single source of truth (SSOT)** across sessions — with automated Excel KPI tracking and print-ready (single or bilingual) kitchen PDFs.

---

## Quickstart (For New Families)

1. **Clone & install Python dependency:**
   ```bash
   git clone <your-repo-url>
   cd diet
   pip install -r requirements.txt
   ```
   *(PDF export also uses headless Google Chrome / Chromium — auto-detected on macOS, Linux, and Windows, or set via `CHROME_BIN`.)*

2. **Initialize your private household files:**
   ```bash
   python3 scripts/init_family.py
   ```
   This copies starter files from `templates/` into `data/` and `logs/food_log.csv` (which are gitignored so your personal health and food logs stay private on your machine).

3. **Configure your household interactively:**
   Open the repo in your AI coding assistant and start with:
   ```text
   Setup: We are a family of 4 in <your city>, vegetarian, <monthly budget> grocery budget...
   ```

---

## Folder Map

- `AGENTS.md` — Generic dietitian rules: 3-step co-design workflow, anti-hallucination protocol, dynamic `data/` grounding, and daily chat commands.
- `.agents/skills/recipe-repo-workflow/SKILL.md` — On-demand skill for parallel-prep cooking instructions, `Recipe:` feedback logging, and weekday complexity filtering.
- `templates/` — Sanitized starter templates (`family_profile.template.md`, `inventory.template.json`, `recipes.template.json`, `food_log.template.csv`).
- `data/` *(gitignored personal SSOT)* — Your `family_profile.md`, `inventory.json`, and `recipes.json`.
- `plans/` *(gitignored)* — Daily meal plans (`YYYY-MM-DD.md`) with top-of-page **Materials Needed (Quantities)**, English schedule, and optional second-language kitchen sheet.
- `logs/` *(gitignored)* — Daily intake logs (`YYYY-MM-DD.md`) and 12-column structured `food_log.csv`.
- `scripts/init_family.py` — Idempotent setup script copying `templates/` into `data/` and `logs/`.
- `scripts/update_excel.py` — Generates `exports/Family_Meal_Plan_and_Food_Log.xlsx` dynamically from `data/family_profile.md`, `data/inventory.json`, `plans/`, and `logs/food_log.csv`.
- `scripts/generate_bilingual_pdf.py` — Renders print-ready A4 PDFs (`exports/Meal_Plan_YYYY-MM-DD_EN_HI.pdf`) with Materials Needed on top via headless Chrome/Chromium.
- `exports/` *(gitignored)* — Generated `.xlsx` and `.pdf` kitchen sheets.

---

## Daily Chat Check-In Commands

1. **`Setup: ...`** — Initialize or update your household profile, dietary rules, allergies, location, and monthly budget.
2. **`Log: ...`** — Log meals eaten, mark missing details as `pending confirmation`, audit kcal/protein **ranges** & beverage caps, and prompt for a quick 3-point dish experience check.
3. **`Stock: ...`** — Update `data/inventory.json`, audit nutrient/budget gaps, and co-design the next day's `plans/YYYY-MM-DD.md`.
4. **`Recipe: ...`** — Record prep time, complexity (`simple`/`medium`/`high`), cleanup/shortcuts, and per-member likability in `data/recipes.json`.
5. **`Export`** — Regenerates both `exports/Family_Meal_Plan_and_Food_Log.xlsx` and `exports/Meal_Plan_YYYY-MM-DD_EN_HI.pdf`.

---

## Privacy & Git Safety

`.gitignore` excludes `data/family_profile.md`, `data/inventory.json`, `data/recipes.json`, `plans/*.md`, `logs/*.md`, `logs/*.csv`, and `exports/*` so personal health profiles, allergies, and daily logs are never committed to GitHub.
