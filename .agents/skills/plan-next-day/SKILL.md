---
name: plan-next-day
description: >-
  Use when planning or co-designing the next day's household meals (or revising
  tomorrow's draft plan). Checks inventory to prioritise use-first/perishable
  items before spoilage, runs a quick check-in on tiffin/eating out, health or
  allergy adjustments, workout/prep-time crunch, leftovers, cravings, and pending
  stock, audits nutrients realistically, avoids recent main-dish repeats, writes
  plans/YYYY-MM-DD.md, and seeds logs/YYYY-MM-DD.md.
---

# Plan Next Day's Meals (`family-diet:plan-next-day`)

Follow this workflow whenever a user asks to plan tomorrow's meals, co-design the
next day's menu, or revise an upcoming `plans/YYYY-MM-DD.md` draft.

Keep everything data-driven: resolve `<data_dir>` per `AGENTS.md` (default
`~/.family-diet`, saved in `~/.family-diet/config.json`, or existing `<repo>/`
fallback) and read all member names, targets, allergies, dietary rules, eating
windows, location, budget, units, and optional second language from
`data/family_profile.md`, `data/inventory.json`, and `data/recipes.json`.

---

## 1. Pre-Plan Grounding (Read Before Asking)
1. Read `data/family_profile.md` (members, kcal/protein targets, tea caps,
   dietary rules, allergies, eating windows, cooking setup, location, budget,
   preferred units, and optional second-language kitchen sheet).
2. Read `data/inventory.json` (stock statuses `in_stock` / `low` / `to_buy`,
   `last_updated`, `pending confirmation` quantities, fruit rotation, monthly
   budget, plus optional `use_by` / `purchased_on` / `perishability` fields and
   `notes`) and rank items by **spoilage risk / use-first priority** (leftovers,
   open dairy/fresh packs, fresh herbs, leafy greens, ripe fruit, aging produce
   vs sturdy pantry staples).
3. Read `data/recipes.json` (past dishes, `complexity`, `total_time_min`,
   `tiffin_friendly`, allergy flags, and `liked_by`).
4. Read today's (and yesterday's, if present) `plans/YYYY-MM-DD.md` and
   `logs/YYYY-MM-DD.md` so you know:
   - Recent **main dishes / primary proteins / veggies** to avoid repeating
   - Any unconfirmed groceries or open questions carried over from the log

---

## 2. Quick Evening Check-In (Ask First — Single Batched Message)
Before drafting tomorrow's plan, send **one short, scannable check-in** covering
all four categories (skipping anything the user already told you in their message):

1. **Tiffin & Eating Out:** Who needs a school/office lunchbox tomorrow, and is
   anyone skipping a meal or eating out?
2. **Health / Allergy / Sick-Day Mode:** Any active cold, allergy flare, tummy
   sensitivity, or special comfort-food need for any member tomorrow?
3. **Energy Load & Prep-Time Crunch:** Any workout/sport session needing pre/post
   fuel, or a busy morning/evening requiring extra-fast (`<= 20 min`) prep?
4. **Leftovers, Cravings, Spoilage Risk & Pending Stock:**
   - Any cooked leftovers, opened packs, or ripe/aging items that need to be
     used first before spoiling?
   - Any cravings or dishes the household feels like eating?
   - Concise confirmation of only the `low` / `to_buy` / `pending confirmation`
     items in `data/inventory.json` that matter for tomorrow's options.

Wait for the user's reply (or if the user explicitly says "just draft from files",
proceed with unconfirmed items clearly flagged as `pending confirmation`).

---

## 3. Co-Design & Audit (1 Finalisable Draft)
Build **one** coherent, realistic draft for tomorrow applying all checks:
1. **Inventory-First & Anti-Waste Priority (Use Before It Rots):**
   Always try to build meals from current stock in this order before suggesting
   new purchases:
   - **P1 — Use-First (high spoilage risk):** Cooked leftovers, opened dairy or
     fresh packs, fresh herbs/leafy greens, ripe fruit, `low` partial produce,
     and oldest `in_stock` perishables (based on `use_by`, `purchased_on`,
     `last_updated`, `perishability`, or `notes`).
   - **P2 — In-Stock Fresh & Mid-Shelf:** Other fresh vegetables, fruits, and
     refrigerated proteins currently on hand.
   - **P3 — Sturdy Pantry Staples:** Dals, beans, soya, grains/flours, roasted
     snacks, nuts, and seeds — used to bridge protein, fibre, and calorie gaps
     realistically without forcing awkward combinations.
   - **P4 — Minimal New Purchases (`to_buy`):** Add items to buy only where
     current inventory genuinely cannot meet nutrition, allergy/sick-day, or
     tiffin needs, staying within the household's monthly budget.
   - **Practicality & Safety Rule:** Never force spoiled items or compromise
     food safety, allergy rules, or balanced nutrition just to clear old stock.
     When two realistic options both fit nutrition targets, **choose the one
     using higher-priority perishable stock**.
   - **No Back-to-Back Main Repeats:** Avoid repeating today's or yesterday's
     main lunch/dinner dish and primary protein unless using confirmed leftovers
     or explicitly requested. Rotate seasonal vegetables and fruit within budget.
