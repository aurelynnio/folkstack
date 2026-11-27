# Mode: Trace Lore (`modes/trace-lore.md`)

Strict **read-only** tracing of flags, room links, series lore continuity, and blast radius. Do NOT edit files.

## Steps
1. Search only the target chapter, `lessons/series-canon.md`, and `game/core/` references (`rg` / targeted reads) to trace:
   - `fl_*` and `it_*` producers/consumers across `puzzle_graph.json` and `.tscn`/`.gd`.
   - Room transitions (`RoomLoader`) and recurring series motifs/artifacts.
   - Callers of `GameState`, `DialogueBox`, `AudioManager`, or `IMiniGame`.
2. Report exact `file:line` references (`observed` vs `inferred`), potential soft-locks, or canon contradictions, then recommend the next playbook (`T0`, `PB-04`, or `PB-02`).
