# 11: Hybrid Craft Over Raw AI

**Trigger:** Authoring or generating final art, VFX, SFX, music, or voice cues (`PB-05`).

- **Never ship raw one-shot AI outputs.** Every room background must follow a Human-approved `style_bible.json` + Style Anchor image, use a Greybox Layout Guide (`asset_ops.py prep-layout`) to lock hotspot geometry, keep base lighting flat so Godot 2D (`PointLight2D`, `CanvasModulate`, shaders) creates real atmospheric depth, and pass unified color grading (`asset_ops.py prep-bg`).
- **Clean RGBA Props:** Run interactive sprites/icons through `asset_ops.py prep-prop` to remove solid backgrounds, defringe edges, and match the chapter palette.
- **Hybrid Audio Over Full-AI:** Use ElevenLabs MCP for physical SFX and natural ambience (audition 3 takes, then run `asset_ops.py prep-audio` for silence trim, LUFS loudness, `.wav`/`.ogg`, and seamless loops). Use authentic CC0/recorded samples for traditional Vietnamese instruments (`đàn bầu`, `mõ gỗ`, `trống chầu`) and short human/vintage-filtered whispers (`--vintage-voice`) instead of raw robotic TTS.
