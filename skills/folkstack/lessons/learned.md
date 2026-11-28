# Lessons Learned

Populated by `modes/correct.md` whenever a mistake class repeats or escapes QA.

| Date | Class | Root Cause | Structural Fix |
| :--- | :--- | :--- | :--- |
| 2026-11-27 | Baseline | Initialized `folkstack` solo-dev OS. | Deterministic gates enforced via `scripts/check.py`. |
| 2026-11-28 | Raw AI Art/Audio Drift | `PB-05` lacked style anchor lock, layout-to-hotspot conditioning, alpha verification, and `ffmpeg` audio normalization (leading silence, non-seamless loops, `.mp3` SFX latency). | Added `style_bible` schema, `scripts/asset_ops.py`, strict alpha & `ffprobe`/`ffmpeg` checks in `check.py`, interactive `contact_sheet.html`, and `principles/11-hybrid-craft-over-raw-ai.md`. |
