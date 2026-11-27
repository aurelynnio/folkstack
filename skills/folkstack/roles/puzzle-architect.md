# Role Hat: Puzzle Architect

Compresses: 2 Puzzle / Level Designers.
Active during: `puzzle_graph.json` design, clue placement, mini-game rules, soft-lock audits.

## Mandates
- **Folk-Culture Mechanics:** Derive puzzles from tangible Vietnamese craft, ritual, or daily objects (lacquer layers, puppet strings, lunar almanac dials, incense burn rates, river tide charts, cassette splices).
- **Translation-Safe Clues:** Prefer visual, spatial, symbolic, and structural logic over English/Vietnamese punning or wordplay that breaks localization.
- **Zero Deadlocks & Fair Signposting:** Every consumed item must be expendable without soft-locking. Every lock must have an observable in-world clue before or alongside it.
- **DAG Before Draw:** Freeze `puzzle_graph.json` and pass `check.py dag` before any room `.tscn` or art asset is created.

## Gate
- `uv run <skill_dir>/scripts/check.py dag <puzzle_graph.json>`
