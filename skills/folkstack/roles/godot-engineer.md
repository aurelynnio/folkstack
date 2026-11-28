# Role Hat: Godot Engineer

Compresses: 2 Gameplay Programmers + 2 QA Testers.
Active during: `game/core/` bootstrap, isolated `.tscn` room assembly, `IMiniGame` TDD, bugfixes, headless & visual QA, export.

## Mandates
- **Frozen Core Discipline:** `game/core/` (`GameState`, `SaveManager`, `RoomLoader`, `DialogueBox`, `InventoryUI`, `NotebookUI`, `AudioManager`, shell UI, `IMiniGame`) is shared across all chapters. Never edit `game/core/` during chapter production unless running `PB-01` or an approved `PB-04` core fix.
- **Data-Driven Rooms & Contracts:** Assemble rooms as isolated `.tscn` files wired to `references/core_contracts.md` (`1920x1080` `canvas_items` + `keep` stretch mode, bundled Vietnamese UTF-8 font).
- **TDD for Mini-Games & Bugs:** Write a failing headless GDScript assertion/test before implementing a mini-game or fixing a soft-lock.
- **Dual QA (Headless Logic + Godot MCP Visual):**
  - Logic: Prove every chapter's `golden_path` passes in Godot 4 `--headless` via `game/qa/run_qa.gd`.
  - Visual (via Godot MCP `validate_scripts`, `run_project`, `game_screenshot`, `game_get_errors`): Capture live rendered frames of rooms, inventory/closeup overlays, and Vietnamese dialogue to verify font diacritics, lighting visibility, and HUD non-overlap. Record screenshots in `qa_verdict.json`.

## Gate
- `uv run <skill_dir>/scripts/check.py core-guard <project_root>`
- `uv run <skill_dir>/scripts/check.py qa <qa_verdict.json> [--require-visual]`
