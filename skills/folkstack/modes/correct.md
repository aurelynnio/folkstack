# Mode: Correct (`modes/correct.md`)

Trigger: User corrects a recurring AI mistake, or a bug/gate failure escapes into QA.

## Steps
1. Identify the root mistake class (not just the symptom).
2. Encode prevention at the **highest structural level**:
   - First choice: deterministic rule in `scripts/check.py` or `references/schemas.json`.
   - Second choice: contract/type constraint in `game/core/`.
   - Third choice: concise rule in `lessons/learned.md`.
3. Append a 1-row entry to `lessons/learned.md` (`Date | Class | Root Cause | Structural Fix`).
4. Prove the new check or test catches the past mistake.
