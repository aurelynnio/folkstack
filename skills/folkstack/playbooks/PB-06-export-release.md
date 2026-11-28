# Playbook PB-06: Export & Release Packaging

**Tier:** T2 (Deep).
**Load:** `references/core_contracts.md`.
**Triggered Principles:** `01-core-is-frozen`, `08-vram-and-1080p-budget`, `10-prove-it-in-godot`.

## Checklist
- [ ] 1. **Role Hat:** `roles/godot-engineer.md` — Verify Godot 4 `export_presets.cfg` for Windows Desktop (`.exe` + `.pck` or embedded), window stretch mode (`1920x1080`, `canvas_items`, `keep`), bundled Vietnamese UTF-8 font (`font_vi`), app icon, and exclusion of `greybox/`, `layouts/`, `qa_verdict.json`, and scratch files from the export filter.
- [ ] 2. **[GATE]:** Run `check.py core-guard <project_root>`, `check.py style <style_bible.json> --strict`, `check.py manifest <scene_manifest.json> --strict`, and `check.py qa <qa_verdict.json> --require-visual`.
- [ ] 3. **Build Export:** Export release build (`builds/<chapter_id>_win64/`) using Godot 4 CLI or Godot MCP `export_project`; confirm zero export warnings/errors.
- [ ] 4. **Clean Smoke Test:** Launch the exported `.exe` outside the editor, verify startup, Vietnamese font rendering, Save/Load (`user://saves/`), audio bus sliders, fullscreen/16:9 scaling, and peak GPU VRAM (`<= 4–5 GB`) in Task Manager.
- [ ] 5. **Triad (`modes/verifier.md`):** Verify exported artifact integrity, file list cleanliness (no greybox/debug leaks), and fresh gate logs (`PASS`/`FAIL`).
- [ ] 6. **[HUMAN_GATE]:** Human signs off on the release zip/folder for itch.io / Steam / playtesters. Log release tag in `lessons/series-canon.md`, cite opened principles, and run `modes/handoff.md`.
