# /// script
# requires-python = ">=3.11"
# dependencies = ["jsonschema>=4.23", "pillow>=10.4"]
# ///

import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import sys
from typing import Any
from urllib.parse import quote

from jsonschema import Draft202012Validator
from PIL import Image, ImageDraw, ImageStat

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SCHEMAS_PATH = Path(__file__).resolve().parent.parent / "references" / "schemas.json"


def _load_json(path: Path) -> tuple[Any | None, str | None]:
    if not path.exists():
        return None, f"[IO] File not found: {path}"
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except json.JSONDecodeError as exc:
        return None, f"[JSON] Parse error in {path.name}: {exc}"


def _validate_schema(data: Any, schema_key: str) -> list[str]:
    if not SCHEMAS_PATH.exists():
        return [f"[Internal] Missing schema bundle: {SCHEMAS_PATH}"]
    bundle = json.loads(SCHEMAS_PATH.read_text(encoding="utf-8"))
    if schema_key not in bundle:
        return [f"[Internal] Unknown schema key: {schema_key}"]
    validator = Draft202012Validator(bundle[schema_key])
    errors: list[str] = []
    for err in validator.iter_errors(data):
        loc = ".".join(str(p) for p in err.path) or "root"
        errors.append(f"[Schema:{schema_key}] {loc}: {err.message}")
    return errors


def _resolve_asset(base_dir: Path, raw_path: str) -> Path:
    cleaned = raw_path.removeprefix("res://")
    p = Path(cleaned)
    return p if p.is_absolute() else (base_dir / p)


