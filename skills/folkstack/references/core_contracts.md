# Core Contracts (`game/core/` & `game/qa/run_qa.gd`)

`game/core/` is frozen after `PB-01`. Chapters consume these autoloads and interfaces without modifying them.

## 1. Autoloads (`game/core/`)
- **`GameState`** (`game/core/game_state.gd`)
  - `flags: Dictionary` (`String -> bool`), `inventory: Array[String]` (`it_*`), `current_room: String` (`rm_*`).
  - `has_flag(id: String) -> bool`, `set_flag(id: String, val: bool = true) -> void`
  - `has_item(id: String) -> bool`, `add_item(id: String) -> void`, `consume_item(id: String) -> bool`
  - `serialize() -> Dictionary`, `deserialize(data: Dictionary) -> void`
- **`RoomLoader`** (`game/core/room_loader.gd`)
  - `load_room(room_id: String, scene_path: String) -> Node`
  - Emits `room_changed(room_id: String)`; cleans up previous room instance before instantiating next.
- **`DialogueBox`** (`game/core/dialogue_box.gd`)
  - `show_line(speaker: String, text: String) -> void` (enforces `text.length() <= 140` in debug/QA).
  - Emits `dialogue_closed()`.
- **`AudioManager`** (`game/core/audio_manager.gd`)
  - `play_ambience(stream_path: String, fade_sec: float = 1.0) -> void`
  - `play_sfx(stream_path: String) -> void`
  - `play_stinger(stream_path: String) -> void`
  - `silence_all(fade_sec: float = 0.5) -> void`

## 2. Mini-Game Interface (`IMiniGame`)
Every puzzle mini-game scene extends `Node2D` / `Control` and implements:
- `signal puzzle_solved(puzzle_id: String, grants_items: Array[String], grants_flags: Array[String])`
- `signal puzzle_exited()`
- `func setup(config: Dictionary) -> void`
- `func reset_puzzle() -> void`

## 3. Headless QA Runner (`game/qa/run_qa.gd`)
Executed via:
`godot4 --headless --path <project_root> --script res://game/qa/run_qa.gd -- --chapter <chapter_id> --graph <puzzle_graph.json> --out <qa_verdict.json>`
- Loads `GameState` and `puzzle_graph.json`.
- Simulates `golden_path` step-by-step against actual room `.tscn` scenes and `IMiniGame` nodes (or verifies signal wiring).
- Writes `qa_verdict.json` conforming to `references/schemas.json#/qa_verdict`.
- Exits `0` on `passed: true`, non-zero otherwise.
