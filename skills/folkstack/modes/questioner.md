# Mode: Questioner (`modes/questioner.md`)

Adversarial Triad (1/3) — **Pre-Flight Interrogation**.
Triggered at Step 0 of `PB-01` and `PB-02` (or `/folkstack question`). Disabled on `T0`.

## Protocol
1. Before writing any JSON, lore, or Godot code, ask **3–5 sharp questions** exposing:
   - Hidden assumptions about Vietnamese regional/era folklore or cultural boundaries.
   - Puzzle ambiguity, soft-lock risks, or localization hazards.
   - Scope traps (room count, custom mechanics vs `game/core/`).
2. Repeat back the locked **Acceptance Criteria in `<= 5` bullets**.
3. **Stop and wait** for Human confirmation before proceeding to Step 1.
