# folkstack

Single-package Agent Skills OS for a **solo developer (1 Human + 1 Windows 11 PC + 1 AI)** building an original, multi-part **2D Point-and-Click Vietnamese Folk-Horror Puzzle Adventure** in **Godot 4**.

## Key Features
- **3-Tier Lazy-Loading Router (`SKILL.md`):** `T0` (fast single-file tweak), `T1` (scoped room/bugfix/lore trace), `T2` (frozen core, chapter greybox, puzzle prototype, art/audio ship, release export).
- **Adversarial Quality Triad (`modes/`):** `questioner.md` (pre-flight interrogation), `skeptic.md` (evidence-only devil's advocate, max 5 findings including cultural authenticity & art/audio craft), and `verifier.md` (clean-context binary `PASS`/`FAIL` gate before `[HUMAN_GATE]`), plus `trace-lore.md`, `unslop-vn.md`, `correct.md`, and `handoff.md`.
- **5 Role Hats (`roles/`):** Compresses a 20-person studio into 1 active hat per step (`narrative-designer`, `puzzle-architect`, `art-vfx-director`, `audio-director`, `godot-engineer`).
- **7 Game-Native Playbooks (`playbooks/`):** `T0-quick-tweak`, `PB-01-engine-core`, `PB-02-chapter-greybox`, `PB-03-puzzle-prototype`, `PB-04-fix-softlock`, `PB-05-art-audio-ship`, and `PB-06-export-release`.
- **11 Leaf Principles (`principles/`):** Opened only when triggered and cited by concrete decision (including `11-hybrid-craft-over-raw-ai.md`).
- **8 Deterministic 0-Token Gates (`scripts/check.py`):** Self-contained PEP 723 Python CLI run via `uv run`:
  - `style` — Validates `style_bible.json`, Vietnamese cultural negative rules, palette hexes, and hero `style_anchor_image`.
  - `bible` — Validates `chapter_bible.json` & `<= 140`-char Vietnamese dialogue lines.
  - `dag` — Validates `puzzle_graph.json`, simulates `golden_path`, and detects deadlocks.
  - `greybox` — Generates `1920x1080` room, `256x256` prop, and `128x128` item icon Greybox PNGs.
  - `manifest` — Enforces `<= 1920x1080` BG, `<= 1024x1024` RGBA sprites, `<= 256x256` item icons, `<= 5120 MB` VRAM (total + peak room), and `--strict` checks (true alpha transparency, cross-room luminance drift, and `ffprobe`/`ffmpeg` audio format/duration/latency/clipping audits).
  - `contact` — Generates an interactive `contact_sheet.html` with toggleable **hotspot rect overlays**, checkerboard alpha previews, Style Bible swatches, and embedded **`<audio controls>`** players for `[HUMAN_GATE]` sign-off.
  - `core-guard` — SHA-256 lock & verification for frozen `game/core/`.
  - `qa` — Validates headless Godot 4 `qa_verdict.json` (plus `--require-visual` Godot MCP screenshot checks).
- **Deterministic Art & Audio Post-Processing (`scripts/asset_ops.py`):** PEP 723 Python + `ffmpeg` CLI preventing raw AI slop:
  - `prep-layout` — Generates `1920x1080` hotspot & HUD-safe-zone layout conditioning guides from `scene_manifest.json`.
  - `prep-bg` — Cover-fits room BGs to `<= 1920x1080` and applies unified `style_bible.json` color grading, vignette, and film grain.
  - `prep-prop` — Edge flood-fill background removal, 1px anti-halo defringing, tight crop, resize `<= 1024x1024` RGBA, and matching style grade.
  - `prep-audio` — Uses `ffmpeg` to trim leading/trailing silence, normalize LUFS, splice **true seamless ambience loops**, apply optional `--vintage-voice` filtering, and output Godot-ready `.wav` (zero-latency SFX) or `.ogg` (loops/BGM/voice).

## Prerequisites
- Windows 11 with [`uv`](https://docs.astral.sh/uv/) and `ffmpeg` / `ffprobe` on `PATH` (used by `asset_ops.py` and `check.py manifest --strict`).
- Godot 4 (plus existing Godot MCP & ElevenLabs MCP in Antigravity).

## Installation

### Local Windows (Antigravity)
```powershell
.\install-local.ps1
```
Creates a Directory Junction at `%USERPROFILE%\.gemini\antigravity\skills\folkstack` and installs the `/folkstack` global slash workflow without touching `mcp_config.json`.

### GitHub / Agent Skills CLI
```bash
npx skills add <user>/folkstack
```

## Usage
Invoke `/folkstack` in Antigravity, or run any gate / asset pipeline tool directly:
```powershell
uv run .\skills\folkstack\scripts\check.py --help
uv run .\skills\folkstack\scripts\asset_ops.py --help
```

## Tests
```powershell
uv run .\tests\test_folkstack.py
```
