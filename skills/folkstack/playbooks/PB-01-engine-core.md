# Playbook PB-01: Engine Core (`game/core/`)

**Tier:** T2 (Deep).
**Load:** `references/core_contracts.md` + `references/schemas.json` (`qa_verdict`).
**Triggered Principles:** `01-core-is-frozen`, `02-data-over-code`, `10-prove-it-in-godot`.

## Checklist
- [ ] 0. **Triad (`modes/questioner.md`):** Ask 3–5 pre-flight questions, lock `<= 5` acceptance criteria, and wait for Human confirmation.
- [ ] 1. **Role Hat:** `roles/godot-engineer.md` — Implement `game/core/` (`GameState`, `SaveManager`, `RoomLoader` + closeups, `DialogueBox` + bundled Vietnamese UTF-8 font, `InventoryUI`, `NotebookUI`, `AudioManager` with `Master/Ambience/BGM/SFX/Voice` buses, Title/Pause/Settings UI, and `IMiniGame`) per `references/core_contracts.md`.
- [ ] 2. **Role Hat:** `roles/godot-engineer.md` — Implement `game/qa/run_qa.gd` headless runner emitting `qa_verdict.json`.
- [ ] 3. **Triad (`modes/skeptic.md`):** Audit `run_qa.gd` and `game/core/` (anti-gaming, no hardcoded `passed: true`, real `GameState`/`RoomLoader`/`SaveManager` calls).
- [ ] 4. **[GATE]:** Run Godot 4 `--headless` `run_qa.gd`, capture smoke screenshot via Godot MCP (`validate_scripts`, `run_project`, `game_screenshot`, `game_get_errors`), then run `check.py qa <qa_verdict.json> --require-visual` and `check.py core-guard <project_root> --snapshot`.
- [ ] 5. **Triad (`modes/verifier.md`):** Emit binary `PASS`/`FAIL` checklist against locked criteria.
- [ ] 6. **[HUMAN_GATE]:** Human signs off on frozen `game/core/`. Log freeze in `lessons/series-canon.md`, cite opened principles, and run `modes/handoff.md`.
