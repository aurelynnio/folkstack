# Series Canon & Architecture Log

Multi-part lore continuity, recurring artifacts/motifs, and frozen architectural decisions across chapters and sequels.

| Date | Chapter / Area | Decision / Canon Thread | Notes |
| :--- | :--- | :--- | :--- |
| 2026-11-27 | Core (`PB-01`) | Frozen `game/core/` shared across all chapters via `IMiniGame` & `GameState`. | Enforced by `check.py core-guard`. |
| 2026-11-27 | Visuals | `1920x1080` canvas, `bg <= 1920x1080`, `prop <= 1024x1024` RGBA, `4–5 GB` VRAM cap. | Enforced by `check.py manifest`. |
| 2026-11-27 | Narrative | Original Vietnamese regional folk-horror (`target_language: "vi"`), `<= 140`-char UI lines. | Enforced by `check.py bible`. |
