@AGENTS.md

# Claude Code Compatibility

`AGENTS.md` (imported above) is the single source of truth for all workspace rules and workflows.
Skills live under `.agents/skills/` (canonical) with matching pointers under `.claude/skills/` and plugin registrations in `.claude-plugin/plugin.json`:
- `family-diet:plan-next-day` — planning/co-designing the next day's meals (`.agents/skills/plan-next-day/SKILL.md`).
- `family-diet:recipe-repo-workflow` — cooking instructions, post-meal dish feedback, and `data/recipes.json` updates (`.agents/skills/recipe-repo-workflow/SKILL.md`).
