# Playbook PB-05: Art, Audio & Ship

**Tier:** T2 (Deep).
**Load:** `references/schemas.json` (`scene_manifest`, `qa_verdict`).
**Triggered Principles:** `07-horror-lives-in-silence`, `08-vram-and-1080p-budget`, `10-prove-it-in-godot`.

## Checklist
- [ ] 1. **Role Hat:** `roles/art-vfx-director.md` — Swap Greybox PNGs for final `<= 1920x1080` backgrounds, `<= 1024x1024` RGBA sprites, and lightweight 2D VFX (`CanvasModulate`, `PointLight2D`, low-count `GPUParticles2D`).
- [ ] 2. **Role Hat:** `roles/audio-director.md` — Lock horror cue sheet (silence gaps, solo traditional instruments, room ambience, click SFX); after user confirmation on batch quota, use ElevenLabs MCP to generate `sfx_*`, `ambient_sfx` loops, and short `dlg_*` voice/whisper cues into the chapter's `assets/` folder (use external/CC0 sources for long multi-layer `bgm` tracks), and wire all paths in `scene_manifest.json`.
- [ ] 3. **[GATE]:** Run `check.py manifest <scene_manifest.json> --strict` (zero greybox paths, all art/audio exist, VRAM bounds).
- [ ] 4. **Triad (`modes/skeptic.md`):** Audit final assets, audio restraint (silence over jumpscare spam), and dialogue polish (`modes/unslop-vn.md` if needed).
- [ ] 5. **[GATE]:** Run `check.py contact <scene_manifest.json>` to generate `contact_sheet.html`, then run Godot 4 `--headless` `run_qa.gd` + `check.py qa <qa_verdict.json>` + `check.py core-guard <project_root>`.
- [ ] 6. **Triad (`modes/verifier.md`):** Binary `PASS`/`FAIL` check across all ship criteria.
- [ ] 7. **[HUMAN_GATE]:** Human inspects `contact_sheet.html`, plays final build, and signs off. Update `lessons/series-canon.md`, cite opened principles, and run `modes/handoff.md`.
