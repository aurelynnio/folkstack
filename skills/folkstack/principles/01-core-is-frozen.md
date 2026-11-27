# 01: Core Is Frozen

**Trigger:** Touching or calling `game/core/` or `IMiniGame`.

- `game/core/` is the shared engine across every chapter and sequel.
- Chapter rooms and mini-games consume `GameState`, `RoomLoader`, `DialogueBox`, `AudioManager`, and `IMiniGame`, never fork or patch `game/core/` per chapter.
- Changes to `game/core/` require `PB-01` or an approved `PB-04` core fix, followed by `check.py core-guard` and full regression QA.
