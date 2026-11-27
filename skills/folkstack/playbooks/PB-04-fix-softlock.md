# Playbook PB-04: Fix Soft-Lock or Bug

**Tier:** T1 (Scoped).
**Triggered Principles:** `01-core-is-frozen`, `10-prove-it-in-godot`.

## Checklist
- [ ] 1. **Role Hat:** `roles/puzzle-architect.md` (if flag/item deadlock) OR `roles/godot-engineer.md` (if runtime/scene bug) — Reproduce the failure with a failing `check.py dag` case or failing headless test in `game/qa/`.
- [ ] 2. Trace root cause in `puzzle_graph.json`, `.tscn` signals, or chapter script (do not modify `game/core/` unless explicitly approved).
- [ ] 3. Apply minimal root-cause fix.
- [ ] 4. **[GATE]:** Re-run `check.py dag` / `check.py core-guard` / Godot `--headless` `run_qa.gd` + `check.py qa` and prove green.
- [ ] 5. **Triad (`modes/verifier.md`):** Binary `PASS`/`FAIL` check on reproduction test + regression suite.
- [ ] 6. If the bug escaped earlier QA, record it via `modes/correct.md` in `lessons/learned.md`. Cite opened principles.
