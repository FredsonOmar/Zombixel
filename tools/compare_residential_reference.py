"""Build a truthful, labelled reference comparison from actual Godot captures."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "output/validation/residential-quality"
REFERENCE = ROOT / "docs/main/references/residential-quality-target.png"


def build(label: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", label):
        raise ValueError("Invalid capture-generation label")
    source = BASE / label
    manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
    views = manifest["views"]
    names = [entry["file"] for entry in views]
    required = ["01-reference-view.png", "02-garden-detail.png", "03-house-detail.png"]
    if any(name not in names for name in required):
        raise ValueError("Missing actual scene views in capture manifest")
    pictures = [(REFERENCE, "REFERÊNCIA DO USUÁRIO"),
                (source / required[0], "GODOT · CENA 3D ATUAL"),
                (source / required[1], "GODOT · INSPEÇÃO DO JARDIM"),
                (source / required[2], "GODOT · INSPEÇÃO DA CASA")]
    font_path = Path("C:/Windows/Fonts/arial.ttf")
    font = ImageFont.truetype(str(font_path), 23) if font_path.is_file() else ImageFont.load_default()
    sheet = Image.new("RGB", (1536, 960), "#161c23")
    draw = ImageDraw.Draw(sheet)
    evidence = []
    for index, (path, caption) in enumerate(pictures):
        if not path.is_file():
            raise FileNotFoundError(path)
        with Image.open(path) as image:
            image.load()
            if image.width < 576 or image.height < 324:
                raise ValueError(f"Unexpectedly small render: {path}")
            tile = ImageOps.contain(image.convert("RGB"), (768, 432), Image.Resampling.LANCZOS)
            x, y = (index % 2) * 768, (index // 2) * 480
            sheet.paste(tile, (x, y + 43))
            draw.text((x + 13, y + 9), caption, font=font, fill="#edf0e6")
            evidence.append({"file": str(path.relative_to(ROOT)),
                             "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                             "original_size": [image.width, image.height]})
    output = source / "reference-comparison.jpg"
    sheet.save(output, quality=95)
    (source / "comparison-evidence.json").write_text(json.dumps({
        "generation": label, "inputs": evidence,
        "limits": "Resized actual captures only; no painted detail, relighting, generative image, or claim of human approval. Bottom views are closer inspection cameras, not gameplay framing."
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("label")
    args = parser.parse_args()
    print(build(args.label))
