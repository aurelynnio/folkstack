# /// script
# requires-python = ">=3.11"
# dependencies = ["jsonschema>=4.23", "pillow>=10.4"]
# ///

import argparse
import hashlib
import html
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from PIL import Image, ImageDraw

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


def _draw_greybox_bg(target: Path, room: dict[str, Any], width: int, height: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (width, height), (26, 29, 36, 255))
    draw = ImageDraw.Draw(img)
    for x in range(0, width, 120):
        draw.line([(x, 0), (x, height)], fill=(42, 47, 58, 255), width=1)
    for y in range(0, height, 120):
        draw.line([(0, y), (width, y)], fill=(42, 47, 58, 255), width=1)
    draw.rectangle([(8, 8), (width - 9, height - 9)], outline=(120, 140, 170, 255), width=3)
    draw.text((32, 28), f"GREYBOX ROOM: {room['room_id']} ({width}x{height})", fill=(220, 228, 240, 255))
    for hs in room.get("hotspots", []):
        x, y, w, h = [int(v) for v in hs["rect"]]
        draw.rectangle([(x, y), (x + w, y + h)], outline=(235, 175, 75, 255), width=3)
        label = hs["id"]
        if hs.get("target_step"):
            label += f" -> {hs['target_step']}"
        draw.text((x + 6, y + 6), label, fill=(255, 215, 130, 255))
    img.save(target, format="PNG")


