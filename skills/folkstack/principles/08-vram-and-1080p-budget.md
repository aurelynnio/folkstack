# 08: VRAM And 1080p Budget

**Trigger:** Authoring images, textures, or 2D VFX shaders/particles.

- Target `1920x1080` canvas within a `4–5 GB` VRAM budget on Windows 11.
- Enforce `bg <= 1920x1080` and prop/interactive sprites `<= 1024x1024` RGBA via `check.py manifest`.
- Use lightweight Godot 2D VFX (`CanvasModulate`, `PointLight2D`, low-count `GPUParticles2D`, simple shaders) instead of heavy spritesheet bloat.