2. **Recipe Filtering — Time, Effort & Likes/Dislikes (`family-diet:recipe-repo-workflow`):**
   - **Prep & cook time:** Match `prep_time_min`, `cook_time_min`,
     `total_time_min`, and `utensils_cleanup` to the day and check-in crunch
     (`simple` or `medium` with `total_time_min <= 30` on Mon–Fri weekdays;
     `<= 20 min` for tight mornings/evenings; reserve `high`-effort dishes for
     weekends or explicit requests). Favour shared/parallel prep where possible.
   - **Likes & dislikes:** Prioritise dishes marked `loved`/`liked`/`okay` in
     `liked_by`, and **avoid dishes marked `disliked` for any household member**
     (unless that member explicitly gets a quick separate alternative).
   - **Tiffin & safety:** Filter `tiffin_friendly: true` for packed boxes,
     respect every allergy/dietary rule in `data/family_profile.md`, and never
     violate hard cooking-setup constraints (e.g., no deep-frying) or
     beverage/caffeine cutoffs.
3. **Macro & Nutrient Audit:**
   - Show realistic **ranges** (not false precision) vs each adult's daily kcal
     and protein targets, plus growth-appropriate portions for children.
   - Verify protein distribution across anchor meals, fibre, iron + vitamin C
     pairing, calcium/probiotics, hydration, pre/post-workout fuel, and gentle
     late-night digestion.
   - Include a brief **Nutritional Rationale** for every meal slot.
4. **Zero Fabrication:** Never invent stock quantities, cooking fats, or recipe
   URLs. Only include verified recipe links (via web search or user-supplied).

Present the draft concisely — **key meals**, **use-first items cleared**
(preventing waste), **macro ranges**, **minimal `to_buy` gap items**, and any
open assumptions — and ask if the user wants edits or is ready to lock it in
(or write the draft directly as status `Draft Pending Confirmation` if requested).

---

## 4. Save Plan & Seed Log (Export Only After Confirmation)
Once finalised (or when saving the draft), write/update:

1. **`plans/YYYY-MM-DD.md`** using these **exact heading prefixes** (required by
   `scripts/update_excel.py` and `scripts/generate_bilingual_pdf.py`):
   - `## Materials Needed for the Day (Total Household Quantities)` — table of
     every ingredient, exact total household qty, where used, and stock status
     (explicitly tag `use-first` for P1 perishable items and `to_buy` for gaps).
   - `## Daily Macro, Tea & Health Summary` — per-member targets, planned
     kcal/protein ranges, tea/beverage caps, allergy/health adjustments, and
     weekday simplicity note.
   - `## Meal Schedule, Portions, Prep Timeline & Nutritional Rationale` — table
     with columns: Window | Prep Block ("What to do when") | Dish | Family
     Portions | Nutritional Rationale.
   - `## Verified Recipe Links` — verified URLs only (omit/mark none if unverified).
   - *Optional second-language kitchen sheet* (if configured/desired in
     `data/family_profile.md`, e.g. natural everyday Hindi):
     - `## आज की ज़रूरी सामग्री (मात्रा सहित)`
     - `## हिन्दी योजना (रोज़मर्रा की सरल हिन्दी में)`
2. **`logs/YYYY-MM-DD.md`** — link to `../plans/YYYY-MM-DD.md` and
   `./food_log.csv`, summarize planned slots and beverage caps, pre-fill every
   member's `Actual Logged Intake` lines as `*(planned — pending confirmation)*`,
   note active health/allergy guidance, and list open confirmations.
3. **Update `data/inventory.json`** only for stock facts the user explicitly
   confirmed during the check-in (`last_updated`, `quantity`, `status`).

### Export Gate
- **Do NOT auto-run** `scripts/update_excel.py` or
  `scripts/generate_bilingual_pdf.py` immediately after drafting.
- End by asking: **"Happy with this plan? Reply `Export` (or confirm) to rebuild
  the Excel workbook and mobile PDF."**
- Run the export scripts only after the user confirms or sends `Export`.
