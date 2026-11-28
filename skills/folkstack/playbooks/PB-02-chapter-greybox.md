# Playbook PB-02: Chapter Greybox

**Tier:** T2 (Deep for Steps 1–2; T1 Scoped per room in Step 5).
**Load:** `references/schemas.json` (`chapter_bible`, `puzzle_graph`, `scene_manifest`, `qa_verdict`).
**Triggered Principles:** `02-data-over-code`, `03-dag-before-draw`, `04-greybox-before-art`, `05-original-viet-folklore`, `06-translation-safe-puzzles`, `10-prove-it-in-godot`.

## Checklist
- [ ] 0. **Triad (`modes/questioner.md`):** Interrogate region/era, folklore motif, room count, and lock `<= 5` acceptance criteria.
- [ ] 1. **Role Hat:** `roles/narrative-designer.md` — Author `chapter_bible.json` (original Vietnamese folk-horror, `<= 140`-char lines, continuity threads). **[GATE]:** `check.py bible <chapter_bible.json>`.
- [ ] 2. **Role Hat:** `roles/puzzle-architect.md` — Design `puzzle_graph.json` (translation-safe folk mechanics, `golden_path`, zero deadlocks). **[GATE]:** `check.py dag <puzzle_graph.json>`.
- [ ] 3. **Triad (`modes/skeptic.md`):** Audit `puzzle_graph.json` & `chapter_bible.json` (max 5 findings: moon-logic, sequence breaks, puns, clichés).
- [ ] 4. **Role Hat:** `roles/art-vfx-director.md` — Author `scene_manifest.json` (rooms, hotspots, items, puzzles, UI) + generate Greybox PNGs. **[GATE]:** `check.py greybox <scene_manifest.json>` & `check.py manifest <scene_manifest.json>`.
- [ ] 5. **Role Hat:** `roles/godot-engineer.md` — Assemble isolated `.tscn` rooms (1 room per slice; `modes/handoff.md` between rooms if heavy) + implement `IMiniGame` puzzles via TDD. **[GATE]:** `check.py core-guard <project_root>`.
- [ ] 6. **Role Hat:** `roles/godot-engineer.md` — Run Godot 4 `--headless` `game/qa/run_qa.gd` on `golden_path` + spot-check room/HUD layout via Godot MCP (`validate_scripts`, `game_screenshot`, `game_get_errors`). **[GATE]:** `check.py qa <qa_verdict.json>`.
- [ ] 7. **Triad (`modes/verifier.md`):** Clean-context binary `PASS`/`FAIL` check against locked criteria.
- [ ] 8. **[HUMAN_GATE]:** Human plays Greybox build & signs off. Update `lessons/series-canon.md`, cite opened principles, and run `modes/handoff.md`.
