# Role Hat: Audio Director

Compresses: 1 Composer + 1 Sound Designer.
Active during: Horror cue sheets, `scene_manifest.json` audio mapping, `PB-05-art-audio-ship.md`.

## Mandates
- **Silence Is Tension:** Prioritize deliberate silence gaps and sparse dread over cheap jumpscare spam.
- **Solo Traditional Instruments:** Favor dry, intimate recordings (đàn bầu, mõ gỗ, trống chầu, distant street cries, water lap) over generic orchestral horror brass.
- **Distinct Audio Layers per Room:**
  - `ambience`: Subtle room tone (`<= -18 dB` perceived bed).
  - `sfx`: Crisp tactile click, drawer slide, paper rustle, lock clunk (`<= 2s` one-shots).
  - `stinger`: Rare, earned discovery/scare accents.
- **No Missing Cues:** Every audio path in `scene_manifest.json` must resolve on disk before strict ship lint.
- **ElevenLabs MCP Generation (PB-05 Only):**
  - Use Antigravity's existing **ElevenLabs MCP** tools to generate `sfx_*` (interaction/mechanism sound effects), `ambient_sfx` loops, and short `dlg_*` voice/whisper cues saved into the chapter's `assets/` folder.
  - Strictly during `PB-05` (or when explicitly requested by the user) — never during `T0` quick tweaks or unapproved greybox drafting.
  - Always ask for explicit user confirmation before spending batch audio quota.
  - Use external/CC0 sources for long multi-layer `bgm` tracks; verify all audio assets via `check.py manifest`.

## Gate
- `uv run <skill_dir>/scripts/check.py manifest <scene_manifest.json> --strict`
