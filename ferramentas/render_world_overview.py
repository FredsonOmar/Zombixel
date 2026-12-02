"""Export real Godot layout in a minimal fixture, render and verify a diagnostic.

python ferramentas/render_world_overview.py --generate --godot "C:/.../Godot.exe"
No production scene, user data, full regression or streaming renderer is loaded.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/validation/world-overview"
FIXTURE = ROOT / ".regression/state/world-overview"
INK = "#24352d"
MUTED = "#56645d"
PAPER = "#f5f3eb"
WATER = "#649da8"
ROAD = "#e9ddbd"
PATH = "#c6b47f"
BUILDING = "#543f35"
ORANGE = "#efb666"
CYAN = "#75e2e6"
RED = "#e95e55"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def generate(godot: Path, seed: int) -> dict:
    """Copy just the pure generator and exporter; fail on any engine error."""
    if not godot.is_file():
        raise FileNotFoundError(godot)
    OUT.mkdir(parents=True, exist_ok=True)
    (FIXTURE / "scripts").mkdir(parents=True, exist_ok=True)
    (FIXTURE / "ferramentas").mkdir(exist_ok=True)
    files = ["scripts/world_layout.gd", "ferramentas/export_world_overview.gd"]
    before = {name: sha(ROOT / name) for name in files}
    for name in files:
        shutil.copyfile(ROOT / name, FIXTURE / name)
    (FIXTURE / "project.godot").write_text(
        'config_version=5\n[application]\nconfig/name="World overview isolated pure-data fixture"\n'
        '[rendering]\nrenderer/rendering_method="gl_compatibility"\n', encoding="utf-8"
    )
    commands = []
    candidates = []
    # Re-run the real generator to prove the published data is replayable.
    for name in ["export.json", "replay.json"]:
        target = FIXTURE / name
        if target.exists():
            # Keep prior evidence: this is only a task-owned transient candidate.
            target.rename(FIXTURE / (name + ".previous")) if not (FIXTURE / (name + ".previous")).exists() else None
        command = [str(godot), "--headless", "--path", str(FIXTURE), "--script",
                   "res://ferramentas/export_world_overview.gd", "--", f"--seed={seed}", f"--output={target}"]
        completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        log = completed.stdout + completed.stderr
        (OUT / (name.removesuffix(".json") + ".log")).write_text(log, encoding="utf-8")
        if completed.returncode or "WORLD OVERVIEW EXPORT COMPLETE " not in log or re.search(r"SCRIPT ERROR|(?:^|\n)\s*ERROR:", log):
            raise RuntimeError(f"Godot export failed: code={completed.returncode}\n{log}")
        if not target.is_file():
            raise RuntimeError("Godot completed without creating its exact output")
        candidates.append(target)
        commands.append(command)
    if candidates[0].read_bytes() != candidates[1].read_bytes():
        raise RuntimeError("The real generator replay differs from the first export")
    after = {name: sha(ROOT / name) for name in files}
    if before != after:
        raise RuntimeError("Generator/exporter source changed during diagnostic generation")
    shutil.copyfile(candidates[0], OUT / "world-layout-overview.json")
    return {"commands": commands, "return_codes": [0, 0], "replay_identical": True,
            "source_hashes_before": before, "source_hashes_after": after,
            "fixture": str(FIXTURE), "fixture_files": ["project.godot", *files],
            "production_scene_loaded": False, "user_storage_accessed": False, "full_regression_run": False}


def validate(data: dict) -> dict:
    if data["schema"] != "world-layout-overview-v1" or data["generation_version"] != 2:
        raise ValueError("Unexpected diagnostic schema/generator version")
    expected = {key: len(data[source]) for key, source in [
        ("regions", "regions"), ("buildings", "buildings"), ("road_segments", "roads"),
        ("paths", "paths"), ("water_bodies", "water"), ("crossings", "crossings"),
        ("cliffs", "cliffs"), ("returns", "returns")]}
    t = data["terrain"]
    expected["terrain_samples"] = t["width"] * t["height"]
    if data["counts"] != expected or not all(expected[k] > 0 for k in ["buildings", "regions", "road_segments", "terrain_samples"]):
        raise ValueError("Declared counts do not match actual nonempty exported arrays")
    if len(t["rows"]) != t["height"] or any(len(row) != t["width"] * 6 or not re.fullmatch(r"[0-9a-f]+", row) for row in t["rows"]):
        raise ValueError("Invalid terrain raster")
    if t["width"] * t["step_m"] != data["bounds"]["size"][0] or t["height"] * t["step_m"] != data["bounds"]["size"][1]:
        raise ValueError("Terrain does not cover world bounds")
    bounds = data["bounds"]
    def inside(p):
        return all(math.isfinite(p[i]) and bounds["position"][i] <= p[i] <= bounds["position"][i] + bounds["size"][i] for i in range(2))
    for b in data["buildings"]:
        p = b["position"][::2]
        half = [v / 2 for v in b["size"]]
        if not inside([p[i] - half[i] for i in range(2)]) or not inside([p[i] + half[i] for i in range(2)]):
            raise ValueError(f"Footprint outside bounds: {b['id']}")
    for segment in data["roads"] + data["paths"]:
        if not inside(segment["a"]) or not inside(segment["b"]) or segment["width"] <= 0:
            raise ValueError("Invalid segment")
    for name in ["regions", "buildings"]:
        if len({entry["id"] for entry in data[name]}) != len(data[name]):
            raise ValueError(f"Duplicate IDs in {name}")
    c = data["city"]
    focus = [c["position"][0] + c["size"][0] / 2 - 200, c["position"][1] + c["size"][1] / 2 + 40]
    key = [math.floor(v / data["chunk_m"]) for v in focus]
    inspection = data["inspection"]
    assert inspection["focus"] == focus and inspection["chunk_key"] == key
    assert inspection["rect"] == {"position": [(v - 1) * data["chunk_m"] for v in key], "size": [3 * data["chunk_m"]] * 2}
    assert data["start_return_index"] == 0 and data["returns"]
    assert data["hospital_id"] in {b["id"] for b in data["buildings"]}
    fraction = math.prod(inspection["rect"]["size"]) / math.prod(bounds["size"])
    return {"counts": expected, "building_types": dict(sorted(Counter(b["type"] for b in data["buildings"]).items())),
            "path_types": dict(sorted(Counter(p["type"] for p in data["paths"]).items())),
            "inspection_area_fraction": fraction, "inspection_area_percent": fraction * 100,
            "whole_world_area_m2": math.prod(bounds["size"]),
            "inspection_rect": inspection["rect"], "inspection_chunk_key": key,
            "terrain_coverage_verified": True, "geometry_and_counts_verified": True}


def font(size=18, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf", size)


def dashed(draw, rect, fill, width=2, dash=9):
    x0, y0, x1, y1 = rect
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        dist = math.dist(a, b)
        if not dist:
            continue
        for start in range(0, math.ceil(dist), dash * 2):
            points = [tuple(a[i] + (b[i] - a[i]) * min(s / dist, 1) for i in range(2)) for s in [start, start + dash]]
            draw.line(points, fill=fill, width=width)


def map_panel(data, rect, pixels):
    """Render only real exported world coordinates, clipping at panel edges."""
    t = data["terrain"]
    terrain = Image.frombytes("RGB", (t["width"], t["height"]), bytes.fromhex("".join(t["rows"])))
    bounds = data["bounds"]
    u0 = [(rect["position"][i] - bounds["position"][i]) / t["step_m"] for i in range(2)]
    u1 = [u0[i] + rect["size"][i] / t["step_m"] for i in range(2)]
    panel = terrain.transform((pixels, pixels), Image.Transform.EXTENT, (*u0, *u1), Image.Resampling.BILINEAR)
    d = ImageDraw.Draw(panel)
    scale = pixels / rect["size"][0]
    def xy(p):
        return tuple((p[i] - rect["position"][i]) * scale for i in range(2))
    def box(r):
        return (*xy(r["position"]), *xy([r["position"][i] + r["size"][i] for i in range(2)]))
    for water in data["water"]:
        d.rectangle(box(water["rect"]), fill=WATER)
    for cliff in data["cliffs"]:
        d.rectangle(box(cliff), fill="#938273", outline="#756657", width=1)
    for name, color in [("roads", ROAD), ("paths", PATH)]:
        for segment in data[name]:
            d.line([xy(segment["a"]), xy(segment["b"])], fill=color, width=max(1, round(segment["width"] * scale)))
    for crossing in data["crossings"]:
        d.rectangle(box(crossing["rect"]), fill="#bf9162")
    for b in data["buildings"]:
        p = b["position"][::2]
        r = {"position": [p[i] - b["size"][i] / 2 for i in range(2)], "size": b["size"]}
        d.rectangle(box(r), fill=RED if b["id"] == data["hospital_id"] else BUILDING)
    return panel, xy, box


def render(data: dict, stats: dict, destination: Path) -> None:
    image = Image.new("RGB", (1440, 1320), PAPER)
    d = ImageDraw.Draw(image)
    def text(x, y, value, size=18, bold=False, fill=INK):
        d.text((x, y), value, font=font(size, bold), fill=fill)
    def lines(x, y, values, size=17, line_height=23, fill=MUTED):
        for i, value in enumerate(values):
            text(x, y + line_height * i, value, size, fill=fill)
    text(48, 28, data["presentation"], 28, True)
    text(49, 75, f"Mundo inteiro: 8,192 × 8,192 km  |  seed {data['seed']}  |  gerador v{data['generation_version']}  |  metros em X/Z", 20)
    text(49, 109, "A área quadrada vista antes era a janela local de streaming — não uma ilha nem o limite do mundo.", 18, fill=MUTED)
    left, top, side = 58, 166, 1024
    panel, xy, box = map_panel(data, data["bounds"], side)
    pd = ImageDraw.Draw(panel)
    dashed(pd, box(data["city"]), "#f2eee0", 2, 10)
    for i, region in enumerate(data["regions"], 1):
        x, y = xy(region["position"])
        if region["id"] == data["hospital_id"]:
            # Keep this centre's index visible beside the later hospital cross.
            pd.line((x, y, x - 20, y - 20), fill="#f5f3eb", width=1)
            x, y = x - 24, y - 24
        pd.ellipse((x - 10, y - 10, x + 10, y + 10), fill="#f5f3eb", outline=INK, width=1)
        pd.text((x, y), str(i), font=font(13, True), fill=INK, anchor="mm")
    for i, p in enumerate(data["returns"]):
        x, y = xy(p[::2])
        if i:
            pd.polygon([(x, y - 5), (x + 5, y + 5), (x - 5, y + 5)], fill=ORANGE, outline=INK)
        else:
            pd.ellipse((x - 7, y - 7, x + 7, y + 7), fill=CYAN, outline=INK, width=2)
            pd.text((x + 13, y - 11), "Início / retorno 1", font=font(17, True), fill="#f7f5ec", stroke_width=2, stroke_fill=INK)
    hospital = next(b for b in data["buildings"] if b["id"] == data["hospital_id"])
    x, y = xy(hospital["position"][::2])
    pd.line((x - 7, y, x + 7, y), fill=RED, width=4)
    pd.line((x, y - 7, x, y + 7), fill=RED, width=4)
    pd.text((x + 16, y - 10), "Hospital", font=font(17, True), fill="#fff5ed", stroke_width=2, stroke_fill=INK)
    inspection = data["inspection"]["rect"]
    dashed(pd, box(inspection), CYAN, 3, 7)
    ix, iy, _, _ = box(inspection)
    pd.text((ix - 8, iy - 27), "Recorte anterior", font=font(16, True), fill=CYAN, stroke_width=2, stroke_fill=INK)
    image.paste(panel, (left, top))
    d.rectangle((left, top, left + side, top + side), outline=INK, width=2)
    # Axis ticks and an explicit north convention; not an in-game compass claim.
    for m in [-4096, -2048, 0, 2048, 4096]:
        p, q = xy([m, m])
        d.line((left + p, top - 6, left + p, top), fill=INK, width=1)
        d.text((left + p, top - 13), str(m), font=font(15), fill=MUTED, anchor="ms")
        d.line((left - 5, top + q, left, top + q), fill=INK, width=1)
        d.text((left - 9, top + q), str(m), font=font(14), fill=MUTED, anchor="rm")
    text(left + side - 86, top - 32, "X (m)", 15)
    text(8, top + 20, "Z (m)", 15)
    nx, ny = left + 57, top + 54
    d.polygon([(nx, ny - 25), (nx - 8, ny - 1), (nx, ny - 5), (nx + 8, ny - 1)], fill="#f5f3eb", outline=INK)
    d.line((nx, ny - 7, nx, ny + 15), fill="#f5f3eb", width=3)
    d.text((nx, ny + 22), "N / -Z", font=font(16, True), fill="#f5f3eb", anchor="mt", stroke_width=1, stroke_fill=INK)
    # Sidebar: exact previous extent at an enlarged scale.
    sx, sy, sw = 1112, 164, 286
    text(sx, sy - 23, "O recorte em detalhe", 21, True)
    inset, _, _ = map_panel(data, inspection, sw)
    image.paste(inset, (sx, sy + 12))
    d.rectangle((sx, sy + 12, sx + sw, sy + 12 + sw), outline=CYAN, width=3)
    text(sx, sy + 311, "384 × 384 m · 3 × 3 chunks", 18, True)
    text(sx, sy + 339, f"Só {stats['inspection_area_percent']:.3f}% da área total".replace(".", ","), 18)
    p = inspection["position"]
    lines(sx, sy + 371, [f"X: {p[0]:g} a {p[0] + inspection['size'][0]:g} m", f"Z: {p[1]:g} a {p[1] + inspection['size'][1]:g} m", "Extensão dos chunks residentes;", "não é o enquadramento da câmera."], 16, 22)
    y = sy + 480
    text(sx, y, "Geometria gerada", 20, True)
    lines(sx, y + 32, [f"{stats['counts']['buildings']} edifícios · {stats['counts']['regions']} regiões", f"{stats['counts']['road_segments']} segmentos de via", f"{stats['counts']['paths']} trechos de caminho", f"{stats['counts']['water_bodies']} corpos d'água · {stats['counts']['returns']} retornos"], 17, 24)
    y += 148
    text(sx, y, "Legenda", 20, True)
    for offset, color, label in [(34, BUILDING, "Edifícios (projeção da base)"), (59, ROAD, "Vias e caminhos"), (84, WATER, "Água"), (109, "#938273", "Escarpa")]:
        d.rectangle((sx, y + offset + 3, sx + 17, y + offset + 17), fill=color, outline=INK)
        text(sx + 28, y + offset, label, 16)
    text(sx, y + 139, "●", 17, fill=CYAN)
    text(sx + 28, y + 139, "Início / retorno do jogador 1", 16)
    text(sx, y + 165, "▲", 17, fill="#ba792d")
    text(sx + 28, y + 165, "Demais retornos", 16)
    y += 210
    text(sx, y, "Regiões · centros numerados", 18, True)
    for index, region in enumerate(data["regions"], 1):
        text(sx, y + 30 + (index - 1) * 23, f"{index:02d}  {region['title']}", 16)
    # Bottom: scale and an honest statement of what the sampled color proves.
    text(left, 1210, "Limite do mundo: linha externa escura · perímetro urbano: tracejado claro · recorte: tracejado ciano", 16)
    bx, by, bar = left, 1258, round(1000 / data["bounds"]["size"][0] * side)
    d.rectangle((bx, by, bx + bar / 2, by + 8), fill=INK)
    d.rectangle((bx + bar / 2, by, bx + bar, by + 8), fill="#f5f3eb", outline=INK)
    text(bx, by - 22, "0", 14)
    text(bx + bar - 16, by - 22, "1 km", 14)
    lines(240, 1244, ["Fundo: cores reais de terrain_color, amostradas a cada 16 m; sem relevo ou árvores individuais.", "Esquema diagnóstico do gerador. Não comprova renderização 3D integral, colisões nem exploração do jogador."], 16, 24)
    image.save(destination)
    with Image.open(destination) as decoded:
        decoded.load()
        if decoded.size != (1440, 1320) or decoded.mode != "RGB" or any(lo == hi for lo, hi in decoded.getextrema()):
            raise ValueError("Final PNG did not decode to a nonblank expected image")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--godot", type=Path)
    parser.add_argument("--seed", type=int, default=17321)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    generation = generate(args.godot, args.seed) if args.generate else {}
    source = OUT / "world-layout-overview.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    stats = validate(data)
    if sha(ROOT / data["generator"]["path"]) != data["generator"]["sha256"]:
        raise RuntimeError("Snapshot generator hash differs from current source")
    destination = OUT / "world-layout-overview.png"
    render(data, stats, destination)
    report = {**stats, **generation, "seed": data["seed"], "generation_version": data["generation_version"],
              "engine": data["engine"], "generator": data["generator"], "snapshot_sha256": sha(source),
              "png_sha256": sha(destination), "png_size": [1440, 1320], "png_decoded": True,
              "renderer_sha256": sha(Path(__file__)), "limits": data["limits"],
              "visual_inspection": "Pending external visual inspection of exact final PNG; tool only verifies decoding"}
    save_json(OUT / "verification.json", report)
    print(json.dumps({"png": str(destination), "snapshot": str(source), "verification": str(OUT / 'verification.json'),
                      "counts": stats["counts"], "replay_identical": generation.get("replay_identical"),
                      "inspection_area_percent": stats["inspection_area_percent"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
