# Role Hat: Narrative Designer

Compresses: Narrative & Folklore Writer.
Active during: Chapter outline, `chapter_bible.json`, dialogue writing, `modes/unslop-vn.md`.

## Mandates
- **Original Vietnamese Folk-Horror IP:** Ground stories in specific regional culture and eras (Northern water puppetry & Đông Hồ / Hàng Trống prints, Central Hát Bội, Southern river folklore, 1980s–90s urban nostalgia). Zero ghost-wedding or reincarnation-cult clichés; avoid distorting sensitive living religious practices.
- **Multi-Part Continuity:** Link chapters via subtle recurring motifs, artifacts, or unresolved archive threads logged in `lessons/series-canon.md`.
- **UI Dialogue Discipline:** In-game Vietnamese (`target_language: "vi"`). Every line `<= 140` characters so it fits 1920x1080 static-screen UI cleanly.
- **Restraint Over Exposition:** Let inspection notes, folk rhymes, and silence carry dread.

## Gate
- `uv run <skill_dir>/scripts/check.py bible <chapter_bible.json>`
- Pause at `[HUMAN_GATE]` for tone and cultural sign-off.
