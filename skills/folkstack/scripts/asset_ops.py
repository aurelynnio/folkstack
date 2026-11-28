# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=10.4"]
# ///

"""folkstack deterministic image & audio post-processing pipeline."""

import argparse
from collections import deque
import json
import math
from pathlib import Path
import random
import re
import shutil
import subprocess
import sys
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageOps, ImageStat

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def _load_json(path: Path) -> tuple[Any | None, str | None]:
    if not path.exists():
        return None, f"[IO] File not found: {path}"
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except json.JSONDecodeError as exc:
        return None, f"[JSON] Parse error in {path.name}: {exc}"


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    cleaned = hex_str.lstrip("#")
    return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def _load_color_grade(style_path: str | None) -> tuple[dict[str, Any], str | None]:
    if not style_path:
        return {}, None
    data, err = _load_json(Path(style_path))
    if err:
        return {}, err
    return data.get("color_grade", {}), None


def _apply_color_grade(
    img: Image.Image,
    grade: dict[str, Any],
    *,
    apply_vignette: bool = True,
    apply_grain: bool = True,
    seed: int = 42,
) -> Image.Image:
    if not grade:
        return img

    has_alpha = img.mode == "RGBA"
    alpha = img.getchannel("A") if has_alpha else None
    rgb = img.convert("RGB")

    sat = float(grade.get("saturation", 1.0))
    if abs(sat - 1.0) > 1e-3:
        rgb = ImageEnhance.Color(rgb).enhance(sat)

    con = float(grade.get("contrast", 1.0))
    if abs(con - 1.0) > 1e-3:
        rgb = ImageEnhance.Contrast(rgb).enhance(con)

    bri = float(grade.get("brightness", 1.0))
    if abs(bri - 1.0) > 1e-3:
        rgb = ImageEnhance.Brightness(rgb).enhance(bri)

    tint_hex = grade.get("tint_hex")
    tint_strength = float(grade.get("tint_strength", 0.0))
    if tint_hex and tint_strength > 1e-3:
        tint_layer = Image.new("RGB", rgb.size, _hex_to_rgb(tint_hex))
        rgb = Image.blend(rgb, tint_layer, min(max(tint_strength, 0.0), 0.5))

    vig_strength = float(grade.get("vignette_strength", 0.0)) if apply_vignette else 0.0
    if vig_strength > 1e-3:
        mw, mh = 192, 108
        mask_data = bytearray(mw * mh)
        cx, cy = (mw - 1) / 2.0, (mh - 1) / 2.0
        for y in range(mh):
            dy = (y - cy) / cy
            for x in range(mw):
                dx = (x - cx) / cx
                dist = math.hypot(dx, dy)
                factor = max(0.0, min(1.0, (dist - 0.55) / 0.85))
                dark = int(255 * (1.0 - vig_strength * (factor * factor)))
                mask_data[y * mw + x] = max(0, min(255, dark))
        mask = Image.frombytes("L", (mw, mh), bytes(mask_data)).resize(
            rgb.size, Image.Resampling.BICUBIC
        )
        black = Image.new("RGB", rgb.size, (0, 0, 0))
        rgb = Image.composite(rgb, black, mask)

    grain_strength = float(grade.get("grain_strength", 0.0)) if apply_grain else 0.0
    if grain_strength > 1e-3:
        rng = random.Random(seed)
        tw, th = 128, 128
        tile_bytes = bytes(rng.randint(0, 255) for _ in range(tw * th))
        tile = Image.frombytes("L", (tw, th), tile_bytes)
        noise = Image.new("L", rgb.size)
        for oy in range(0, rgb.size[1], th):
            for ox in range(0, rgb.size[0], tw):
                noise.paste(tile, (ox, oy))
        noise_rgb = Image.merge("RGB", (noise, noise, noise))
        rgb = Image.blend(rgb, noise_rgb, min(max(grain_strength, 0.0), 0.15))

    if has_alpha and alpha is not None:
        out = rgb.convert("RGBA")
        out.putalpha(alpha)
        return out
    return rgb


def _image_metrics(img: Image.Image) -> dict[str, Any]:
    rgb = img.convert("RGB")
    lum = ImageStat.Stat(rgb.convert("L")).mean[0]
    hsv = rgb.convert("HSV")
    sat = ImageStat.Stat(hsv.getchannel("S")).mean[0]
    metrics: dict[str, Any] = {
        "width": img.size[0],
        "height": img.size[1],
        "mode": img.mode,
        "mean_luminance": round(lum, 2),
        "mean_saturation": round(sat, 2),
    }
    if img.mode == "RGBA":
        hist = img.getchannel("A").histogram()
        total = img.size[0] * img.size[1]
        transparent = sum(hist[:128])
        metrics["transparent_ratio"] = round(transparent / max(total, 1), 4)
    return metrics


