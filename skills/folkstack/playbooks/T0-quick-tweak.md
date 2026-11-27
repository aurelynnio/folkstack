# Playbook T0: Quick Tweak

**Tier:** T0 (Fast — skip `roles/`, `principles/`, `schemas.json`, and Adversarial Triad).
**Use for:** Fix typo, tweak 1 Vietnamese dialogue line (`<= 140` chars), adjust 1 hotspot rect, or swap 1 asset path.

## Checklist
- [ ] 1. Open ONLY the single target file.
- [ ] 2. Apply the minimal edit.
- [ ] 3. **[GATE]:** Run the matching check if applicable:
  - Dialogue/bible -> `uv run <skill_dir>/scripts/check.py bible <chapter_bible.json>`
  - Asset path -> `uv run <skill_dir>/scripts/check.py manifest <scene_manifest.json>`
  - Scene/script -> `uv run <skill_dir>/scripts/check.py core-guard <project_root>`
- [ ] 4. Report the exact file changed and gate result.
