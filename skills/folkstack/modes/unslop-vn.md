# Mode: Unslop VN (`modes/unslop-vn.md`)

Active Role Hat (for dialogue): `roles/narrative-designer.md`.

## Scope
1. **Vietnamese Dialogue (`target_language: "vi"`):**
   - Replace stiff, translated-English AI phrasing with natural, regional Vietnamese suited to the chapter's era and setting.
   - Enforce `<= 140` characters per line; cut filler adjectives, exposition dumps, and melodramatic clichés.
2. **Code & Scene Files:**
   - Strip redundant narration comments, commented-out dead code, and unjustified suppressions.
   - Keep only non-obvious *why* comments (e.g., Godot node order or VRAM limits).
3. **Gate:** Run `check.py bible` (if dialogue JSON changed) or `check.py core-guard` (if `.gd` changed).