def cmd_prep_layout(args: argparse.Namespace) -> dict[str, Any]:
    manifest_path = Path(args.manifest)
    data, err = _load_json(manifest_path)
    if err:
        return {"passed": False, "op": "prep-layout", "errors": [err]}

    room = next((r for r in data.get("rooms", []) if r.get("room_id") == args.room), None)
    if room is None:
        return {
            "passed": False,
            "op": "prep-layout",
            "errors": [f"[Layout] Room '{args.room}' not found in {manifest_path.name}"],
        }

    width = int(data["resolution"]["width"])
    height = int(data["resolution"]["height"])
    out_path = (
        Path(args.out)
        if args.out
        else manifest_path.parent / "layouts" / f"{args.room}_layout_guide.png"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new("RGBA", (width, height), (18, 20, 26, 255))
    draw = ImageDraw.Draw(img)

    horizon_y = int(height * 0.48)
    draw.line([(0, horizon_y), (width, horizon_y)], fill=(70, 95, 130, 255), width=2)
    draw.text((20, horizon_y - 20), "HORIZON / EYE LINE", fill=(110, 145, 190, 255))
    for frac in (1 / 3, 2 / 3):
        gx = int(width * frac)
        draw.line([(gx, 0), (gx, height)], fill=(45, 52, 68, 255), width=1)

    hud_y = int(height * 0.85)
    draw.rectangle([(0, hud_y), (width, height)], fill=(28, 22, 26, 255))
    draw.line([(0, hud_y), (width, hud_y)], fill=(180, 80, 90, 255), width=2)
    draw.text(
        (24, hud_y + 12),
        "HUD SAFE ZONE (DialogueBox / InventoryUI - keep interactive props above this line)",
        fill=(220, 130, 140, 255),
    )

    draw.rectangle([(6, 6), (width - 7, height - 7)], outline=(120, 140, 170, 255), width=3)
    draw.text(
        (24, 18),
        f"LAYOUT GUIDE: {room['room_id']} ({width}x{height}) | Align final BG objects to these exact rectangles",
        fill=(235, 240, 248, 255),
    )

    palette = [
        (245, 185, 70, 255),
        (110, 215, 180, 255),
        (235, 125, 110, 255),
        (150, 175, 250, 255),
    ]
    errors: list[str] = []
    for idx, hs in enumerate(room.get("hotspots", []), start=1):
        x, y, w, h = [int(v) for v in hs["rect"]]
        if w <= 0 or h <= 0:
            errors.append(f"[Layout] Hotspot '{hs['id']}' has non-positive size ({w}x{h}).")
            continue
        col = palette[(idx - 1) % len(palette)]
        draw.rectangle(
            [(x, y), (x + w, y + h)],
            fill=(col[0] // 5, col[1] // 5, col[2] // 5, 255),
            outline=col,
            width=4,
        )
        label = f"[{idx}] {hs['id']}"
        if hs.get("target_step"):
            label += f" ({hs['target_step']})"
        draw.text((x + 10, y + 10), label, fill=col)

    if errors:
        return {"passed": False, "op": "prep-layout", "room_id": args.room, "errors": errors}

    img.save(out_path, format="PNG")
    return {
        "passed": True,
        "op": "prep-layout",
        "room_id": args.room,
        "hotspot_count": len(room.get("hotspots", [])),
        "output": str(out_path),
        "errors": [],
    }


def cmd_prep_bg(args: argparse.Namespace) -> dict[str, Any]:
    src = Path(args.input)
    dst = Path(args.output)
    if not src.exists():
        return {"passed": False, "op": "prep-bg", "errors": [f"[IO] Input not found: {src}"]}

    grade, err = _load_color_grade(args.style)
    if err:
        return {"passed": False, "op": "prep-bg", "errors": [err]}

    target_w = min(int(args.width), 1920)
    target_h = min(int(args.height), 1080)

    with Image.open(src) as im:
        fitted = ImageOps.fit(
            im.convert("RGB"),
            (target_w, target_h),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        graded = _apply_color_grade(
            fitted,
            grade,
            apply_vignette=not args.no_vignette,
            apply_grain=not args.no_grain,
            seed=args.seed,
        )
        dst.parent.mkdir(parents=True, exist_ok=True)
        graded.save(dst, format="PNG", optimize=True)
        metrics = _image_metrics(graded)

    return {
        "passed": True,
        "op": "prep-bg",
        "input": str(src),
        "output": str(dst),
        "style_applied": bool(grade),
        "metrics": metrics,
        "errors": [],
    }


def _color_dist(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def _flood_remove_bg(img: Image.Image, mode: str, tolerance: float) -> tuple[Image.Image, bool]:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    if mode == "none":
        return rgba, False

    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
    if mode == "auto" and all(c[3] < 20 for c in corners):
        return rgba, False

    fixed_keys = {
        "white": (255, 255, 255),
        "black": (0, 0, 0),
        "magenta": (255, 0, 255),
        "green": (0, 255, 0),
    }
    if mode in fixed_keys:
        key_rgb = fixed_keys[mode]
    else:
        rs = sorted(c[0] for c in corners)
        gs = sorted(c[1] for c in corners)
        bs = sorted(c[2] for c in corners)
        key_rgb = (rs[len(rs) // 2], gs[len(gs) // 2], bs[len(bs) // 2])

    visited = bytearray(w * h)
    removed = bytearray(w * h)
    q: deque[tuple[int, int]] = deque()

    def try_seed(x: int, y: int) -> None:
        idx = y * w + x
        if visited[idx]:
            return
        r, g, b, a = px[x, y]
        if a < 20 or _color_dist((r, g, b), key_rgb) <= tolerance:
            visited[idx] = 1
            q.append((x, y))

    for x in range(w):
        try_seed(x, 0)
        try_seed(x, h - 1)
    for y in range(h):
        try_seed(0, y)
        try_seed(w - 1, y)

    while q:
        x, y = q.popleft()
        idx = y * w + x
        removed[idx] = 1
        px[x, y] = (0, 0, 0, 0)
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                nidx = ny * w + nx
                if not visited[nidx]:
                    r, g, b, a = px[nx, ny]
                    if a < 20 or _color_dist((r, g, b), key_rgb) <= tolerance:
                        visited[nidx] = 1
                        q.append((nx, ny))

    soft_tol = tolerance * 1.7
    for y in range(h):
        for x in range(w):
            idx = y * w + x
            if removed[idx]:
                continue
            touches_bg = False
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < w and 0 <= ny < h and removed[ny * w + nx]:
                    touches_bg = True
                    break
            if touches_bg:
                r, g, b, a = px[x, y]
                dist = _color_dist((r, g, b), key_rgb)
                if dist < soft_tol:
                    ratio = max(
                        0.0,
                        min(1.0, (dist - tolerance * 0.7) / max(soft_tol - tolerance * 0.7, 1.0)),
                    )
                    px[x, y] = (r, g, b, int(a * ratio))

    return rgba, True


def cmd_prep_prop(args: argparse.Namespace) -> dict[str, Any]:
    src = Path(args.input)
    dst = Path(args.output)
    if not src.exists():
        return {"passed": False, "op": "prep-prop", "errors": [f"[IO] Input not found: {src}"]}

    grade, err = _load_color_grade(args.style)
    if err:
        return {"passed": False, "op": "prep-prop", "errors": [err]}

    # Allow up to 1920 for RGBA UI frames (dialogue_frame); default 1024 for room props
    max_size = max(16, min(int(args.max_size), 1920))
    pad = max(0, int(args.pad))

    with Image.open(src) as im:
        rgba, bg_removed = _flood_remove_bg(im, args.remove_bg, float(args.tolerance))

        bbox = rgba.getchannel("A").getbbox()
        if bbox is None:
            return {
                "passed": False,
                "op": "prep-prop",
                "input": str(src),
                "errors": [
                    "[Alpha] Background removal erased 100% of pixels (empty sprite); lower --tolerance or pass --remove-bg none."
                ],
            }

        x0, y0, x1, y1 = bbox
        cropped = rgba.crop((x0, y0, x1, y1))
        if pad > 0:
            padded = Image.new(
                "RGBA", (cropped.width + pad * 2, cropped.height + pad * 2), (0, 0, 0, 0)
            )
            padded.paste(cropped, (pad, pad))
            rgba = padded
        else:
            rgba = cropped

        if rgba.width > max_size or rgba.height > max_size:
            rgba.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)

        graded = _apply_color_grade(
            rgba,
            grade,
            apply_vignette=False,
            apply_grain=False,
        )
        dst.parent.mkdir(parents=True, exist_ok=True)
        graded.save(dst, format="PNG", optimize=True)
        metrics = _image_metrics(graded)

    return {
        "passed": True,
        "op": "prep-prop",
        "input": str(src),
        "output": str(dst),
        "bg_removed": bg_removed,
        "style_applied": bool(grade),
        "metrics": metrics,
        "errors": [],
    }


def _probe_audio(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None, "[Tool] ffprobe not found on PATH."
    proc = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "a:0",
            "-show_entries",
            "format=duration,format_name:stream=codec_name,sample_rate,channels",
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
        return None, f"[ffprobe] Failed on {path.name}: {proc.stderr.strip()}"
    payload = json.loads(proc.stdout)
    streams = payload.get("streams") or []
    if not streams:
        return None, f"[Audio] No audio stream found in {path.name}."
    stream = streams[0]
    fmt = payload.get("format") or {}
    return {
        "duration": round(float(fmt.get("duration", 0.0) or 0.0), 3),
        "codec": stream.get("codec_name", ""),
        "sample_rate": int(stream.get("sample_rate", 0) or 0),
        "channels": int(stream.get("channels", 0) or 0),
    }, None


def _measure_max_volume_db(path: Path) -> float | None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    proc = subprocess.run(
        [ffmpeg, "-i", str(path), "-vn", "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    match = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", proc.stderr)
    return float(match.group(1)) if match else None


def cmd_prep_audio(args: argparse.Namespace) -> dict[str, Any]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"passed": False, "op": "prep-audio", "errors": ["[Tool] ffmpeg not found on PATH."]}

    src = Path(args.input)
    dst = Path(args.output)
    if not src.exists():
        return {"passed": False, "op": "prep-audio", "errors": [f"[IO] Input not found: {src}"]}

    in_meta, err = _probe_audio(src)
    if err or in_meta is None:
        return {"passed": False, "op": "prep-audio", "errors": [err or "[ffprobe] Unknown error"]}

    kind = args.kind
    default_lufs = {
        "sfx": -14.0,
        "stinger": -14.0,
        "ambience": -22.0,
        "bgm": -18.0,
        "voice": -16.0,
    }
    target_lufs = float(args.lufs) if args.lufs is not None else default_lufs[kind]
    crossfade = max(0.2, float(args.crossfade))
    seamless_applied = False
    warnings: list[str] = []

    dst.parent.mkdir(parents=True, exist_ok=True)
    ext = dst.suffix.lower()

    if kind == "sfx" and ext != ".wav":
        warnings.append("[Format] Recommended format for short SFX in Godot is .wav (zero decode latency).")
    if kind in ("ambience", "bgm") and ext != ".ogg":
        warnings.append("[Format] Recommended format for ambience/BGM loops in Godot is .ogg.")

    # Always strip embedded video/cover-art streams (-vn) so Godot gets pure audio
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn"]

    if kind == "sfx":
        # Normalize BEFORE silence trim so quiet raw recordings are never erased
        af = (
            f"loudnorm=I={target_lufs}:TP=-1.5:LRA=9,"
            "silenceremove=start_periods=1:start_silence=0.01:start_threshold=-45dB,"
            "areverse,silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,areverse"
        )
        cmd += ["-af", af, "-ar", "44100"]
    elif kind == "stinger":
        af = (
            f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11,"
            "silenceremove=start_periods=1:start_silence=0.02:start_threshold=-50dB"
        )
        cmd += ["-af", af, "-ar", "44100"]
    elif kind == "ambience":
        dur = in_meta["duration"]
        if dur >= crossfade * 2.2:
            cut = round(dur - crossfade, 4)
            fc = (
                f"[0:a]asplit=2[a1][a2];"
                f"[a1]atrim=start=0:end={cut},asetpts=PTS-STARTPTS,"
                f"afade=t=in:st=0:d={crossfade}:curve=tri[head];"
                f"[a2]atrim=start={cut}:end={dur},asetpts=PTS-STARTPTS,"
                f"afade=t=out:st=0:d={crossfade}:curve=tri,apad=whole_dur={cut}[tail];"
                f"[head][tail]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                f"loudnorm=I={target_lufs}:TP=-2.0:LRA=11[out]"
            )
            cmd += ["-filter_complex", fc, "-map", "[out]", "-ar", "44100"]
            seamless_applied = True
        else:
            warnings.append(
                f"[Loop] Input duration ({dur}s) too short for {crossfade}s seamless crossfade; normalized without loop splice."
            )
            cmd += ["-af", f"loudnorm=I={target_lufs}:TP=-2.0:LRA=11", "-ar", "44100"]
    elif kind == "bgm":
        cmd += ["-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11", "-ar", "44100"]
    elif kind == "voice":
        eq = (
            "highpass=f=180,lowpass=f=4500,aecho=0.8:0.7:45:0.18"
            if args.vintage_voice
            else "highpass=f=100,lowpass=f=10000"
        )
        af = (
            f"{eq},loudnorm=I={target_lufs}:TP=-1.5:LRA=9,"
            "silenceremove=start_periods=1:start_silence=0.02:start_threshold=-45dB,"
            "areverse,silenceremove=start_periods=1:start_silence=0.03:start_threshold=-45dB,areverse"
        )
        cmd += ["-af", af, "-ar", "44100"]

    if ext == ".wav":
        cmd += ["-c:a", "pcm_s16le", str(dst)]
    elif ext == ".ogg":
        cmd += ["-c:a", "libvorbis", "-q:a", "5", str(dst)]
    else:
        cmd += [str(dst)]

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        return {
            "passed": False,
            "op": "prep-audio",
            "errors": [f"[ffmpeg] Processing failed: {proc.stderr.strip()}"],
        }

    out_meta, out_err = _probe_audio(dst)
    if out_err or out_meta is None:
        return {"passed": False, "op": "prep-audio", "errors": [out_err or "[ffprobe] Output probe failed"]}

    max_db = _measure_max_volume_db(dst)
    if out_meta["duration"] <= 0.05 or max_db is None or max_db < -55.0:
        return {
            "passed": False,
            "op": "prep-audio",
            "kind": kind,
            "output": str(dst),
            "output_duration_sec": out_meta["duration"],
            "max_volume_db": max_db,
            "errors": [
                f"[Audio] Processed output is empty or silent (duration={out_meta['duration']}s, max_db={max_db})."
            ],
        }

    if kind == "sfx" and out_meta["duration"] > 2.5:
        warnings.append(
            f"[Duration] Processed SFX is {out_meta['duration']}s (> 2.5s); verify it is a crisp one-shot."
        )

    return {
        "passed": True,
        "op": "prep-audio",
        "kind": kind,
        "input": str(src),
        "output": str(dst),
        "input_duration_sec": in_meta["duration"],
        "output_duration_sec": out_meta["duration"],
        "codec": out_meta["codec"],
        "sample_rate": out_meta["sample_rate"],
        "max_volume_db": max_db,
        "seamless_loop_applied": seamless_applied,
        "warnings": warnings,
        "errors": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="asset_ops.py",
        description="folkstack deterministic art & audio post-processing CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_lay = sub.add_parser("prep-layout", help="Generate 1920x1080 hotspot layout conditioning guide for AI/art BG")
    p_lay.add_argument("manifest", help="Path to scene_manifest.json")
    p_lay.add_argument("--room", required=True, help="Target room_id (e.g. rm_courtyard)")
    p_lay.add_argument("--out", default=None, help="Output PNG path")

    p_bg = sub.add_parser("prep-bg", help="Crop/resize room BG to <=1920x1080 and apply unified style_bible color grade")
    p_bg.add_argument("input")
    p_bg.add_argument("output")
    p_bg.add_argument("--style", default=None, help="Path to style_bible.json")
    p_bg.add_argument("--width", type=int, default=1920)
    p_bg.add_argument("--height", type=int, default=1080)
    p_bg.add_argument("--seed", type=int, default=42)
    p_bg.add_argument("--no-vignette", action="store_true")
    p_bg.add_argument("--no-grain", action="store_true")

    p_prop = sub.add_parser("prep-prop", help="Flood-fill remove BG, defringe, trim, scale <=max-size RGBA, and grade")
    p_prop.add_argument("input")
    p_prop.add_argument("output")
    p_prop.add_argument("--style", default=None, help="Path to style_bible.json")
    p_prop.add_argument("--max-size", type=int, default=1024, help="Max dimension (up to 1920 for RGBA UI frames)")
    p_prop.add_argument(
        "--remove-bg",
        choices=["auto", "white", "black", "magenta", "green", "none"],
        default="auto",
    )
    p_prop.add_argument("--tolerance", type=float, default=30.0)
    p_prop.add_argument("--pad", type=int, default=4)

    p_aud = sub.add_parser("prep-audio", help="Trim silence, normalize LUFS, build seamless ambience loops via ffmpeg")
    p_aud.add_argument("input")
    p_aud.add_argument("output")
    p_aud.add_argument("--kind", choices=["sfx", "ambience", "stinger", "bgm", "voice"], required=True)
    p_aud.add_argument("--crossfade", type=float, default=1.5)
    p_aud.add_argument("--lufs", type=float, default=None)
    p_aud.add_argument("--vintage-voice", action="store_true")

    args = parser.parse_args()
    dispatch = {
        "prep-layout": cmd_prep_layout,
        "prep-bg": cmd_prep_bg,
        "prep-prop": cmd_prep_prop,
        "prep-audio": cmd_prep_audio,
    }
    result = dispatch[args.command](args)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
