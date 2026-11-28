# Mode: Skeptic (`modes/skeptic.md`)

Adversarial Triad (2/3) — **Evidence-Only Devil's Advocate**.
Triggered after `puzzle_graph.json` (`PB-02` Step 2), after `game/qa/run_qa.gd` (`PB-01` Step 3), and before final ship (`PB-05`). Disabled on `T0`.

## Protocol
Assume the deliverable is broken, cliché, or gaming its own tests. Audit 5 axes:
1. **Anti-Gaming:** Verify `run_qa.gd` and mini-game tests execute real `GameState`/`RoomLoader` logic rather than hardcoding `passed: true`.
2. **Puzzle & Localization:** Catch moon-logic puzzles, sequence breaks, or untranslatable Vietnamese puns.
3. **Originality & Cultural Authenticity:** Flag ghost-wedding/reincarnation clichés, sensitive living-religion inaccuracies, AND **Chinese/Japanese visual or musical bleed** (red Chinese lanterns, Qing eaves, garbled Hanzi, generic East Asian orchestral tropes) in Vietnamese settings.
4. **Art/Audio Craft (`PB-05`):** Flag hotspot-to-art misalignment, visible sprite white-halos or inconsistent room lighting, sluggish/clipping/robotic-loop AI audio, or unnatural narrator-like Vietnamese TTS.
5. **VRAM & Scope:** Flag over-engineered code or heavy VFX/texture bloat (`> 1920x1080` BG, `> 1024x1024` sprites, uncompressed `.wav` ambience).

## Output Cap
- Emit **at most 5 concrete findings**.
- Every finding MUST cite an exact `file:line`, JSON ID, screenshot, or reproducible step sequence. Drop vague opinions.
