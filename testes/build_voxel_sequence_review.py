"""Assemble actual captured campaign frames; no synthetic intermediate frames."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

KINDS = ("walker", "runner", "crawler", "special")


def build_review(folder: Path) -> None:
    manifest = json.loads((folder / "voxel-campaign-encounters.json").read_text(encoding="utf-8"))
    frames = manifest["sequence_frames"]
    font = ImageFont.truetype("arial.ttf", 19)
    for view in ("close", "game"):
        sheet = Image.new("RGB", (1600, 860), (22, 25, 28))
        draw = ImageDraw.Draw(sheet)
        for row, kind in enumerate(KINDS):
            seq = [r for r in frames if r["kind"] == kind]
            assert len(seq) >= 10
            ticks = [r["tick"] for r in seq]
            assert all(0 < b-a <= 4 for a,b in zip(ticks,ticks[1:]))
            impact = next(i for i,r in enumerate(seq) if r["health"] < 100)
            selected = [0, 2, impact-1, impact, len(seq)-1]
            paths = [folder / r[view] for r in seq]
            images = [Image.open(path).convert("RGB") for path in paths]
            assert len(set(hashlib.sha256(im.tobytes()).digest() for im in images)) == len(images), (kind, view, "duplicate pixels")
            durations = [round((b-a)*1000/60) for a,b in zip(ticks,ticks[1:])] + [500]
            images[0].save(folder / f"voxel-sequence-{kind}-{view}.gif", save_all=True,
                           append_images=images[1:], duration=durations, loop=0, disposal=2)
            for col, j in enumerate(selected):
                r = seq[j]
                x, y = col*320, row*215
                sheet.paste(images[j].resize((320, 180), Image.Resampling.LANCZOS), (x,y+30))
                label = "{} +{}t | HP {:.0f}".format(kind, r["tick"]-ticks[0], r["health"])
                draw.text((x+6,y+5), label, font=font, fill="white")
            print(kind, view, len(images), "distinct frames")
        sheet.save(folder / f"voxel-sequence-review-{view}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    build_review(parser.parse_args().folder)
