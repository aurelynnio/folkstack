# Playbook PB-03: Puzzle Prototype

**Tier:** T2 (Deep).
**Triggered Principles:** `01-core-is-frozen`, `06-translation-safe-puzzles`, `09-guard-the-context`.

## Checklist
- [ ] 1. **Role Hat:** `roles/puzzle-architect.md` — State the mechanic hypothesis, tactile mouse-only feel, and win/reset rules in `<= 8` bullets.
- [ ] 2. **Role Hat:** `roles/godot-engineer.md` — Build a disposable `IMiniGame` scene inside `game/prototypes/<name>/` (zero edits to `game/core/` or chapter rooms).
- [ ] 3. **[GATE]:** Run `uv run <skill_dir>/scripts/check.py core-guard <project_root>` and verify playable in Godot 4.
- [ ] 4. **[HUMAN_GATE]:** Human tests tactile feel and decides: Keep (promote to `PB-02`) or Discard (delete `game/prototypes/<name>/`). Cite opened principles.
