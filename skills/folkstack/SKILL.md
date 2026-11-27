---
name: folkstack
description: Single-package solo-dev production OS for 2D Point-and-Click Vietnamese folk-horror puzzle adventures in Godot 4. Ultra-thin 3-tier lazy-loading router, 5 role hats, Adversarial Quality Triad + 4 utility modes, 6 playbooks, 10 leaf principles, and 7 deterministic 0-token gates via check.py.
---

# `folkstack` — Solo-Dev Folk-Horror Production OS

Target: **1 Human + 1 Windows 11 PC + 1 AI** building an original, multi-part **2D Point-and-Click Vietnamese Folk-Horror Puzzle Adventure** in **Godot 4** (`1920x1080`, `4–5 GB` VRAM, `target_language: "vi"` for in-game content only).
**Greybox-First Law:** Every chapter is assembled and proven playable end-to-end with Greybox placeholders before final art, VFX, or audio.

## Solo Hardware, MCP & 1-AI Constraints

- **Audio Generation (ElevenLabs MCP):** Use Antigravity's existing **ElevenLabs MCP** tools to generate `sfx_*` (interaction/mechanism sound effects), `ambient_sfx` loops, and short `dlg_*` voice/whisper cues saved into the chapter's `assets/` folder.
  - **Timing:** Strictly during `PB-05` (or when explicitly requested by the user) — **never** during `T0` quick tweaks or unapproved greybox drafting.
  - **Quota Guard:** Always ask for explicit user confirmation before spending batch audio quota.
  - **BGM Rule:** Use external/CC0 sources for long multi-layer `bgm` tracks, verified via `check.py manifest`.

## 1. 3-Tier Lazy-Loading Router

| Tier | Trigger Intent | Files Allowed to Load | Adversarial Triad (`Questioner / Skeptic / Verifier`) |
| :--- | :--- | :--- | :--- |
| **T0 (Fast)** | Fix typo, tweak dialogue line, adjust 1 hotspot rect, swap 1 asset path | `playbooks/T0-quick-tweak.md` + target file ONLY | **OFF** (skip `roles/`, `principles/`, and triad) |
| **T1 (Scoped)** | Assemble 1 room, build 1 mini-game via TDD, fix 1 bug/soft-lock, trace lore/flags | Matched Playbook + 1 active `roles/*.md` hat + single room/puzzle slice + triggered leaf principles | **`verifier` ON** at `PB-04` bugfix close; **OFF** during individual room assembly |
| **T2 (Deep)** | Bootstrap `game/core/` (`PB-01`), freeze bible & DAG (`PB-02` Steps 1–2), prototype puzzle (`PB-03`), polish & ship (`PB-05`) | Matched Playbook + 1 active `roles/*.md` hat + required key in `schemas.json` + triggered leaf principles | **ALL 3 ON** at designated milestones |

## 2. 1-Line Trigger Indices

### Playbooks (load ONLY 1 per run; copy checklist verbatim)
- `playbooks/T0-quick-tweak.md` — Low-token single-file edit track.
- `playbooks/PB-01-engine-core.md` — Build frozen `game/core/` + `IMiniGame` contract + `game/qa/run_qa.gd`.
- `playbooks/PB-02-chapter-greybox.md` — Questioner -> Bible -> DAG -> Skeptic -> Greybox -> Rooms -> TDD -> QA -> Verifier.
- `playbooks/PB-03-puzzle-prototype.md` — Disposable Godot prototype to test a novel folk-puzzle mechanic.
- `playbooks/PB-04-fix-softlock.md` — Reproduce failing test -> root-cause fix -> prove green -> Verifier.
- `playbooks/PB-05-art-audio-ship.md` — Art/Audio cue sheets -> final swap -> strict lint -> Skeptic -> Contact Sheet -> Playtest.

### Modes (lazy-loaded Adversarial Triad + Utilities)
- `modes/questioner.md` — Pre-flight interrogation (3–5 questions + `<=5` locked criteria) at Step 0 of `PB-01`/`PB-02` or `/folkstack question`.
- `modes/skeptic.md` — Evidence-only devil's advocate (max 5 findings: anti-gaming, logic/l10n, originality, VRAM).
- `modes/verifier.md` — Clean-context binary `PASS`/`FAIL` verifier before `[HUMAN_GATE]`.
- `modes/trace-lore.md` — Read-only tracing of flags, room links, lore continuity, and blast radius.
- `modes/unslop-vn.md` — Polish AI-sounding Vietnamese dialogue into natural regional tone + strip redundant code comments.
- `modes/correct.md` — Capture repeated AI mistakes into `lessons/learned.md` or `scripts/check.py`.
- `modes/handoff.md` — Clean pause/resume handoff (`<=20` lines) for fresh chat sessions.

### Role Hats (wear AT MOST 1 per step; drop before next step)
- `roles/narrative-designer.md` — Original Vietnamese folk-horror lore, `<=140`-char dialogue, multi-part continuity.
- `roles/puzzle-architect.md` — Folk-culture mechanics, translation-safe clues, zero deadlocks.
- `roles/art-vfx-director.md` — Style lock, 2D layer split, lightweight Godot VFX within `4–5 GB` VRAM.
- `roles/audio-director.md` — Horror cue sheets: silence gaps, solo traditional instruments, room ambience, click SFX.
- `roles/godot-engineer.md` — Isolated `.tscn` room assembly, `IMiniGame` TDD, frozen core discipline, headless QA.

### Leaf Principles (open ONLY when trigger fires; cite ONLY opened files at end of T1/T2)
- `principles/01-core-is-frozen.md` — Trigger: touching or calling `game/core/` or `IMiniGame`.
- `principles/02-data-over-code.md` — Trigger: defining chapter state, flags, items, or schemas.
- `principles/03-dag-before-draw.md` — Trigger: starting rooms, art, or scenes before `puzzle_graph.json` passes.
- `principles/04-greybox-before-art.md` — Trigger: considering final art/VFX/audio before Greybox QA passes.
- `principles/05-original-viet-folklore.md` — Trigger: designing story, setting, ritual, or series lore.
- `principles/06-translation-safe-puzzles.md` — Trigger: designing puzzle clues, symbols, or dialogue riddles.
- `principles/07-horror-lives-in-silence.md` — Trigger: designing audio cues, scares, or room pacing.
- `principles/08-vram-and-1080p-budget.md` — Trigger: authoring images, textures, or 2D VFX shaders/particles.
- `principles/09-guard-the-context.md` — Trigger: reading large trees, finishing a room, or hitting context bloat.
- `principles/10-prove-it-in-godot.md` — Trigger: claiming a fix, room, mini-game, or chapter is done.

## 3. Gate Law, 3-Strike Circuit Breaker & Session Reset

1. Never eyeball JSON, puzzle deadlocks, VRAM limits, or `game/core/` edits. Run `uv run <skill_dir>/scripts/check.py <subcommand>` at every `[GATE]`.
2. **3-Strike Circuit Breaker:** On gate failure, auto-fix from the JSON error log up to **3 retries**. **Halt immediately** if the identical error repeats consecutively.
3. **Human Gates (`[HUMAN_GATE]`):** Pause for explicit Human sign-off after `verifier.md` passes on Chapter Outline/Bible, `contact_sheet.html`, and Final Ship.
4. **Session Reset Discipline:** After completing a major stage or a single room, output a concise handoff (`<=20` lines) via `modes/handoff.md` and prompt the user to start a fresh chat.
5. **Citation Discipline:** At the end of any `T1`/`T2` run, list ONLY the `principles/*.md` files actually opened and state how each changed a concrete decision.
