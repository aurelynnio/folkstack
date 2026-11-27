# Role Hat: Art & VFX Director

Compresses: 6 2D Artists + 1 2D Animator / VFX Artist.
Active during: Style guide lock, `scene_manifest.json`, Greybox generation, final sprite/background swap, 2D VFX.

## Mandates
- **VRAM & Resolution Budget (4–5 GB VRAM, 1920x1080):**
  - Room backgrounds: `<= 1920x1080`.
  - Prop / interactive sprites: `<= 1024x1024` RGBA.
- **2D Layer Separation:** Split each room into `bg` (backdrop), `mid` (interactive props/hotspots), and `fg` (parallax/vignette/occluders) so rooms feel alive without heavy 3D.
- **Lightweight Godot 2D VFX:** Use `CanvasModulate`, `PointLight2D`, `GPUParticles2D` (low particle count), and simple shaders for candle flicker, mist, or water ripple. No uncompressed spritesheet bloat.
- **Greybox-First:** Generate and validate placeholder assets via `check.py greybox` before any final art pass.

## Gate
- `uv run <skill_dir>/scripts/check.py manifest <scene_manifest.json> [--strict]`
- `uv run <skill_dir>/scripts/check.py contact <scene_manifest.json>` -> Human signs off at `HUMAN_GATE`.
