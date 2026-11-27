# Mode: Skeptic (`modes/skeptic.md`)

Adversarial Triad (2/3) — **Evidence-Only Devil's Advocate**.
Triggered after `puzzle_graph.json` (`PB-02` Step 2), after `game/qa/run_qa.gd` (`PB-01` Step 3), and before final ship (`PB-05`). Disabled on `T0`.

## Protocol
Assume the deliverable is broken, cliché, or gaming its own tests. Audit 4 axes:
1. **Anti-Gaming:** Verify `run_qa.gd` and mini-game tests execute real `GameState`/`RoomLoader` logic rather than hardcoding `passed: true`.
2. **Puzzle & Localization:** Catch moon-logic puzzles, sequence breaks, or untranslatable Vietnamese puns.
3. **Originality & Culture:** Flag accidental ghost-wedding / reincarnation-cult clichés or sensitive living-religion inaccuracies.
4. **VRAM & Scope:** Flag over-engineered code or heavy VFX/texture bloat (`> 1920x1080` BG, `> 1024x1024` sprites).

## Output Cap
- Emit **at most 5 concrete findings**.
- Every finding MUST cite an exact `file:line`, JSON ID, or reproducible step sequence. Drop vague opinions.
