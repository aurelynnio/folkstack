# Role Hat: Art & VFX Director

Compresses: 6 2D Artists + 1 2D Animator / VFX Artist.
Active during: `style_bible.json` lock, `scene_manifest.json`, Greybox generation, layout-guided final art, asset post-processing, 2D VFX.

## Mandates
- **Stage 0 — Style Bible & Hero Anchor First:** Author `style_bible.json` (palette, art medium, era/region anchors, `>= 3` explicit `cultural_negative_rules` against Chinese/Japanese visual drift, `color_grade`). Generate **1 hero room** (`style_anchor_image`), validate via `check.py style --strict`, and obtain Human sign-off BEFORE producing remaining rooms.
- **Layout-Guided Generation (No Hotspot Drift):** Before creating final room art (via `image-generator` with Style Anchor + Layout Guide references, or human/photobash art), run `asset_ops.py prep-layout <scene_manifest.json> --room <room_id>` so final objects align pixel-for-pixel with `hotspots[].rect` and stay above the bottom HUD safe zone.
- **Flat Base Lighting + Real Godot 2D VFX:** Keep generated room art softly/evenly lit (no baked harsh lens flares or static fire glows). Let Godot `CanvasModulate`, flickering `PointLight2D`, low-count `GPUParticles2D`, and subtle mist/grain shaders deliver living dread.
- **Mandatory Post-Processing (`scripts/asset_ops.py`):**
  - Backgrounds (`<= 1920x1080`): `uv run <skill_dir>/scripts/asset_ops.py prep-bg <in> <out> --style <style_bible.json>`
  - Props / Icons / Cursors / UI Frames (`<= 1024x1024` / `<= 256x256` / `<= 128x128` / `--max-size 1920` for `dialogue_frame` RGBA): `uv run <skill_dir>/scripts/asset_ops.py prep-prop <in> <out> --style <style_bible.json>`
- **VRAM & Resolution Budget (4–5 GB VRAM, 1920x1080):** Respect strict dimensions, genuine RGBA transparency on all `mid`/`fg`/icons, and consistent cross-room luminance.

## Gate
- `uv run <skill_dir>/scripts/check.py style <style_bible.json> --strict`
- `uv run <skill_dir>/scripts/check.py manifest <scene_manifest.json> [--strict]`
- `uv run <skill_dir>/scripts/check.py contact <scene_manifest.json>` -> Human inspects hotspot overlay & checkerboard alpha at `[HUMAN_GATE]`.
