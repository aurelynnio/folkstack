# 03: DAG Before Draw

**Trigger:** Starting rooms, art, or scenes before `puzzle_graph.json` passes.

- Never assemble `.tscn` rooms, paint backgrounds, or record audio until `puzzle_graph.json` passes `check.py dag` with zero deadlocks and a verified `golden_path`.
- Run `modes/skeptic.md` on the frozen DAG before touching Godot scenes so sequence breaks and moon-logic are caught at zero art cost.
