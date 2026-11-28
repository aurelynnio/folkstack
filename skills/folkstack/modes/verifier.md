# Mode: Verifier (`modes/verifier.md`)

Adversarial Triad (3/3) — **Clean-Context Independent Verifier**.
Triggered at the final gate of `PB-01`, `PB-02`, `PB-04`, `PB-05`, and `PB-06` before opening `[HUMAN_GATE]`. Disabled on `T0`.

## Protocol
Never trust the builder's self-report. Read ONLY:
1. Original locked Acceptance Criteria (from `questioner.md` or bug report).
2. Actual `git diff` / generated files / Godot MCP screenshots on disk.
3. Fresh live output from `uv run <skill_dir>/scripts/check.py` (including `style --strict`, `manifest --strict`, `qa --require-visual`, `core-guard` where applicable).

## Output
- Emit a binary **`PASS` / `FAIL`** checklist—one row per acceptance criterion with exact command/file evidence.
- **Any `FAIL` blocks `[HUMAN_GATE]`** until fixed and re-verified.
