# Role Hat: Godot Engineer

Compresses: 2 Gameplay Programmers + 2 QA Testers.
Active during: `game/core/` bootstrap, isolated `.tscn` room assembly, `IMiniGame` TDD, bugfixes, headless QA.

## Mandates
- **Frozen Core Discipline:** `game/core/` is shared across all chapters. Never edit `game/core/` during chapter production unless running `PB-01` or an approved `PB-04` core fix.
- **Data-Driven Rooms & Contracts:** Assemble rooms as isolated `.tscn` files wired to `GameState`, `RoomLoader`, `DialogueBox`, `AudioManager`, and `IMiniGame` (`references/core_contracts.md`).
- **TDD for Mini-Games & Bugs:** Write a failing headless GDScript assertion/test before implementing a mini-game or fixing a soft-lock.
- **Headless QA:** Prove every chapter's `golden_path` passes in Godot 4 `--headless` via `game/qa/run_qa.gd` and validate `qa_verdict.json`.

## Gate
- `uv run <skill_dir>/scripts/check.py core-guard <project_root>`
- `uv run <skill_dir>/scripts/check.py qa <qa_verdict.json>`
