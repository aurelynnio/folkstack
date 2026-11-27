# folkstack

Single-package Agent Skills OS for a **solo developer (1 Human + 1 Windows 11 PC + 1 AI)** building an original, multi-part **2D Point-and-Click Vietnamese Folk-Horror Puzzle Adventure** in **Godot 4**.

## Key Features
- **3-Tier Lazy-Loading Router (`SKILL.md`):** `T0` (fast single-file tweak), `T1` (scoped room/bugfix/lore trace), `T2` (frozen core, chapter greybox, puzzle prototype, art/audio ship).
- **Adversarial Quality Triad (`modes/`):** `questioner.md` (pre-flight interrogation), `skeptic.md` (evidence-only devil's advocate, max 5 findings), and `verifier.md` (clean-context binary `PASS`/`FAIL` gate before `[HUMAN_GATE]`), plus `trace-lore.md`, `unslop-vn.md`, `correct.md`, and `handoff.md`.
- **5 Role Hats (`roles/`):** Compresses a 20-person studio into 1 active hat per step (`narrative-designer`, `puzzle-architect`, `art-vfx-director`, `audio-director`, `godot-engineer`).
- **6 Game-Native Playbooks (`playbooks/`):** `T0-quick-tweak`, `PB-01-engine-core`, `PB-02-chapter-greybox`, `PB-03-puzzle-prototype`, `PB-04-fix-softlock`, and `PB-05-art-audio-ship`.
- **10 Leaf Principles (`principles/`):** Opened only when triggered and cited by concrete decision.
- **7 Deterministic 0-Token Gates (`scripts/check.py`):** Self-contained PEP 723 Python CLI run via `uv run`:
  - `bible` — Validates `chapter_bible.json` & `<= 140`-char Vietnamese dialogue lines.
  - `dag` — Validates `puzzle_graph.json`, simulates `golden_path`, and detects deadlocks.
  - `greybox` — Generates `1920x1080` room and `256x256` prop Greybox PNGs.
  - `manifest` — Enforces `<= 1920x1080` BG, `<= 1024x1024` sprite, `<= 5120 MB` VRAM, and `--strict` non-greybox/audio checks.
  - `contact` — Generates `contact_sheet.html` for `[HUMAN_GATE]` visual sign-off.
  - `core-guard` — SHA-256 lock & verification for frozen `game/core/`.
  - `qa` — Validates headless Godot 4 `qa_verdict.json`.

## Installation

### Local Windows (Antigravity)
```powershell
.\install-local.ps1
```
Creates a Directory Junction at `%USERPROFILE%\.gemini\antigravity\skills\folkstack` and installs the `/folkstack` global slash workflow.

### GitHub / Agent Skills CLI
```bash
npx skills add <user>/folkstack
```

## Usage
Invoke `/folkstack` in Antigravity, or run any gate directly:
```powershell
uv run .\skills\folkstack\scripts\check.py --help
```
