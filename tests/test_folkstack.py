# /// script
# requires-python = ">=3.11"
# dependencies = ["jsonschema>=4.23", "pillow>=10.4"]
# ///

"""End-to-end automated test suite for folkstack v2 (check.py + asset_ops.py + repo integrity)."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "folkstack"
CHECK_PY = SKILL_DIR / "scripts" / "check.py"
ASSET_OPS_PY = SKILL_DIR / "scripts" / "asset_ops.py"


def run_cli(script: Path, *args: str, cwd: Path | None = None) -> tuple[int, dict]:
    cmd = [sys.executable, str(script), *args]
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(
            f"Non-JSON output from {' '.join(cmd)} (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        ) from exc
    return proc.returncode, payload


def make_audio(out_path: Path, filter_expr: str, duration: float) -> None:
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg, "ffmpeg is required for audio tests"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        filter_expr,
        "-t",
        str(duration),
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert proc.returncode == 0, f"ffmpeg failed generating {out_path}: {proc.stderr}"


def test_repo_integrity() -> None:
    md_files = list(SKILL_DIR.rglob("*.md"))
    assert md_files, "Expected markdown files under skills/folkstack"
    checked = 0
    for md in md_files:
        text = md.read_text(encoding="utf-8")
        refs = re.findall(
            r"`((?:playbooks|modes|roles|principles|references|scripts|lessons)/[A-Za-z0-9_.-]+)`",
            text,
        )
        for rel in sorted(set(refs)):
            if "*" in rel:
                continue
            target = SKILL_DIR / rel
            assert target.exists(), f"Broken reference in {md.name}: {rel}"
            checked += 1
    assert checked >= 20, f"Expected >=20 cross-references validated, got {checked}"

    schemas = json.loads((SKILL_DIR / "references" / "schemas.json").read_text(encoding="utf-8"))
    for key in ("style_bible", "chapter_bible", "puzzle_graph", "scene_manifest", "qa_verdict"):
        assert key in schemas, f"Missing schema key: {key}"
    print("[PASS] test_repo_integrity")


def test_bible_and_dag(tmp: Path) -> None:
    bible_ok = {
        "chapter_id": "ch01_ben_do",
        "title": "Bến Đò Đêm",
        "region_and_era": "Đồng bằng Bắc Bộ, 1988",
        "folklore_motif": "Rối nước & đèn dầu bến cũ",
        "target_language": "vi",
        "rooms": [
            {
                "id": "rm_courtyard",
                "name": "Sân Đình Cũ",
                "atmosphere": "Ẩm lạnh, mùi nhang tàn và nước ao tù.",
                "audio_cue_sheet": {
                    "ambience": "Tiếng ếch xa và gió lùa qua mái ngói",
                    "instrument": "Đàn bầu độc tấu rất thưa",
                    "silence_beat": "Tắt hoàn toàn trước khi cánh tủ hé mở",
                    "bgm_source": "CC0 dry dan bau motif",
                },
            }
        ],
        "dialogue_lines": [
            {
                "id": "dlg_intro_01",
                "speaker": "Minh",
                "text": "Ngọn đèn dầu trên bàn thờ vẫn còn ấm tay người chạm.",
                "room_id": "rm_courtyard",
                "voice_cue": "assets/audio/dlg_intro_01.ogg",
            }
        ],
    }
    bible_p = tmp / "chapter_bible.json"
    bible_p.write_text(json.dumps(bible_ok, ensure_ascii=False, indent=2), encoding="utf-8")
    rc, res = run_cli(CHECK_PY, "bible", str(bible_p))
    assert rc == 0 and res["passed"], f"Expected bible pass: {res}"

    bible_bad = json.loads(json.dumps(bible_ok))
    bible_bad["dialogue_lines"][0]["text"] = "Á" * 145
    bible_bad_p = tmp / "chapter_bible_bad.json"
    bible_bad_p.write_text(json.dumps(bible_bad, ensure_ascii=False), encoding="utf-8")
    rc, res = run_cli(CHECK_PY, "bible", str(bible_bad_p))
    assert rc == 1 and not res["passed"], f"Expected bible fail on >140 chars: {res}"

    dag_ok = {
        "chapter_id": "ch01_ben_do",
        "start_room": "rm_courtyard",
        "goal_flag": "fl_gate_opened",
        "nodes": [
            {"id": "step_find_key", "room_id": "rm_courtyard", "grants_items": ["it_brass_key"]},
            {
                "id": "step_unlock_gate",
                "room_id": "rm_courtyard",
                "requires_items": ["it_brass_key"],
                "consumes_items": ["it_brass_key"],
                "grants_flags": ["fl_gate_opened"],
            },
        ],
        "golden_path": ["step_find_key", "step_unlock_gate"],
    }
    dag_p = tmp / "puzzle_graph.json"
    dag_p.write_text(json.dumps(dag_ok, indent=2), encoding="utf-8")
    rc, res = run_cli(CHECK_PY, "dag", str(dag_p))
    assert rc == 0 and res["passed"], f"Expected dag pass: {res}"

    dag_dead = json.loads(json.dumps(dag_ok))
    dag_dead["nodes"].append(
        {"id": "step_impossible", "room_id": "rm_courtyard", "requires_flags": ["fl_never_set"]}
    )
    dag_dead_p = tmp / "puzzle_graph_dead.json"
    dag_dead_p.write_text(json.dumps(dag_dead), encoding="utf-8")
    rc, res = run_cli(CHECK_PY, "dag", str(dag_dead_p))
    assert rc == 1 and any("[Deadlock]" in e for e in res["errors"]), f"Expected deadlock error: {res}"
    print("[PASS] test_bible_and_dag")


def test_style_art_audio_manifest_contact(tmp: Path) -> None:
    proj = tmp / "ch01"
    raw_dir = proj / "raw"
    assets_dir = proj / "assets"
    raw_dir.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    style_data = {
        "project_id": "ben_do_dem",
        "art_direction": "Hand-painted matte Vietnamese ink-wash and weathered lacquer realism",
        "era_and_region": "Northern Vietnam rural courtyard, late 1980s",
        "lighting_rule": "Flat diffused twilight base; all dynamic warm glow comes from Godot PointLight2D",
        "style_anchor_image": "assets/art/rm_courtyard_bg.png",
        "palette": {
            "shadow": "#101418",
            "midtone": "#3D3A33",
            "accent": "#9E3B2B",
            "highlight": "#D9B982",
        },
        "cultural_anchors": [
            "Northern Vietnamese wooden three-bay house (nhà gỗ ba gian) with tiled roof",
            "Weathered brass incense burner and Đông Hồ woodblock texture",
        ],
        "cultural_negative_rules": [
            "No Chinese red round paper lanterns",
            "No Qing dynasty exaggerated upturned roof eaves",
            "No garbled AI Chinese characters on banners",
        ],
        "color_grade": {
            "tint_hex": "#2A241E",
            "tint_strength": 0.14,
            "saturation": 0.85,
            "contrast": 1.08,
            "brightness": 0.94,
            "vignette_strength": 0.35,
            "grain_strength": 0.04,
        },
        "audio_identity": {
            "signature_instruments": ["đàn bầu", "mõ gỗ"],
            "voice_treatment": "1980s cassette filter with subtle room echo",
            "audio_negative_rules": ["No Hollywood orchestral horror brass hits"],
        },
    }
    style_p = proj / "style_bible.json"
    style_p.write_text(json.dumps(style_data, ensure_ascii=False, indent=2), encoding="utf-8")

    rc, res = run_cli(CHECK_PY, "style", str(style_p), "--base-dir", str(proj), "--strict")
    assert rc == 1 and not res["passed"], f"Expected strict style failure before anchor exists: {res}"

    raw_bg = raw_dir / "raw_courtyard.png"
    bg_img = Image.new("RGB", (2400, 1600), (120, 130, 115))
    ImageDraw.Draw(bg_img).rectangle([(600, 300), (1800, 1300)], fill=(150, 110, 80))
    bg_img.save(raw_bg)

    final_bg = assets_dir / "art" / "rm_courtyard_bg.png"
    rc, res = run_cli(ASSET_OPS_PY, "prep-bg", str(raw_bg), str(final_bg), "--style", str(style_p))
    assert rc == 0 and res["passed"], f"prep-bg failed: {res}"
    assert res["metrics"]["width"] == 1920 and res["metrics"]["height"] == 1080

    rc, res = run_cli(CHECK_PY, "style", str(style_p), "--base-dir", str(proj), "--strict")
    assert rc == 0 and res["passed"], f"Expected strict style pass: {res}"

    # Prop with interior white paper talisman on solid white background
    raw_prop = raw_dir / "raw_talisman.png"
    p_img = Image.new("RGB", (600, 600), (255, 255, 255))
    d = ImageDraw.Draw(p_img)
    d.rectangle([(150, 100), (450, 500)], fill=(40, 30, 25))
    d.rectangle([(210, 160), (390, 440)], fill=(255, 255, 255))
    p_img.save(raw_prop)

    final_prop = assets_dir / "art" / "prop_talisman.png"
    rc, res = run_cli(
        ASSET_OPS_PY,
        "prep-prop",
        str(raw_prop),
        str(final_prop),
        "--style",
        str(style_p),
        "--max-size",
        "512",
        "--remove-bg",
        "auto",
    )
    assert rc == 0 and res["passed"] and res["bg_removed"], f"prep-prop failed: {res}"
    with Image.open(final_prop) as out_p:
        assert out_p.mode == "RGBA"
        assert out_p.getpixel((0, 0))[3] == 0, "Corner should be transparent"
        cx, cy = out_p.width // 2, out_p.height // 2
        assert out_p.getpixel((cx, cy))[3] == 255, "Interior white pixel should remain opaque"

    # Regression (Finding 5): solid-white image erased 100% MUST fail prep-prop
    all_white = raw_dir / "all_white.png"
    Image.new("RGB", (128, 128), (255, 255, 255)).save(all_white)
    rc, res = run_cli(ASSET_OPS_PY, "prep-prop", str(all_white), str(assets_dir / "art" / "empty.png"))
    assert rc == 1 and not res["passed"], f"Expected prep-prop fail on 100% erased image: {res}"

    # Regression (Finding 5): UI dialogue_frame up to 1920x1080 RGBA works via prep-prop --max-size 1920
    raw_frame = raw_dir / "raw_dialogue_frame.png"
    df_img = Image.new("RGB", (1920, 240), (255, 255, 255))
    ImageDraw.Draw(df_img).rectangle([(40, 20), (1880, 220)], fill=(30, 24, 20))
    df_img.save(raw_frame)
    final_frame = assets_dir / "ui" / "dialogue_frame.png"
    rc, res = run_cli(ASSET_OPS_PY, "prep-prop", str(raw_frame), str(final_frame), "--max-size", "1920")
    assert rc == 0 and res["passed"] and res["metrics"]["width"] > 1024, f"dialogue_frame prep failed: {res}"

    # Regression (Finding 5): indexed-alpha PNG (mode='P' with transparency) passes strict alpha check
    idx_prop = assets_dir / "art" / "prop_indexed.png"
    p_mode = Image.new("P", (128, 128), 0)
    p_mode.putpalette([0, 0, 0, 120, 40, 30] + [0, 0, 0] * 254)
    ImageDraw.Draw(p_mode).rectangle([(32, 32), (96, 96)], fill=1)
    p_mode.save(idx_prop, transparency=0)

    final_icon = assets_dir / "art" / "it_talisman_icon.png"
    rc, res = run_cli(
        ASSET_OPS_PY, "prep-prop", str(raw_prop), str(final_icon), "--max-size", "128", "--remove-bg", "auto"
    )
    assert rc == 0 and res["passed"], f"icon prep-prop failed: {res}"

    # Audio fixtures
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg
    raw_sfx_mp3 = raw_dir / "raw_click.mp3"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=mono:d=0.45",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:sample_rate=44100:duration=0.35",
            "-filter_complex",
            "[0:a][1:a]concat=n=2:v=0:a=1[out]",
            "-map",
            "[out]",
            str(raw_sfx_mp3),
        ],
        check=True,
    )

    raw_amb_wav = raw_dir / "raw_ambience.wav"
    make_audio(raw_amb_wav, "anoisesrc=color=pink:amplitude=0.12:sample_rate=44100", 8.0)

    raw_voice_wav = raw_dir / "raw_whisper.wav"
    make_audio(raw_voice_wav, "sine=frequency=240:sample_rate=44100", 1.2)

    raw_silent_wav = raw_dir / "raw_silent.wav"
    make_audio(raw_silent_wav, "anullsrc=r=44100:cl=mono", 1.0)

    # Regression (Finding 2): quiet -48 dB SFX starting at t=0 (lavfi sine defaults to -18 dB, so -30 dB => -48 dB peak)
    raw_quiet_wav = raw_dir / "quiet48.wav"
    make_audio(raw_quiet_wav, "sine=frequency=440:sample_rate=44100,volume=-30dB", 0.4)
    out_quiet_wav = assets_dir / "audio" / "sfx_quiet_norm.wav"
    rc, res = run_cli(ASSET_OPS_PY, "prep-audio", str(raw_quiet_wav), str(out_quiet_wav), "--kind", "sfx")
    assert rc == 0 and res["passed"] and res["output_duration_sec"] >= 0.3, f"Quiet SFX should normalize, not erase: {res}"

    # Regression (Finding 2): dead-silent input MUST fail prep-audio (never pass with 0.0s output)
    rc, res = run_cli(ASSET_OPS_PY, "prep-audio", str(raw_silent_wav), str(assets_dir / "audio" / "bad_sil.wav"), "--kind", "sfx")
    assert rc == 1 and not res["passed"], f"Expected prep-audio fail on silent input: {res}"

    # Regression (Finding 3): MP3 with embedded cover art MUST strip video (-vn) and output pure vorbis .ogg
    cover_jpg = raw_dir / "cover.jpg"
    Image.new("RGB", (64, 64), (80, 20, 20)).save(cover_jpg)
    mp3_with_art = raw_dir / "bgm_with_art.mp3"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(raw_voice_wav),
            "-i",
            str(cover_jpg),
            "-map",
            "0:a",
            "-map",
            "1:v",
            "-c:a",
            "libmp3lame",
            "-c:v",
            "mjpeg",
            "-disposition:v",
            "attached_pic",
            str(mp3_with_art),
        ],
        check=True,
    )
    final_bgm = assets_dir / "audio" / "bgm_motif.ogg"
    rc, res = run_cli(ASSET_OPS_PY, "prep-audio", str(mp3_with_art), str(final_bgm), "--kind", "bgm")
    assert rc == 0 and res["passed"] and res["codec"] == "vorbis" and res["sample_rate"] == 44100, f"Cover-art strip failed: {res}"

    # Regression (Finding 3): video-only file with zero audio streams MUST fail strict manifest
    fake_video_only = raw_dir / "fake_no_audio.mp4"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=64x64:d=1",
            str(fake_video_only),
        ],
        check=True,
    )

    # BAD manifest checks all error classes
    bad_manifest = {
        "chapter_id": "ch01_ben_do",
        "style_bible_path": "style_bible.json",
        "resolution": {"width": 1920, "height": 1080},
        "vram_budget_mb": 4096,
        "rooms": [
            {
                "room_id": "rm_courtyard",
                "scene_path": "res://game/chapters/ch01/rm_courtyard.tscn",
                "layers": {"bg": "assets/art/rm_courtyard_bg.png", "mid": ["raw/raw_talisman.png"]},
                "hotspots": [{"id": "hs_altar", "rect": [400, 300, 320, 260], "target_step": "step_find_key"}],
                "audio": {
                    "ambience": "raw/raw_ambience.wav",
                    "bgm": "raw/fake_no_audio.mp4",
                    "sfx": ["raw/raw_click.mp3", "raw/quiet48.wav"],
                    "stingers": ["raw/raw_silent.wav"],
                },
            }
        ],
    }
    bad_man_p = proj / "scene_manifest_bad.json"
    bad_man_p.write_text(json.dumps(bad_manifest, indent=2), encoding="utf-8")
    rc, res = run_cli(CHECK_PY, "manifest", str(bad_man_p), "--base-dir", str(proj), "--strict")
    assert rc == 1 and not res["passed"], f"Expected strict manifest failure: {res}"
    err_blob = "\n".join(res["errors"])
    assert "[Alpha]" in err_blob, f"Missing [Alpha] error: {res['errors']}"
    assert "[AudioFormat]" in err_blob, f"Missing [AudioFormat] error: {res['errors']}"
    assert "[AudioLatency]" in err_blob, f"Missing [AudioLatency] error: {res['errors']}"
    assert "[AudioSilent]" in err_blob, f"Missing [AudioSilent] error: {res['errors']}"
    assert "no audio stream" in err_blob, f"Missing streamless file rejection: {res['errors']}"
    assert "quiet48.wav" not in err_blob, f"Quiet -48 dB SFX at t=0 falsely flagged: {res['errors']}"

    # Process remaining audio through asset_ops.py
    final_sfx = assets_dir / "audio" / "sfx_click.wav"
    rc, res = run_cli(ASSET_OPS_PY, "prep-audio", str(raw_sfx_mp3), str(final_sfx), "--kind", "sfx")
    assert rc == 0 and res["passed"] and res["output_duration_sec"] < 0.55, f"prep-audio sfx failed: {res}"

    final_amb = assets_dir / "audio" / "amb_courtyard.ogg"
    rc, res = run_cli(
        ASSET_OPS_PY, "prep-audio", str(raw_amb_wav), str(final_amb), "--kind", "ambience", "--crossfade", "1.5"
    )
    assert rc == 0 and res["passed"] and res["seamless_loop_applied"], f"prep-audio ambience failed: {res}"
    assert 6.0 <= res["output_duration_sec"] <= 7.0, f"Unexpected seamless loop duration: {res}"

    final_voice = assets_dir / "audio" / "dlg_intro_01.ogg"
    rc, res = run_cli(
        ASSET_OPS_PY, "prep-audio", str(raw_voice_wav), str(final_voice), "--kind", "voice", "--vintage-voice"
    )
    assert rc == 0 and res["passed"], f"prep-audio voice failed: {res}"

    good_manifest = {
        "chapter_id": "ch01_ben_do",
        "style_bible_path": "style_bible.json",
        "resolution": {"width": 1920, "height": 1080},
        "vram_budget_mb": 4096,
        "rooms": [
            {
                "room_id": "rm_courtyard",
                "scene_path": "res://game/chapters/ch01/rm_courtyard.tscn",
                "layers": {
                    "bg": "assets/art/rm_courtyard_bg.png",
                    "mid": ["assets/art/prop_talisman.png", "assets/art/prop_indexed.png"],
                },
                "hotspots": [{"id": "hs_altar", "rect": [400, 300, 320, 260], "target_step": "step_find_key"}],
                "audio": {
                    "ambience": "assets/audio/amb_courtyard.ogg",
                    "bgm": "assets/audio/bgm_motif.ogg",
                    "sfx": ["assets/audio/sfx_click.wav", "assets/audio/sfx_quiet_norm.wav"],
                    "voices": ["assets/audio/dlg_intro_01.ogg"],
                },
            }
        ],
        "items": [{"id": "it_talisman", "icon": "assets/art/it_talisman_icon.png", "sfx_pickup": "assets/audio/sfx_click.wav"}],
        "ui": {"dialogue_frame": "assets/ui/dialogue_frame.png"},
    }
    good_man_p = proj / "scene_manifest.json"
    good_man_p.write_text(json.dumps(good_manifest, indent=2), encoding="utf-8")

    rc, res = run_cli(ASSET_OPS_PY, "prep-layout", str(good_man_p), "--room", "rm_courtyard")
    assert rc == 0 and res["passed"] and Path(res["output"]).exists(), f"prep-layout failed: {res}"

    rc, res = run_cli(CHECK_PY, "manifest", str(good_man_p), "--base-dir", str(proj), "--strict")
    assert rc == 0 and res["passed"], f"Expected good manifest strict pass: {res}"
    assert "peak_room_vram_mb" in res

    # Regression (Finding 1): relative manifest path in `check.py contact` must succeed!
    rc, res = run_cli(CHECK_PY, "contact", "scene_manifest.json", cwd=proj)
    assert rc == 0 and res["passed"], f"contact with relative path failed: {res}"
    contact_html = Path(res["output_html"])
    assert contact_html.exists()
    doc = contact_html.read_text(encoding="utf-8")
    assert "hs-box" in doc and "<audio controls" in doc and "Style Bible Anchor" in doc
    assert "Inventory Items" in doc and "UI &amp; Typography" in doc and "checker" in doc
    print("[PASS] test_style_art_audio_manifest_contact")


def test_greybox_core_guard_and_qa(tmp: Path) -> None:
    proj = tmp / "gb_proj"
    core_dir = proj / "game" / "core"
    core_dir.mkdir(parents=True, exist_ok=True)
    gs = core_dir / "game_state.gd"
    gs.write_text("extends Node\nvar flags := {}\n", encoding="utf-8")

    rc, res = run_cli(CHECK_PY, "core-guard", str(proj), "--snapshot")
    assert rc == 0 and res["passed"], f"core-guard snapshot failed: {res}"
    rc, res = run_cli(CHECK_PY, "core-guard", str(proj))
    assert rc == 0 and res["passed"], f"core-guard verify failed: {res}"

    gs.write_text("extends Node\nvar flags := {'tampered': true}\n", encoding="utf-8")
    rc, res = run_cli(CHECK_PY, "core-guard", str(proj))
    assert rc == 1 and not res["passed"], f"core-guard should detect modification: {res}"

    # Regression (Finding 4): PB-02 greybox -> non-strict manifest parity for rooms + items/closeup + puzzles + UI
    gb_man = {
        "chapter_id": "ch01_test",
        "resolution": {"width": 1920, "height": 1080},
        "rooms": [
            {
                "room_id": "rm_hall",
                "scene_path": "res://game/chapters/ch01/rm_hall.tscn",
                "layers": {"bg": "greybox/rm_hall_bg.png", "mid": ["greybox/prop_lamp.png"]},
                "hotspots": [{"id": "hs_lamp", "rect": [100, 100, 200, 200]}],
            }
        ],
        "items": [{"id": "it_lamp", "icon": "greybox/it_lamp.png", "closeup_image": "greybox/it_lamp_close.png"}],
        "puzzles": [{"id": "pz_lock", "bg": "greybox/pz_lock_bg.png", "sprites": ["greybox/pz_dial.png"]}],
        "ui": {"cursor_default": "greybox/cur_default.png", "dialogue_frame": "greybox/dlg_frame.png"},
    }
    gb_man_p = proj / "scene_manifest.json"
    gb_man_p.write_text(json.dumps(gb_man, indent=2), encoding="utf-8")
    rc, res = run_cli(CHECK_PY, "greybox", str(gb_man_p), "--out-dir", str(proj))
    assert rc == 0 and res["passed"] and res["generated_count"] == 8, f"greybox failed: {res}"

    rc, res = run_cli(CHECK_PY, "manifest", str(gb_man_p), "--base-dir", str(proj))
    assert rc == 0 and res["passed"], f"PB-02 greybox->manifest parity failed: {res}"

    # QA gate normal + --require-visual
    shot = proj / "qa_shot.png"
    Image.new("RGB", (640, 360), (20, 20, 20)).save(shot)
    qa_no_vis = {
        "chapter_id": "ch01_test",
        "headless": True,
        "passed": True,
        "steps_executed": ["step_1"],
        "goal_flag_reached": True,
        "errors": [],
    }
    qa_p = proj / "qa_verdict.json"
    qa_p.write_text(json.dumps(qa_no_vis, indent=2), encoding="utf-8")
    rc, res = run_cli(CHECK_PY, "qa", str(qa_p))
    assert rc == 0 and res["passed"], f"qa normal failed: {res}"

    rc, res = run_cli(CHECK_PY, "qa", str(qa_p), "--base-dir", str(proj), "--require-visual")
    assert rc == 1 and not res["passed"], f"qa --require-visual should fail without screenshots: {res}"

    qa_vis = dict(qa_no_vis, visual_checks_passed=True, visual_screenshots=["qa_shot.png"])
    qa_p.write_text(json.dumps(qa_vis, indent=2), encoding="utf-8")
    rc, res = run_cli(CHECK_PY, "qa", str(qa_p), "--base-dir", str(proj), "--require-visual")
    assert rc == 0 and res["passed"] and res["visual_screenshots"] == 1, f"qa --require-visual failed: {res}"
    print("[PASS] test_greybox_core_guard_and_qa")


def main() -> int:
    test_repo_integrity()
    with tempfile.TemporaryDirectory(prefix="folkstack_test_") as td:
        tmp = Path(td)
        test_bible_and_dag(tmp)
        test_style_art_audio_manifest_contact(tmp)
        test_greybox_core_guard_and_qa(tmp)
    print("\nALL FOLKSTACK V2 TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
