# 10: Prove It In Godot

**Trigger:** Claiming a fix, room, mini-game, or chapter is done.

- Never report completion from code inspection alone or let the builder self-certify major deliverables.
- Run `scripts/check.py` at every `[GATE]` and execute `game/qa/run_qa.gd` via Godot 4 `--headless` + `check.py qa`.
- Pass `modes/verifier.md` before opening `[HUMAN_GATE]`.