def _draw_greybox_prop(target: Path, label: str, size: int = 256) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", (size, size), (58, 65, 82, 220))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(4, 4), (size - 5, size - 5)], outline=(180, 195, 220, 255), width=2)
    draw.text((16, size // 2 - 8), f"GREYBOX\n{label}", fill=(240, 244, 250, 255))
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

    for room in data["rooms"]:
        bg_path = _resolve_asset(base_dir, room["layers"]["bg"])
        if args.force or not bg_path.exists():
            _draw_greybox_bg(bg_path, room, width, height)
            generated.append(str(bg_path))
        else:
            skipped.append(str(bg_path))

        for layer_key in ("mid", "fg"):
            for raw in room["layers"].get(layer_key, []):
                prop_path = _resolve_asset(base_dir, raw)
                if args.force or not prop_path.exists():
                    _draw_greybox_prop(prop_path, f"{room['room_id']}:{prop_path.stem}")
                    generated.append(str(prop_path))
                else:
                    skipped.append(str(prop_path))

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

    def check_image(raw_path: str, max_w: int, max_h: int, kind: str) -> None:
        resolved = _resolve_asset(base_dir, raw_path)
        if args.strict and ("greybox" in raw_path.lower() or "placeholder" in raw_path.lower()):
            errors.append(f"[Strict] Greybox/placeholder path forbidden in --strict mode: {raw_path}")
        if not resolved.exists():
            errors.append(f"[Missing] {kind} image not found: {resolved}")
            return
        try:
            with Image.open(resolved) as im:
                w, h = im.size
        except Exception as exc:
            errors.append(f"[Image] Cannot read {resolved}: {exc}")
            return
        if w > max_w or h > max_h:
            errors.append(
                f"[VRAM] {kind} '{raw_path}' is {w}x{h}, exceeds limit {max_w}x{max_h}."
            )
        seen_textures[resolved] = (w, h)

    for room in data["rooms"]:
        layers = room["layers"]
        check_image(layers["bg"], 1920, 1080, f"{room['room_id']}.bg")
        for raw in layers.get("mid", []):
            check_image(raw, 1024, 1024, f"{room['room_id']}.mid")
        for raw in layers.get("fg", []):
            check_image(raw, 1024, 1024, f"{room['room_id']}.fg")

        audio = room.get("audio", {})
        audio_paths = []
        if audio.get("ambience"):
            audio_paths.append(("ambience", audio["ambience"]))
        for s in audio.get("sfx", []):
            audio_paths.append(("sfx", s))
        for st in audio.get("stingers", []):
            audio_paths.append(("stinger", st))

        for a_kind, raw_a in audio_paths:
            resolved_a = _resolve_asset(base_dir, raw_a)
            if not resolved_a.exists():
                msg = f"[Audio] Missing {a_kind} for {room['room_id']}: {resolved_a}"
                if args.strict:
                    errors.append(msg)
                else:
                    warnings.append(msg)

    total_vram_bytes = sum(w * h * 4 for (w, h) in seen_textures.values())
    total_vram_mb = round(total_vram_bytes / (1024 * 1024), 2)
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
        "errors": errors,
        "warnings": warnings,
    }


def gate_contact(args: argparse.Namespace) -> dict[str, Any]:
    path = Path(args.file)
    data, err = _load_json(path)
    if err:
        return {"passed": False, "gate": "contact", "errors": [err], "warnings": []}

    errors = _validate_schema(data, "scene_manifest")
    if errors:
        return {"passed": False, "gate": "contact", "errors": errors, "warnings": []}

    base_dir = Path(args.base_dir) if args.base_dir else path.parent
    out_html = Path(args.out) if args.out else (path.parent / "contact_sheet.html")
    cards: list[str] = []

    for room in data["rooms"]:
        bg_path = _resolve_asset(base_dir, room["layers"]["bg"])
        bg_src = bg_path.as_uri() if bg_path.exists() else ""
        if not bg_path.exists():
            errors.append(f"[Missing] Background not found for contact sheet: {bg_path}")

        sprite_tags = []
        for lk in ("mid", "fg"):
            for raw in room["layers"].get(lk, []):
                sp = _resolve_asset(base_dir, raw)
                if sp.exists():
                    sprite_tags.append(
                        f"<div class='sprite'><img src='{html.escape(sp.as_uri())}'/><span>{html.escape(sp.name)}</span></div>"
                    )
                else:
                    errors.append(f"[Missing] Sprite not found for contact sheet: {sp}")

        audio = room.get("audio", {})
        audio_summary = html.escape(
            f"ambience={audio.get('ambience', '-')} | sfx={len(audio.get('sfx', []))} | stingers={len(audio.get('stingers', []))}"
        )
        cards.append(
            f"<section class='card'>"
            f"<h2>{html.escape(room['room_id'])}</h2>"
            f"<p class='meta'>Scene: {html.escape(room['scene_path'])} | Hotspots: {len(room.get('hotspots', []))} | {audio_summary}</p>"
            f"<img class='bg' src='{html.escape(bg_src)}' alt='{html.escape(room['room_id'])}'/>"
            f"<div class='sprites'>{''.join(sprite_tags)}</div>"
            f"</section>"
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>folkstack Contact Sheet — {html.escape(data['chapter_id'])}</title>
<style>
body {{ background:#111318; color:#e6e9ef; font-family:system-ui,sans-serif; margin:24px; }}
h1 {{ margin-bottom:4px; }}
.sub {{ color:#9aa4b2; margin-bottom:24px; }}
.card {{ background:#1a1e26; border:1px solid #2d3442; border-radius:8px; padding:16px; margin-bottom:20px; }}
.meta {{ color:#9aa4b2; font-size:13px; }}
img.bg {{ width:100%; max-width:960px; border:1px solid #394252; border-radius:4px; display:block; margin:12px 0; }}
.sprites {{ display:flex; flex-wrap:wrap; gap:12px; }}
.sprite {{ background:#12151b; border:1px solid #2d3442; padding:6px; border-radius:4px; text-align:center; font-size:12px; }}
.sprite img {{ max-width:128px; max-height:128px; display:block; margin:0 auto 4px; }}
</style>
</head>
<body>
<h1>HUMAN_GATE Contact Sheet: {html.escape(data['chapter_id'])}</h1>
<p class="sub">Target: {data['resolution']['width']}x{data['resolution']['height']} | VRAM Budget: {data.get('vram_budget_mb', 4096)} MB</p>
{''.join(cards)}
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

    return {
        "passed": len(errors) == 0,
        "gate": "qa",
        "chapter_id": data["chapter_id"],
        "steps_executed": len(data["steps_executed"]),
        "errors": errors,
        "warnings": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="check.py",
        description="folkstack deterministic 0-token gate runner",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_bible = sub.add_parser("bible", help="Validate chapter_bible.json")
    p_bible.add_argument("file")

    p_dag = sub.add_parser("dag", help="Validate puzzle_graph.json & detect deadlocks")
    p_dag.add_argument("file")

    p_gb = sub.add_parser("greybox", help="Generate greybox PNG placeholders from scene_manifest.json")
    p_gb.add_argument("file")
    p_gb.add_argument("--out-dir", default=None)
    p_gb.add_argument("--force", action="store_true")

    p_man = sub.add_parser("manifest", help="Validate scene_manifest.json, VRAM bounds, & assets")
    p_man.add_argument("file")
    p_man.add_argument("--base-dir", default=None)
    p_man.add_argument("--strict", action="store_true")

    p_con = sub.add_parser("contact", help="Generate HUMAN_GATE contact_sheet.html")
    p_con.add_argument("file")
    p_con.add_argument("--base-dir", default=None)
    p_con.add_argument("--out", default=None)

    p_cg = sub.add_parser("core-guard", help="Verify frozen game/core/ integrity")
    p_cg.add_argument("project_root")
    p_cg.add_argument("--snapshot", action="store_true")

    p_qa = sub.add_parser("qa", help="Validate headless Godot qa_verdict.json")
    p_qa.add_argument("file")

    args = parser.parse_args()
    dispatch = {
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