def _probe_audio_strict(path: Path, a_kind: str) -> tuple[dict[str, Any], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    info: dict[str, Any] = {"ext": path.suffix.lower()}

    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")
    if not ffprobe or not ffmpeg:
        warnings.append(
            f"[AudioTool] ffprobe/ffmpeg not found on PATH; skipped deep audio probe for {path.name}."
        )
        return info, errors, warnings

    proc = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "format=duration:stream=codec_name,sample_rate",
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        errors.append(f"[Audio] Unreadable audio file ({a_kind}): {path.name}")
        return info, errors, warnings

    payload = json.loads(proc.stdout)
    streams = payload.get("streams") or []
    if not streams:
        errors.append(f"[Audio] File '{path.name}' ({a_kind}) contains no audio stream.")
        return info, errors, warnings

    dur = float((payload.get("format") or {}).get("duration", 0.0) or 0.0)
    stream = streams[0]
    info["duration"] = round(dur, 3)
    info["codec"] = stream.get("codec_name", "")

    if dur <= 0.05:
        errors.append(f"[Audio] Empty/corrupt audio ({dur}s): {path.name}")
        return info, errors, warnings

    ext = path.suffix.lower()
    if a_kind == "sfx" and ext == ".mp3":
        errors.append(
            f"[AudioFormat] SFX '{path.name}' is .mp3 (encoder padding adds click latency); convert to .wav via asset_ops.py prep-audio."
        )
    if a_kind in ("ambience", "bgm") and ext == ".wav":
        warnings.append(
            f"[AudioFormat] Long {a_kind} '{path.name}' is uncompressed .wav; prefer .ogg via asset_ops.py prep-audio."
        )
    if a_kind == "sfx" and dur > 3.5:
        errors.append(
            f"[AudioDuration] SFX '{path.name}' is {dur:.2f}s (> 3.5s limit for tactile one-shots)."
        )
    if a_kind == "ambience" and dur < 6.0:
        warnings.append(
            f"[AudioDuration] Ambience '{path.name}' is only {dur:.2f}s (< 6s may sound repetitive)."
        )

    vol_proc = subprocess.run(
        [ffmpeg, "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    vol_match = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", vol_proc.stderr)
    if not vol_match:
        errors.append(f"[Audio] Could not measure audio volume for '{path.name}' (corrupt or empty stream).")
        return info, errors, warnings

    max_db = float(vol_match.group(1))
    info["max_volume_db"] = max_db
    if max_db < -55.0:
        errors.append(f"[AudioSilent] '{path.name}' peak is {max_db} dB (effectively silent).")
        return info, errors, warnings
    if max_db >= -0.1:
        warnings.append(
            f"[AudioClip] '{path.name}' peak is {max_db} dB (risk of clipping; normalize via asset_ops.py prep-audio)."
        )

    # Check leading silence on tactile SFX (only when a real non-silent body follows)
    if a_kind == "sfx":
        sil_thresh = min(-45.0, max_db - 18.0)
        sil_proc = subprocess.run(
            [
                ffmpeg,
                "-i",
                str(path),
                "-vn",
                "-af",
                f"silencedetect=n={sil_thresh:.1f}dB:d=0.15",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        starts = [float(m) for m in re.findall(r"silence_start:\s*(\d+(?:\.\d+)?)", sil_proc.stderr)]
        ends = [float(m) for m in re.findall(r"silence_end:\s*(\d+(?:\.\d+)?)", sil_proc.stderr)]
        if starts and ends and starts[0] <= 0.02 and ends[0] >= 0.15:
            errors.append(
                f"[AudioLatency] SFX '{path.name}' has {ends[0]:.2f}s leading silence; trim via asset_ops.py prep-audio --kind sfx."
            )

    return info, errors, warnings


def gate_style(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file)
    data, err = _load_json(path)
    if err:
        return {"passed": False, "gate": "style", "errors": [err], "warnings": []}

    errors = _validate_schema(data, "style_bible")
    warnings: list[str] = []
    if errors:
        return {"passed": False, "gate": "style", "errors": errors, "warnings": warnings}

    base_dir = Path(args.base_dir) if args.base_dir else path.parent
    anchor_raw = data["style_anchor_image"]
    anchor_path = _resolve_asset(base_dir, anchor_raw)

    if args.strict and ("greybox" in anchor_raw.lower() or "placeholder" in anchor_raw.lower()):
        errors.append(f"[Style] Greybox/placeholder style_anchor_image forbidden in --strict: {anchor_raw}")

    if not anchor_path.exists():
        msg = f"[Style] style_anchor_image not found: {anchor_path}"
        if args.strict:
            errors.append(msg)
        else:
            warnings.append(msg)
    else:
        try:
            with Image.open(anchor_path) as im:
                w, h = im.size
                if w > 1920 or h > 1080:
                    errors.append(f"[Style] style_anchor_image is {w}x{h}, exceeds 1920x1080.")
        except Exception as exc:
            errors.append(f"[Style] Cannot read style_anchor_image {anchor_path}: {exc}")

    unique_neg = {r.strip().lower() for r in data.get("cultural_negative_rules", []) if r.strip()}
    if len(unique_neg) < 3:
        errors.append("[Style] Provide at least 3 distinct cultural_negative_rules to prevent visual drift.")

    return {
        "passed": len(errors) == 0,
        "gate": "style",
        "strict": bool(args.strict),
        "project_id": data["project_id"],
        "anchor_exists": anchor_path.exists(),
        "cultural_anchors": len(data.get("cultural_anchors", [])),
        "cultural_negative_rules": len(unique_neg),
        "errors": errors,
        "warnings": warnings,
    }


def gate_bible(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file)
    data, err = _load_json(path)
    if err:
        return {"passed": False, "gate": "bible", "errors": [err], "warnings": []}

    errors = _validate_schema(data, "chapter_bible")
    warnings: list[str] = []
    if errors:
        return {"passed": False, "gate": "bible", "errors": errors, "warnings": warnings}

    room_ids = {r["id"] for r in data["rooms"]}
    has_vi_diacritics = False
    for line in data["dialogue_lines"]:
        if line["room_id"] not in room_ids:
            errors.append(
                f"[Ref] Dialogue '{line['id']}' references unknown room '{line['room_id']}'."
            )
        if len(line["text"]) > 140:
            errors.append(
                f"[Length] Dialogue '{line['id']}' exceeds 140 chars ({len(line['text'])})."
            )
        if any(ord(ch) > 127 for ch in line["text"]):
            has_vi_diacritics = True

    if not has_vi_diacritics:
        warnings.append(
            "[Language] No Vietnamese diacritics detected in dialogue_lines; verify target_language='vi'."
        )

    return {
        "passed": len(errors) == 0,
        "gate": "bible",
        "chapter_id": data["chapter_id"],
        "room_count": len(room_ids),
        "dialogue_count": len(data["dialogue_lines"]),
        "errors": errors,
        "warnings": warnings,
    }


def gate_dag(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file)
    data, err = _load_json(path)
    if err:
        return {"passed": False, "gate": "dag", "errors": [err], "warnings": []}

    errors = _validate_schema(data, "puzzle_graph")
    warnings: list[str] = []
    if errors:
        return {"passed": False, "gate": "dag", "errors": errors, "warnings": warnings}

    nodes: dict[str, dict[str, Any]] = {}
    for node in data["nodes"]:
        nid = node["id"]
        if nid in nodes:
            errors.append(f"[Duplicate] Duplicate node ID '{nid}'.")
        nodes[nid] = node

    if errors:
        return {"passed": False, "gate": "dag", "errors": errors, "warnings": warnings}

    items = set(data.get("start_items", []))
    flags = set(data.get("start_flags", []))
    for idx, step_id in enumerate(data["golden_path"], start=1):
        if step_id not in nodes:
            errors.append(f"[GoldenPath] Step {idx}: unknown node '{step_id}'.")
            break
        node = nodes[step_id]
        missing_items = set(node.get("requires_items", [])) - items
        missing_flags = set(node.get("requires_flags", [])) - flags
        if missing_items or missing_flags:
            errors.append(
                f"[GoldenPath] Step {idx} ('{step_id}') blocked: "
                f"missing items {sorted(missing_items)}, missing flags {sorted(missing_flags)}."
            )
            break
        items -= set(node.get("consumes_items", []))
        items |= set(node.get("grants_items", []))
        flags |= set(node.get("grants_flags", []))

    if not errors and data["goal_flag"] not in flags:
        errors.append(
            f"[Goal] Golden path completed without setting goal_flag '{data['goal_flag']}'."
        )

    r_items = set(data.get("start_items", []))
    r_flags = set(data.get("start_flags", []))
    reachable: set[str] = set()
    changed = True
    while changed:
        changed = False
        for nid, node in nodes.items():
            if nid in reachable:
                continue
            if set(node.get("requires_items", [])) <= r_items and set(
                node.get("requires_flags", [])
            ) <= r_flags:
                reachable.add(nid)
                r_items |= set(node.get("grants_items", []))
                r_flags |= set(node.get("grants_flags", []))
                changed = True

    unreachable = sorted(set(nodes.keys()) - reachable)
    if unreachable:
        errors.append(
            f"[Deadlock] Unreachable nodes (circular or impossible requirements): {unreachable}"
        )

    all_granted = set(data.get("start_items", []))
    all_required: set[str] = set()
    for node in data["nodes"]:
        all_granted |= set(node.get("grants_items", []))
        all_required |= set(node.get("requires_items", []))
    orphan_items = sorted(all_granted - all_required)
    if orphan_items:
        warnings.append(f"[OrphanItem] Granted but never required: {orphan_items}")

    return {
        "passed": len(errors) == 0,
        "gate": "dag",
        "chapter_id": data["chapter_id"],
        "node_count": len(nodes),
        "golden_path_steps": len(data["golden_path"]),
        "errors": errors,
        "warnings": warnings,
    }


def _draw_greybox_bg(target: Path, label: str, width: int, height: int, hotspots: list[dict[str, Any]] | None = None) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (width, height), (26, 29, 36, 255))
    draw = ImageDraw.Draw(img)
    for x in range(0, width, 120):
        draw.line([(x, 0), (x, height)], fill=(42, 47, 58, 255), width=1)
    for y in range(0, height, 120):
        draw.line([(0, y), (width, y)], fill=(42, 47, 58, 255), width=1)
    draw.rectangle([(8, 8), (width - 9, height - 9)], outline=(120, 140, 170, 255), width=3)
    draw.text((32, 28), f"GREYBOX: {label} ({width}x{height})", fill=(220, 228, 240, 255))
    for hs in hotspots or []:
        x, y, w, h = [int(v) for v in hs["rect"]]
        if w <= 0 or h <= 0:
            continue
        draw.rectangle([(x, y), (x + w, y + h)], outline=(235, 175, 75, 255), width=3)
        hs_label = hs["id"]
        if hs.get("target_step"):
            hs_label += f" -> {hs['target_step']}"
        draw.text((x + 6, y + 6), hs_label, fill=(255, 215, 130, 255))
    img.save(target, format="PNG")


def _draw_greybox_prop(target: Path, label: str, width: int = 256, height: int | None = None) -> None:
    h = height if height is not None else width
    target.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    margin = min(8, width // 8, h // 8)
    draw.rectangle(
        [(margin, margin), (width - margin - 1, h - margin - 1)],
        fill=(58, 65, 82, 220),
        outline=(180, 195, 220, 255),
        width=2,
    )
    draw.text((margin + 8, max(margin + 4, h // 2 - 8)), f"GREYBOX\n{label}", fill=(240, 244, 250, 255))
    img.save(target, format="PNG")


def gate_greybox(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file)
    data, err = _load_json(path)
    if err:
        return {"passed": False, "gate": "greybox", "errors": [err], "warnings": []}

    errors = _validate_schema(data, "scene_manifest")
    if errors:
        return {"passed": False, "gate": "greybox", "errors": errors, "warnings": []}

    base_dir = Path(args.out_dir) if args.out_dir else path.parent
    width = data["resolution"]["width"]
    height = data["resolution"]["height"]
    generated: list[str] = []
    skipped: list[str] = []

    def emit_bg(raw: str, label: str, hotspots: list[dict[str, Any]] | None = None) -> None:
        target = _resolve_asset(base_dir, raw)
        if args.force or not target.exists():
            _draw_greybox_bg(target, label, width, height, hotspots)
            generated.append(str(target))
        else:
            skipped.append(str(target))

    def emit_prop(raw: str, label: str, pw: int = 256, ph: int | None = None) -> None:
        target = _resolve_asset(base_dir, raw)
        if args.force or not target.exists():
            _draw_greybox_prop(target, label, pw, ph)
            generated.append(str(target))
        else:
            skipped.append(str(target))

    for room in data["rooms"]:
        emit_bg(room["layers"]["bg"], f"ROOM {room['room_id']}", room.get("hotspots", []))
        for layer_key in ("mid", "fg"):
            for raw in room["layers"].get(layer_key, []):
                emit_prop(raw, f"{room['room_id']}:{Path(raw).stem}", 256)

    for item in data.get("items", []):
        emit_prop(item["icon"], item["id"], 128)
        if item.get("closeup_image"):
            emit_bg(item["closeup_image"], f"CLOSEUP {item['id']}")

    for pz in data.get("puzzles", []):
        emit_bg(pz["bg"], f"PUZZLE {pz['id']}")
        for sp in pz.get("sprites", []):
            emit_prop(sp, f"{pz['id']}:{Path(sp).stem}", 256)

    ui = data.get("ui") or {}
    for cur_key in ("cursor_default", "cursor_inspect", "cursor_use"):
        if ui.get(cur_key):
            emit_prop(ui[cur_key], cur_key, 64)
    if ui.get("dialogue_frame"):
        emit_prop(ui["dialogue_frame"], "dialogue_frame", min(width, 1600), 220)

    return {
        "passed": True,
        "gate": "greybox",
        "chapter_id": data["chapter_id"],
        "generated_count": len(generated),
        "skipped_count": len(skipped),
        "generated": generated,
        "errors": [],
        "warnings": [],
    }


def gate_manifest(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file)
    data, err = _load_json(path)
    if err:
        return {"passed": False, "gate": "manifest", "errors": [err], "warnings": []}

    errors = _validate_schema(data, "scene_manifest")
    warnings: list[str] = []
    if errors:
        return {"passed": False, "gate": "manifest", "errors": errors, "warnings": warnings}

    base_dir = Path(args.base_dir) if args.base_dir else path.parent
    budget_mb = float(data.get("vram_budget_mb", 4096))
    seen_textures: dict[Path, tuple[int, int]] = {}
    room_vram_mb: dict[str, float] = {}
    room_luminances: list[tuple[str, float]] = []

    if data.get("style_bible_path"):
        sb_path = _resolve_asset(base_dir, data["style_bible_path"])
        sb_res = gate_style(
            argparse.Namespace(file=str(sb_path), base_dir=str(base_dir), strict=args.strict)
        )
        errors.extend(sb_res["errors"])
        warnings.extend(sb_res["warnings"])

    def check_image(
        raw_path: str,
        max_w: int,
        max_h: int,
        kind: str,
        *,
        require_alpha: bool = False,
        record_luminance_room: str | None = None,
    ) -> int:
        resolved = _resolve_asset(base_dir, raw_path)
        if args.strict and ("greybox" in raw_path.lower() or "placeholder" in raw_path.lower()):
            errors.append(f"[Strict] Greybox/placeholder path forbidden in --strict mode: {raw_path}")
        if not resolved.exists():
            errors.append(f"[Missing] {kind} image not found: {resolved}")
            return 0
        try:
            with Image.open(resolved) as im:
                w, h = im.size
                if w > max_w or h > max_h:
                    errors.append(
                        f"[VRAM] {kind} '{raw_path}' is {w}x{h}, exceeds limit {max_w}x{max_h}."
                    )
                if args.strict and require_alpha:
                    has_alpha_data = im.mode in ("RGBA", "LA") or ("transparency" in im.info)
                    if not has_alpha_data:
                        errors.append(
                            f"[Alpha] {kind} '{raw_path}' is {im.mode} with no transparency (must be RGBA/transparent PNG; run asset_ops.py prep-prop)."
                        )
                    else:
                        alpha_im = im if im.mode == "RGBA" else im.convert("RGBA")
                        min_a, _ = alpha_im.getchannel("A").getextrema()
                        if min_a >= 250:
                            errors.append(
                                f"[Alpha] {kind} '{raw_path}' has no transparent pixels (opaque box); remove background via asset_ops.py prep-prop."
                            )
                if record_luminance_room is not None:
                    lum = ImageStat.Stat(im.convert("L")).mean[0]
                    room_luminances.append((record_luminance_room, lum))
        except Exception as exc:
            errors.append(f"[Image] Cannot read {resolved}: {exc}")
            return 0
        seen_textures[resolved] = (w, h)
        return w * h * 4

    def check_audio_list(owner: str, entries: list[tuple[str, str]]) -> None:
        for a_kind, raw_a in entries:
            resolved_a = _resolve_asset(base_dir, raw_a)
            if not resolved_a.exists():
                msg = f"[Audio] Missing {a_kind} for {owner}: {resolved_a}"
                if args.strict:
                    errors.append(msg)
                else:
                    warnings.append(msg)
            elif args.strict and not args.skip_audio_probe:
                _, a_errs, a_warns = _probe_audio_strict(resolved_a, a_kind)
                errors.extend(a_errs)
                warnings.extend(a_warns)

    for room in data["rooms"]:
        rid = room["room_id"]
        layers = room["layers"]
        r_bytes = 0
        r_bytes += check_image(
            layers["bg"], 1920, 1080, f"{rid}.bg", record_luminance_room=rid
        )
        for raw in layers.get("mid", []):
            r_bytes += check_image(raw, 1024, 1024, f"{rid}.mid", require_alpha=True)
        for raw in layers.get("fg", []):
            r_bytes += check_image(raw, 1024, 1024, f"{rid}.fg", require_alpha=True)
        room_vram_mb[rid] = round(r_bytes / (1024 * 1024), 2)

        audio = room.get("audio", {})
        audio_paths: list[tuple[str, str]] = []
        if audio.get("ambience"):
            audio_paths.append(("ambience", audio["ambience"]))
        if audio.get("bgm"):
            audio_paths.append(("bgm", audio["bgm"]))
        for s in audio.get("sfx", []):
            audio_paths.append(("sfx", s))
        for st in audio.get("stingers", []):
            audio_paths.append(("stinger", st))
        for v in audio.get("voices", []):
            audio_paths.append(("voice", v))
        check_audio_list(rid, audio_paths)

    for item in data.get("items", []):
        iid = item["id"]
        check_image(item["icon"], 256, 256, f"item.{iid}.icon", require_alpha=True)
        if item.get("closeup_image"):
            check_image(item["closeup_image"], 1920, 1080, f"item.{iid}.closeup")
        if item.get("sfx_pickup"):
            check_audio_list(f"item.{iid}", [("sfx", item["sfx_pickup"])])

    for pz in data.get("puzzles", []):
        pid = pz["id"]
        check_image(pz["bg"], 1920, 1080, f"puzzle.{pid}.bg")
        for sp in pz.get("sprites", []):
            check_image(sp, 1024, 1024, f"puzzle.{pid}.sprite", require_alpha=True)
        check_audio_list(f"puzzle.{pid}", [("sfx", s) for s in pz.get("sfx", [])])

    ui = data.get("ui") or {}
    for cur_key in ("cursor_default", "cursor_inspect", "cursor_use"):
        if ui.get(cur_key):
            check_image(ui[cur_key], 128, 128, f"ui.{cur_key}", require_alpha=True)
    if ui.get("dialogue_frame"):
        check_image(ui["dialogue_frame"], 1920, 1080, "ui.dialogue_frame", require_alpha=True)
    if ui.get("font_vi"):
        font_path = _resolve_asset(base_dir, ui["font_vi"])
        if not font_path.exists():
            msg = f"[UI] Missing Vietnamese font file: {font_path}"
            if args.strict:
                errors.append(msg)
            else:
                warnings.append(msg)
        elif font_path.suffix.lower() not in (".ttf", ".otf", ".woff2", ".fnt"):
            warnings.append(f"[UI] Unexpected font extension for font_vi: {font_path.name}")

    if len(room_luminances) >= 2:
        median_lum = statistics.median(v for _, v in room_luminances)
        for rid, lum in room_luminances:
            if abs(lum - median_lum) > 65.0:
                warnings.append(
                    f"[StyleDrift] Room '{rid}' luminance ({lum:.1f}) deviates sharply from chapter median ({median_lum:.1f}); check color grading."
                )

    total_vram_bytes = sum(w * h * 4 for (w, h) in seen_textures.values())
    total_vram_mb = round(total_vram_bytes / (1024 * 1024), 2)
    peak_room_mb = max(room_vram_mb.values(), default=0.0)
    if total_vram_mb > budget_mb:
        errors.append(
            f"[VRAM] Estimated uncompressed RGBA footprint {total_vram_mb} MB exceeds budget {budget_mb} MB."
        )

    return {
        "passed": len(errors) == 0,
        "gate": "manifest",
        "strict": bool(args.strict),
        "chapter_id": data["chapter_id"],
        "unique_textures": len(seen_textures),
        "estimated_vram_mb": total_vram_mb,
        "peak_room_vram_mb": peak_room_mb,
        "errors": errors,
        "warnings": warnings,
    }


def _asset_href(path: Path, out_dir: Path) -> str:
    resolved = path.resolve()
    try:
        rel = os.path.relpath(resolved, out_dir.resolve()).replace("\\", "/")
        return quote(rel, safe="/")
    except ValueError:
        return resolved.as_uri()


def _audio_player_html(label: str, path: Path, out_dir: Path) -> str:
    if not path.exists():
        return f"<div class='aud missing'><span>{html.escape(label)}</span>: MISSING ({html.escape(path.name)})</div>"
    return (
        f"<div class='aud'>"
        f"<span class='aud-tag'>{html.escape(label)}</span> "
        f"<span class='aud-name'>{html.escape(path.name)}</span>"
        f"<audio controls preload='metadata' src='{html.escape(_asset_href(path, out_dir))}'></audio>"
        f"</div>"
    )


def gate_contact(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file).resolve()
    data, err = _load_json(path)
    if err:
        return {"passed": False, "gate": "contact", "errors": [err], "warnings": []}

    errors = _validate_schema(data, "scene_manifest")
    if errors:
        return {"passed": False, "gate": "contact", "errors": errors, "warnings": []}

    base_dir = Path(args.base_dir).resolve() if args.base_dir else path.parent
    out_html = Path(args.out).resolve() if args.out else (path.parent / "contact_sheet.html")
    out_dir = out_html.parent
    res_w = max(1, int(data["resolution"]["width"]))
    res_h = max(1, int(data["resolution"]["height"]))

    style_html = ""
    if data.get("style_bible_path"):
        sb_path = _resolve_asset(base_dir, data["style_bible_path"])
        sb_data, sb_err = _load_json(sb_path)
        if sb_data and not sb_err:
            swatches = "".join(
                f"<span class='swatch'><i style='background:{html.escape(hex_c)}'></i>{html.escape(k)} {html.escape(hex_c)}</span>"
                for k, hex_c in sb_data.get("palette", {}).items()
            )
            anchor_p = _resolve_asset(base_dir, sb_data.get("style_anchor_image", ""))
            anchor_img = (
                f"<img class='anchor' src='{html.escape(_asset_href(anchor_p, out_dir))}' alt='Style Anchor'/>"
                if anchor_p.exists()
                else "<p class='missing'>Missing style_anchor_image</p>"
            )
            negs = "".join(f"<li>{html.escape(r)}</li>" for r in sb_data.get("cultural_negative_rules", []))
            style_html = (
                f"<section class='card style-card'>"
                f"<h2>Style Bible Anchor: {html.escape(sb_data.get('project_id', ''))}</h2>"
                f"<p class='meta'>{html.escape(sb_data.get('art_direction', ''))} | {html.escape(sb_data.get('era_and_region', ''))}</p>"
                f"<div class='swatches'>{swatches}</div>"
                f"{anchor_img}"
                f"<details><summary>Cultural Negative Rules</summary><ul>{negs}</ul></details>"
                f"</section>"
            )

    cards: list[str] = []
    for room in data["rooms"]:
        bg_path = _resolve_asset(base_dir, room["layers"]["bg"])
        bg_src = _asset_href(bg_path, out_dir) if bg_path.exists() else ""
        if not bg_path.exists():
            errors.append(f"[Missing] Background not found for contact sheet: {bg_path}")

        hs_overlays = []
        for hs in room.get("hotspots", []):
            x, y, w, h = [float(v) for v in hs["rect"]]
            left_pct = (x / res_w) * 100.0
            top_pct = (y / res_h) * 100.0
            w_pct = (w / res_w) * 100.0
            h_pct = (h / res_h) * 100.0
            hs_label = hs["id"] + (f" -> {hs['target_step']}" if hs.get("target_step") else "")
            hs_overlays.append(
                f"<div class='hs-box' style='left:{left_pct:.2f}%;top:{top_pct:.2f}%;width:{w_pct:.2f}%;height:{h_pct:.2f}%;'>"
                f"<span>{html.escape(hs_label)}</span></div>"
            )

        sprite_tags = []
        for lk in ("mid", "fg"):
            for raw in room["layers"].get(lk, []):
                sp = _resolve_asset(base_dir, raw)
                if sp.exists():
                    sprite_tags.append(
                        f"<div class='sprite'><div class='checker'><img src='{html.escape(_asset_href(sp, out_dir))}'/></div>"
                        f"<span>[{lk}] {html.escape(sp.name)}</span></div>"
                    )
                else:
                    errors.append(f"[Missing] Sprite not found for contact sheet: {sp}")

        audio = room.get("audio", {})
        audio_players: list[str] = []
        if audio.get("ambience"):
            audio_players.append(_audio_player_html("ambience", _resolve_asset(base_dir, audio["ambience"]), out_dir))
        if audio.get("bgm"):
            audio_players.append(_audio_player_html("bgm", _resolve_asset(base_dir, audio["bgm"]), out_dir))
        for s in audio.get("sfx", []):
            audio_players.append(_audio_player_html("sfx", _resolve_asset(base_dir, s), out_dir))
        for st in audio.get("stingers", []):
            audio_players.append(_audio_player_html("stinger", _resolve_asset(base_dir, st), out_dir))
        for v in audio.get("voices", []):
            audio_players.append(_audio_player_html("voice", _resolve_asset(base_dir, v), out_dir))

        cards.append(
            f"<section class='card'>"
            f"<h2>{html.escape(room['room_id'])}</h2>"
            f"<p class='meta'>Scene: {html.escape(room['scene_path'])} | Hotspots: {len(room.get('hotspots', []))} | Audio cues: {len(audio_players)}</p>"
            f"<div class='stage'><img class='bg' src='{html.escape(bg_src)}' alt='{html.escape(room['room_id'])}'/>{''.join(hs_overlays)}</div>"
            f"<div class='sprites'>{''.join(sprite_tags)}</div>"
            f"<div class='audio-list'>{''.join(audio_players)}</div>"
            f"</section>"
        )

    items_html = ""
    if data.get("items"):
        item_tags = []
        for it in data["items"]:
            ip = _resolve_asset(base_dir, it["icon"])
            if ip.exists():
                item_tags.append(
                    f"<div class='sprite'><div class='checker'><img src='{html.escape(_asset_href(ip, out_dir))}'/></div>"
                    f"<span>{html.escape(it['id'])}</span></div>"
                )
            else:
                errors.append(f"[Missing] Item icon not found for contact sheet: {ip}")
        items_html = f"<section class='card'><h2>Inventory Items ({len(data['items'])})</h2><div class='sprites'>{''.join(item_tags)}</div></section>"

    puzzles_html = ""
    if data.get("puzzles"):
        pz_cards = []
        for pz in data["puzzles"]:
            pbg = _resolve_asset(base_dir, pz["bg"])
            pbg_tag = (
                f"<img class='bg' src='{html.escape(_asset_href(pbg, out_dir))}' alt='{html.escape(pz['id'])}'/>"
                if pbg.exists()
                else f"<p class='missing'>Missing puzzle bg: {html.escape(pbg.name)}</p>"
            )
            if not pbg.exists():
                errors.append(f"[Missing] Puzzle bg not found for contact sheet: {pbg}")
            psprites = []
            for raw_sp in pz.get("sprites", []):
                psp = _resolve_asset(base_dir, raw_sp)
                if psp.exists():
                    psprites.append(
                        f"<div class='sprite'><div class='checker'><img src='{html.escape(_asset_href(psp, out_dir))}'/></div>"
                        f"<span>{html.escape(psp.name)}</span></div>"
                    )
                else:
                    errors.append(f"[Missing] Puzzle sprite not found for contact sheet: {psp}")
            paudio = [_audio_player_html("sfx", _resolve_asset(base_dir, s), out_dir) for s in pz.get("sfx", [])]
            pz_cards.append(
                f"<section class='card'><h2>Puzzle: {html.escape(pz['id'])}</h2>"
                f"{pbg_tag}<div class='sprites'>{''.join(psprites)}</div>"
                f"<div class='audio-list'>{''.join(paudio)}</div></section>"
            )
        puzzles_html = "".join(pz_cards)

    ui_html = ""
    ui = data.get("ui") or {}
    if ui:
        ui_tags = []
        for k in ("cursor_default", "cursor_inspect", "cursor_use", "dialogue_frame"):
            if ui.get(k):
                up = _resolve_asset(base_dir, ui[k])
                if up.exists():
                    ui_tags.append(
                        f"<div class='sprite'><div class='checker'><img src='{html.escape(_asset_href(up, out_dir))}'/></div>"
                        f"<span>{html.escape(k)}</span></div>"
                    )
                else:
                    errors.append(f"[Missing] UI asset not found for contact sheet: {up}")
        font_note = f"<p class='meta'>Font VI: {html.escape(ui['font_vi'])}</p>" if ui.get("font_vi") else ""
        ui_html = f"<section class='card'><h2>UI &amp; Typography</h2>{font_note}<div class='sprites'>{''.join(ui_tags)}</div></section>"

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>folkstack Contact Sheet — {html.escape(data['chapter_id'])}</title>
<style>
body {{ background:#111318; color:#e6e9ef; font-family:system-ui,sans-serif; margin:24px; }}
h1 {{ margin-bottom:4px; }}
.sub {{ color:#9aa4b2; margin-bottom:16px; }}
.toolbar {{ margin-bottom:20px; }}
button {{ background:#2a3344; color:#e6e9ef; border:1px solid #485670; border-radius:6px; padding:8px 14px; cursor:pointer; }}
.card {{ background:#1a1e26; border:1px solid #2d3442; border-radius:8px; padding:16px; margin-bottom:20px; }}
.meta {{ color:#9aa4b2; font-size:13px; }}
.stage {{ position:relative; width:100%; max-width:960px; margin:12px 0; }}
img.bg, img.anchor {{ width:100%; max-width:960px; border:1px solid #394252; border-radius:4px; display:block; }}
.hs-box {{ position:absolute; border:2px solid #f5b946; background:rgba(245,185,70,0.14); box-sizing:border-box; pointer-events:none; }}
.hs-box span {{ background:rgba(17,19,24,0.85); color:#ffd882; font-size:11px; padding:1px 4px; display:inline-block; }}
body.hide-hs .hs-box {{ display:none; }}
.sprites {{ display:flex; flex-wrap:wrap; gap:12px; margin-top:10px; }}
.sprite {{ background:#12151b; border:1px solid #2d3442; padding:6px; border-radius:4px; text-align:center; font-size:12px; }}
.checker {{ background-image:linear-gradient(45deg,#252a34 25%,transparent 25%),linear-gradient(-45deg,#252a34 25%,transparent 25%),linear-gradient(45deg,transparent 75%,#252a34 75%),linear-gradient(-45deg,transparent 75%,#252a34 75%); background-size:16px 16px; background-position:0 0,0 8px,8px -8px,-8px 0; padding:4px; border-radius:3px; }}
.sprite img {{ max-width:128px; max-height:128px; display:block; margin:0 auto; }}
.audio-list {{ margin-top:12px; display:grid; gap:8px; max-width:960px; }}
.aud {{ display:flex; align-items:center; gap:10px; background:#12151b; border:1px solid #2d3442; border-radius:6px; padding:6px 10px; font-size:12px; }}
.aud-tag {{ background:#2d3748; color:#90cdf4; padding:2px 6px; border-radius:4px; text-transform:uppercase; font-weight:600; }}
.aud-name {{ min-width:180px; color:#cbd5e1; }}
.aud audio {{ height:30px; flex:1; }}
.missing {{ color:#f87171; }}
.swatches {{ display:flex; flex-wrap:wrap; gap:10px; margin:8px 0 12px; }}
.swatch {{ display:inline-flex; align-items:center; gap:6px; font-size:12px; background:#12151b; padding:4px 8px; border-radius:4px; border:1px solid #2d3442; }}
.swatch i {{ width:14px; height:14px; display:inline-block; border-radius:2px; border:1px solid #64748b; }}
</style>
</head>
<body>
<h1>HUMAN_GATE Contact Sheet: {html.escape(data['chapter_id'])}</h1>
<p class="sub">Target: {res_w}x{res_h} | VRAM Budget: {data.get('vram_budget_mb', 4096)} MB</p>
<div class="toolbar"><button onclick="document.body.classList.toggle('hide-hs')">Toggle Hotspot Rect Overlay</button></div>
{style_html}
{''.join(cards)}
{items_html}
{puzzles_html}
{ui_html}
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html_doc, encoding="utf-8")

    return {
        "passed": len(errors) == 0,
        "gate": "contact",
        "chapter_id": data["chapter_id"],
        "output_html": str(out_html),
        "room_count": len(data["rooms"]),
        "errors": errors,
        "warnings": [],
    }


def _hash_core_tree(core_dir: Path) -> dict[str, str]:
    hashes: dict[str, str] = {}
    for p in sorted(core_dir.rglob("*")):
        if p.is_file() and p.name != ".core_lock.json":
            rel = p.relative_to(core_dir).as_posix()
            hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return hashes


def gate_core_guard(args: argparse.Namespace) -> dict[str, Any]:
    root = Path(args.project_root)
    core_dir = root / "game" / "core"
    if not core_dir.exists():
        return {
            "passed": False,
            "gate": "core-guard",
            "errors": [f"[Missing] Frozen core directory not found: {core_dir}"],
            "warnings": [],
        }

    lock_file = core_dir / ".core_lock.json"
    current = _hash_core_tree(core_dir)

    if args.snapshot:
        lock_file.write_text(json.dumps(current, indent=2), encoding="utf-8")
        return {
            "passed": True,
            "gate": "core-guard",
            "mode": "snapshot",
            "locked_files": len(current),
            "lock_file": str(lock_file),
            "errors": [],
            "warnings": [],
        }

    errors: list[str] = []
    warnings: list[str] = []
    if lock_file.exists():
        expected = json.loads(lock_file.read_text(encoding="utf-8"))
        for rel, h in current.items():
            if rel not in expected:
                errors.append(f"[CoreGuard] Unapproved new file in game/core/: {rel}")
            elif expected[rel] != h:
                errors.append(f"[CoreGuard] Frozen core file modified: {rel}")
        for rel in expected:
            if rel not in current:
                errors.append(f"[CoreGuard] Frozen core file deleted: {rel}")
    else:
        warnings.append(
            "[CoreGuard] No .core_lock.json found; falling back to git status check. Run --snapshot after PB-01."
        )
        proc = subprocess.run(
            ["git", "status", "--porcelain", "--", "game/core"],
            cwd=str(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode == 0 and proc.stdout.strip():
            errors.append(
                f"[CoreGuard] Uncommitted changes in game/core/: {proc.stdout.strip()}"
            )

    return {
        "passed": len(errors) == 0,
        "gate": "core-guard",
        "mode": "verify",
        "core_files": len(current),
        "errors": errors,
        "warnings": warnings,
    }


def gate_qa(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file)
    data, err = _load_json(path)
    if err:
        return {"passed": False, "gate": "qa", "errors": [err], "warnings": []}

    errors = _validate_schema(data, "qa_verdict")
    if errors:
        return {"passed": False, "gate": "qa", "errors": errors, "warnings": []}

    if not data["headless"]:
        errors.append("[QA] Verdict must be produced by Godot --headless run.")
    if not data["passed"]:
        errors.append("[QA] qa_verdict.passed is false.")
    if not data["goal_flag_reached"]:
        errors.append("[QA] qa_verdict.goal_flag_reached is false.")
    if len(data["steps_executed"]) == 0:
        errors.append("[QA] Zero steps executed in QA run.")
    for e in data.get("errors", []):
        errors.append(f"[GodotQA] {e}")

    if args.require_visual:
        if not data.get("visual_checks_passed"):
            errors.append("[VisualQA] visual_checks_passed must be true when --require-visual is set.")
        shots = data.get("visual_screenshots", [])
        if not shots:
            errors.append("[VisualQA] visual_screenshots is empty; capture real Godot MCP screenshots.")
        else:
            base_dir = Path(args.base_dir) if args.base_dir else path.parent
            for s in shots:
                sp = _resolve_asset(base_dir, s)
                if not sp.exists():
                    errors.append(f"[VisualQA] Missing screenshot file: {sp}")

    return {
        "passed": len(errors) == 0,
        "gate": "qa",
        "chapter_id": data["chapter_id"],
        "steps_executed": len(data["steps_executed"]),
        "visual_screenshots": len(data.get("visual_screenshots", [])),
        "errors": errors,
        "warnings": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="check.py",
        description="folkstack deterministic 0-token gate runner",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_style = sub.add_parser("style", help="Validate style_bible.json, cultural negative rules & anchor art")
    p_style.add_argument("file")
    p_style.add_argument("--base-dir", default=None)
    p_style.add_argument("--strict", action="store_true")

    p_bible = sub.add_parser("bible", help="Validate chapter_bible.json")
    p_bible.add_argument("file")

    p_dag = sub.add_parser("dag", help="Validate puzzle_graph.json & detect deadlocks")
    p_dag.add_argument("file")

    p_gb = sub.add_parser("greybox", help="Generate greybox PNG placeholders from scene_manifest.json")
    p_gb.add_argument("file")
    p_gb.add_argument("--out-dir", default=None)
    p_gb.add_argument("--force", action="store_true")

    p_man = sub.add_parser("manifest", help="Validate scene_manifest.json, VRAM, alpha & audio quality")
    p_man.add_argument("file")
    p_man.add_argument("--base-dir", default=None)
    p_man.add_argument("--strict", action="store_true")
    p_man.add_argument("--skip-audio-probe", action="store_true")

    p_con = sub.add_parser("contact", help="Generate interactive HUMAN_GATE contact_sheet.html (overlays + audio)")
    p_con.add_argument("file")
    p_con.add_argument("--base-dir", default=None)
    p_con.add_argument("--out", default=None)

    p_cg = sub.add_parser("core-guard", help="Verify frozen game/core/ integrity")
    p_cg.add_argument("project_root")
    p_cg.add_argument("--snapshot", action="store_true")

    p_qa = sub.add_parser("qa", help="Validate headless & visual Godot qa_verdict.json")
    p_qa.add_argument("file")
    p_qa.add_argument("--base-dir", default=None)
    p_qa.add_argument("--require-visual", action="store_true")

    args = parser.parse_args()
    dispatch = {
        "style": gate_style,
        "bible": gate_bible,
        "dag": gate_dag,
        "greybox": gate_greybox,
        "manifest": gate_manifest,
        "contact": gate_contact,
        "core-guard": gate_core_guard,
        "qa": gate_qa,
    }
    result = dispatch[args.command](args)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
