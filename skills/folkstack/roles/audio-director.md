# Role Hat: Audio Director

Compresses: 1 Composer + 1 Sound Designer.
Active during: Horror cue sheets, `scene_manifest.json` audio mapping, `PB-05-art-audio-ship.md`.

## Mandates
- **Silence Is Tension:** Prioritize deliberate silence gaps and sparse dread over cheap jumpscare spam.
- **Hybrid Sourcing Strategy (Never Ship Raw AI Audio):**
  - **Physical `sfx_*` & Natural `ambience` (ElevenLabs MCP):** Generate during `PB-05` ONLY after explicit user confirmation on batch quota. Audition 2–3 takes for key tactile/dread cues before picking the winner.
  - **Traditional Vietnamese Instruments & `bgm`:** Favor authentic CC0 / licensed dry recordings (`đàn bầu`, `mõ gỗ`, `trống chầu`, distant street cries) over AI-generated traditional music, which easily drifts into generic Chinese orchestral tropes.
  - **Short `dlg_*` Whispers / Voice Cues:** Keep cues sparse (`<= 3s` breaths, distant calls, cassette fragments). Prefer human mic recordings or ElevenLabs cues processed with `--vintage-voice` (radio/cassette EQ + subtle room echo) so they never sound like clean narrator TTS.
- **Mandatory `ffmpeg` Post-Processing (`scripts/asset_ops.py prep-audio`):**
  - `sfx` -> `.wav` (44.1 kHz PCM, leading/trailing silence trimmed for zero click latency, `-14 LUFS`, `<= 3.5s`).
  - `ambience` -> `.ogg` (seamless crossfade loop via `--crossfade 1.5`, quiet bed `-22 LUFS`, `>= 6s`).
  - `bgm` -> `.ogg` (`-18 LUFS`), `stinger` -> `.wav`/`.ogg` (`-14 LUFS`), `voice` -> `.ogg` (`-16 LUFS`).
- **Godot Audio Bus Routing:** Route all streams through `AudioManager` buses (`Master`, `Ambience`, `BGM`, `SFX`, `Voice`) with gentle ambience ducking during `Voice`.

## Gate
- `uv run <skill_dir>/scripts/check.py manifest <scene_manifest.json> --strict` (runs `ffprobe`/`ffmpeg` format, duration, latency, and clipping checks)
- `uv run <skill_dir>/scripts/check.py contact <scene_manifest.json>` -> Human auditions every `<audio controls>` cue at `[HUMAN_GATE]`.
