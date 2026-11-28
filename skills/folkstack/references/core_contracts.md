# Core Contracts (`game/core/` & `game/qa/run_qa.gd`)

`game/core/` is frozen after `PB-01`. Chapters consume these autoloads, overlays, and interfaces without modifying them.

## 1. Autoloads (`game/core/`)
- **`GameState`** (`game/core/game_state.gd`)
  - `flags: Dictionary` (`String -> bool`), `inventory: Array[String]` (`it_*`), `selected_item: String`, `notes: Array[String]`, `current_room: String` (`rm_*`).
  - `has_flag(id: String) -> bool`, `set_flag(id: String, val: bool = true) -> void`
  - `has_item(id: String) -> bool`, `add_item(id: String) -> void`, `consume_item(id: String) -> bool`, `select_item(id: String) -> void`
  - `add_note(note_id: String, text: String) -> void`
  - `serialize() -> Dictionary`, `deserialize(data: Dictionary) -> void`
  - `export_series_carryover() -> Dictionary`, `import_series_carryover(data: Dictionary) -> void`
- **`SaveManager`** (`game/core/save_manager.gd`)
  - Persists `GameState.serialize()` to `user://saves/slot_<n>.json` with schema version tag.
  - `save_auto() -> Error`, `load_slot(slot: int) -> Error`, `has_save(slot: int) -> bool`
  - Auto-saves cleanly on room change and puzzle solve.
- **`RoomLoader`** (`game/core/room_loader.gd`)
  - `load_room(room_id: String, scene_path: String, fade_sec: float = 0.35) -> Node`
  - `push_closeup(scene_path: String) -> Node`, `pop_closeup() -> void` (modal close-up inspection / shrine sub-view without unloading the room).
  - Emits `room_changed(room_id: String)`; frees previous room cleanly before instantiating next.
- **`DialogueBox`** (`game/core/dialogue_box.gd`)
  - `show_line(speaker: String, text: String, voice_path: String = "") -> void` (enforces `text.length() <= 140` in debug/QA and renders bundled Vietnamese UTF-8 font).
  - Emits `dialogue_closed()`.
- **`InventoryUI`** (`game/core/inventory_ui.gd`)
  - Persistent HUD strip displaying `GameState.inventory` icons (`<= 256x256` RGBA).
  - Supports click-to-select (`GameState.select_item`), item-on-item combine hook, and right-click/button inspect (`ItemInspectOverlay` showing `closeup_image`).
- **`NotebookUI`** (`game/core/notebook_ui.gd`)
  - Toggleable clue archive displaying discovered folk rhymes, symbols, and optional progressive hint without leaving the room.
- **`AudioManager`** (`game/core/audio_manager.gd`)
  - Dedicated Godot `AudioBusLayout` buses: `Master`, `Ambience`, `BGM`, `SFX`, `Voice`.
  - `play_ambience(stream_path: String, fade_sec: float = 1.0) -> void` (seamless looping `.ogg`).
  - `play_bgm(stream_path: String, fade_sec: float = 1.5) -> void` (optional sparse traditional bed).
  - `play_sfx(stream_path: String) -> void` (zero-latency `.wav`, pooled players).
  - `play_stinger(stream_path: String) -> void`
  - `play_voice(stream_path: String) -> void` (routes to `Voice` bus; ducks `Ambience`/`BGM` gently).
  - `silence_all(fade_sec: float = 0.5) -> void`
  - `set_bus_volume(bus_name: String, linear: float) -> void` (persisted by Settings menu).

## 2. Shell Screens (`game/core/ui/`)
- **Title Screen, Pause Menu, Settings Overlay:** Start/Continue, per-bus audio sliders (`Master`, `Ambience`, `BGM`, `SFX`, `Voice`), fullscreen toggle (`1920x1080` `canvas_items` + `keep` aspect), and Credits.

## 3. Mini-Game Interface (`IMiniGame`)
Every puzzle mini-game scene extends `Node2D` / `Control` and implements:
- `signal puzzle_solved(puzzle_id: String, grants_items: Array[String], grants_flags: Array[String])`
- `signal puzzle_exited()`
- `func setup(config: Dictionary) -> void`
- `func reset_puzzle() -> void`

## 4. Dual Verification: Headless QA + Godot MCP Visual QA
1. **Headless Logic QA (`game/qa/run_qa.gd`):**
   `godot4 --headless --path <project_root> --script res://game/qa/run_qa.gd -- --chapter <chapter_id> --graph <puzzle_graph.json> --out <qa_verdict.json>`
   - Simulates `golden_path` against real `.tscn` rooms and `IMiniGame` nodes; writes `qa_verdict.json`.
2. **Godot MCP Visual QA (`PB-02` final room check & `PB-05` ship gate):**
   - Run `validate_scripts` + `run_project`, capture real rendered frames via `game_screenshot`, and inspect `game_get_errors` to verify Vietnamese diacritic font rendering, hotspot legibility under `PointLight2D`, and HUD non-overlap. Record screenshot paths and `visual_checks_passed: true` in `qa_verdict.json`.
