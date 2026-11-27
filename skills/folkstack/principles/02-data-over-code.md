# 02: Data Over Code

**Trigger:** Defining chapter state, flags, items, or schemas.

- Model rooms (`rm_*`), items (`it_*`), flags (`fl_*`), puzzles (`pz_*`), and steps (`step_*`) in JSON (`chapter_bible.json`, `puzzle_graph.json`, `scene_manifest.json`) before writing GDScript.
- Use explicit `requires_items`, `requires_flags`, `consumes_items`, `grants_items`, and `grants_flags` transitions instead of ad-hoc booleans scattered in scene scripts.
- Validate every data file against `references/schemas.json` via `scripts/check.py`.
