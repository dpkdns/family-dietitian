---
name: recipe-repo-workflow
description: >-
  Use when providing cooking instructions for a planned household dish, collecting
  post-meal prep experience feedback, or updating and filtering data/recipes.json
  for weekday simplicity and family likability.
---

# Family Recipe Instructions & Repository Workflow (`family-diet:recipe-repo-workflow`)

Follow this procedure whenever a household member asks for a dish recipe, logs a
home-cooked meal, or sends a `Recipe:` check-in. Resolve all `data/`, `plans/`,
and `logs/` paths under the configured `<data_dir>` per `AGENTS.md` (default
`~/.family-diet`).

## 1. Cooking Instructions Format (Grounded in Household SSOT)
1. **Read SSOT first:** Check `plans/YYYY-MM-DD.md`, `data/inventory.json`,
   `data/family_profile.md` (member names, allergies, dietary rules),
   and `data/recipes.json`.
2. **Ingredients:** List exact metric measures (`g`/`ml`) alongside household measures
   from `data/family_profile.md`, noting inventory fallbacks if an item is `low` or `to_buy`.
3. **Parallel Prep & Mild/Kids-First Sequencing:**
   - Group prep into parallel blocks (e.g., soak dal/grains while boiling protein
     and chopping veggies) to keep weekday active time `<= 25–30 min`.
   - Keep the base pot mild/allergy-safe for children or sensitive members listed in
     `data/family_profile.md`; apply extra chilli, spices, or adult protein boosts
     only to adult portions.
4. **Member Portioning & Ranges:** Show per-member share (matching the member names
   in `data/family_profile.md`) with realistic kcal/protein **ranges** and
   brief nutritional rationale.
5. **Close the Feedback Loop:** End by inviting the 3-point prep & taste check.

## 2. Collecting & Saving `Recipe:` Feedback (`data/recipes.json`)
1. Ask concisely for any missing fields (never fabricate, and do **not** ask for a `frequency` label):
   - Total time (`prep_time_min`, `cook_time_min`, `total_time_min`) & `complexity`
     (`simple` | `medium` | `high`)
   - `utensils_cleanup` & `prep_experience_notes` (pain points or weekday shortcuts)
   - `liked_by` per member from `data/family_profile.md` (`loved` | `liked` | `okay` | `disliked` | `pending confirmation`)
2. Infer/maintain `tiffin_friendly`, allergy-safety flags, and `nutrition_tags` from household rules and ingredients.
3. Update `data/recipes.json` (`last_updated`, `last_cooked`) keeping unstated
   fields as `null` or `"pending confirmation"`.

## 3. Selecting Recipes During Meal Co-Design
Pick dishes dynamically based on **nutritional needs, inventory, prep effort, and household likability** rather than fixed frequency tags:
- **Nutrient & Inventory Fit:** Match protein/fibre/micronutrient gaps and what is in `data/inventory.json` within the household budget.
- **Mon–Fri Weekdays:** Prefer `complexity: "simple"` (or `"medium"` with
  `total_time_min <= 30`) and easy cleanup.
- **Occasional / Weekend Slots:** Reserve `complexity: "high"` dishes for weekends or when explicitly requested.
- **Likability, Tiffin & Allergy Checks:** Prioritise dishes rated `loved`/`liked`/`okay`, filter `tiffin_friendly: true` for packed lunchboxes/school boxes, and respect all allergy flags in `data/family_profile.md`.
