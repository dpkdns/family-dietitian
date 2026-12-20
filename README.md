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

2. **Initialize your private household files (asks where to keep data, default `~/.family-diet`):**
   ```bash
   python3 scripts/init_family.py
   ```
   This prompts for your preferred data folder (pressing Enter uses `~/.family-diet`, or pass `--data-dir <path>`), saves it to `~/.family-diet/config.json`, creates `data/`, `plans/`, `logs/`, and `exports/` inside it, and copies starter files from `templates/` without overwriting existing data. *(You can also override it temporarily with `FAMILY_DIET_DATA_DIR` or `--data-dir`.)*

3. **Configure your household interactively:**
   Open the repo in your AI coding assistant and start with:
   ```text
   Setup: We are a family of 4 in <your city>, vegetarian, <monthly budget> grocery budget...
   ```

---

## Works With Any AI Tool

`AGENTS.md` and `.agents/skills/recipe-repo-workflow/SKILL.md` are the **single source of truth**. Thin cross-platform pointer files (no fragile symlinks, so Windows checkouts work too) route other assistants straight to them:

| Tool | Entry Point Read Automatically |
| --- | --- |
| **OpenAI Codex, Cursor, Windsurf, Cline, Antigravity, OpenCode, Zed, Amp** | `AGENTS.md` + `.agents/skills/recipe-repo-workflow/SKILL.md` |
| **Claude Code** | `CLAUDE.md` (`@AGENTS.md`) + `.claude/skills/recipe-repo-workflow/SKILL.md` |
| **Gemini CLI** | `GEMINI.md` (`@AGENTS.md`) + `.agents/skills/recipe-repo-workflow/SKILL.md` |
| **GitHub Copilot** | `.github/copilot-instructions.md` (+ `AGENTS.md` / `.agents/skills/`) |
| **Web / chat-only tools (ChatGPT, Claude.ai, Gemini, etc.)** | Attach or paste `AGENTS.md` plus your files from `data/`, `plans/`, and `logs/` |

### Skill Naming (`family-diet:<skill>`)

Skills are namespaced under the **`family-diet`** plugin (via [`.claude-plugin/plugin.json`](.claude-plugin/plugin.json) and [`plugin.json`](plugin.json)), so when loaded as a plugin they are invoked as `family-diet:<skill-name>`:
- **`family-diet:plan-next-day`** — Quick evening check-in → 1 audited next-day draft → `plans/YYYY-MM-DD.md` + seeded `logs/YYYY-MM-DD.md` (export only on confirmation).
- **`family-diet:recipe-repo-workflow`** — Parallel-prep cooking instructions, `Recipe:` feedback logging, and weekday complexity filtering.

Because the Agent Skills spec and Windows filesystems forbid `:` inside folder names and `SKILL.md` `name:` fields, directories and frontmatter stay lowercase kebab-case under `.agents/skills/<skill-name>/SKILL.md` (with matching pointers in `.claude/skills/`).

---

## Folder Map

- `AGENTS.md` — Canonical dietitian rules: 3-step co-design workflow, anti-hallucination protocol, dynamic `data/` grounding, and daily chat commands.
- `plugin.json` & `.claude-plugin/plugin.json` — Plugin manifests declaring the `family-diet` namespace for OpenAI Codex / Agent Plugins and Claude Code.
- `.agents/skills/plan-next-day/SKILL.md` — Canonical Agent Skill (`family-diet:plan-next-day`) for interactive next-day meal planning.
- `.agents/skills/recipe-repo-workflow/SKILL.md` — Canonical Agent Skill (`family-diet:recipe-repo-workflow`) for parallel-prep cooking instructions, `Recipe:` feedback logging, and weekday complexity filtering.
- `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.claude/skills/*/SKILL.md` — Thin cross-tool compatibility pointers referencing `AGENTS.md` and canonical skills (no duplicated rules, no OS-specific symlinks).
- `templates/` — Sanitized starter templates (`family_profile.template.md`, `inventory.template.json`, `recipes.template.json`, `food_log.template.csv`).
- `data/` *(gitignored personal SSOT)* — Your `family_profile.md`, `inventory.json`, and `recipes.json`.
- `plans/` *(gitignored)* — Daily meal plans (`YYYY-MM-DD.md`) with top-of-page **Materials Needed (Quantities)**, English schedule, and optional second-language kitchen sheet.
- `logs/` *(gitignored)* — Daily intake logs (`YYYY-MM-DD.md`) and 12-column structured `food_log.csv`.
- `scripts/config.py` — Shared data-directory resolver (`--data-dir` → `FAMILY_DIET_DATA_DIR` → `~/.family-diet/config.json` → existing `<repo>/data/` fallback → `~/.family-diet`).
- `scripts/init_family.py` — Interactive & idempotent setup script that asks where to store data (default `~/.family-diet`), saves `~/.family-diet/config.json`, and copies `templates/` into `<data_dir>`.
- `scripts/update_excel.py` — Generates `<data_dir>/exports/Family_Meal_Plan_and_Food_Log.xlsx` dynamically from `family_profile.md`, `inventory.json`, `plans/`, and `logs/food_log.csv`.
- `scripts/generate_bilingual_pdf.py` — Renders print-ready / mobile PDFs (`<data_dir>/exports/Meal_Plan_YYYY-MM-DD_EN_HI.pdf`) with Materials Needed on top via headless Chrome/Chromium.
- `exports/` *(inside `<data_dir>`; gitignored if in repo)* — Generated `.xlsx` and `.pdf` kitchen sheets.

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
