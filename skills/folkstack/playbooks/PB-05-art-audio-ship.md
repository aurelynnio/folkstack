# Playbook PB-05: Art, Audio & Ship

**Tier:** T2 (Deep).
**Load:** `references/schemas.json` (`style_bible`, `scene_manifest`, `qa_verdict`).
**Triggered Principles:** `07-horror-lives-in-silence`, `08-vram-and-1080p-budget`, `10-prove-it-in-godot`, `11-hybrid-craft-over-raw-ai`.

## Checklist
- [ ] 0. **Style Anchor Lock (`roles/art-vfx-director.md`):** Author `style_bible.json` (palette, Vietnamese cultural anchors, `>= 3` negative rules, `color_grade`). Generate **1 hero room** (`style_anchor_image`), run `asset_ops.py prep-bg`, pass **[GATE]** `check.py style <style_bible.json> --strict`, and pause at **[HUMAN_GATE]** to lock visual identity before generating remaining rooms.
- [ ] 1. **Room, Prop & UI Art (`roles/art-vfx-director.md`):** For each room, generate a hotspot layout guide (`asset_ops.py prep-layout`), create art anchored to `style_anchor_image` with flat base lighting, then normalize every BG (`asset_ops.py prep-bg`), prop/icon/cursor (`asset_ops.py prep-prop`), and wire lightweight Godot 2D VFX (`CanvasModulate`, `PointLight2D`, low-count `GPUParticles2D`, subtle shaders).
- [ ] 2. **Hybrid Audio & Post-Processing (`roles/audio-director.md`):** Lock horror cue sheet (silence gaps, solo traditional instruments, room ambience, tactile SFX). After explicit user confirmation on batch quota, generate physical `sfx_*` & natural `ambience` via ElevenLabs MCP (audition 2–3 takes for hero cues), source authentic CC0/recorded Vietnamese traditional instruments & `bgm`, and process EVERY file through `asset_ops.py prep-audio` (trim silence, normalize LUFS, seamless loop crossfade, `.wav`/`.ogg`, `--vintage-voice` if used). Wire all paths in `scene_manifest.json`.
- [ ] 3. **[GATE]:** Run `check.py style <style_bible.json> --strict` and `check.py manifest <scene_manifest.json> --strict` (zero greybox paths, genuine RGBA alpha, VRAM bounds, `ffprobe`/`ffmpeg` audio latency/format/clipping checks).
- [ ] 4. **Dual QA (`roles/godot-engineer.md`):** Run Godot 4 `--headless` `run_qa.gd`, capture live screenshots via Godot MCP (`validate_scripts`, `run_project`, `game_screenshot`, `game_get_errors`) across rooms/HUD/Vietnamese dialogue, then run **[GATE]** `check.py qa <qa_verdict.json> --require-visual` + `check.py core-guard <project_root>`.
- [ ] 5. **Triad (`modes/skeptic.md`):** Audit cultural authenticity (anti-Chinese/Japanese drift), hotspot alignment, sprite edges, audio restraint/loops, and Vietnamese dialogue (`modes/unslop-vn.md` if needed).
- [ ] 6. **[GATE] + Triad (`modes/verifier.md`):** Run `check.py contact <scene_manifest.json>` (builds interactive hotspot-overlay + `<audio controls>` `contact_sheet.html`), then run `modes/verifier.md` for binary `PASS`/`FAIL`.
- [ ] 7. **[HUMAN_GATE]:** Human inspects `contact_sheet.html` (toggles hotspot rects, checks checkerboard alpha, auditions every audio cue), plays final build, and signs off. Update `lessons/series-canon.md`, cite opened principles, and run `modes/handoff.md`.
