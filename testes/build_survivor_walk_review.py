"""Review the four directional walks using real campaign captures."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def build(folder: Path) -> None:
    manifest = json.loads((folder / "survivor-walk.json").read_text(encoding="utf-8"))
    captures = manifest["captures"]
    font = ImageFont.truetype("arial.ttf", 18)
    for view in ("close", "game"):
        sheet = Image.new("RGB", (1920, 984), (24, 28, 30))
        draw = ImageDraw.Draw(sheet)
        for row, direction in enumerate(("east", "west", "north", "south")):
            seq = [r for r in captures if r["direction"] == direction]
            ticks = [r["tick"] for r in seq]
            assert ticks == [0, 1, 8, 16, 24, 32, 40, 48, 49, 72]
            images = [Image.open(folder / r[view]).convert("RGB") for r in seq]
            assert len({hashlib.sha256(im.tobytes()).digest() for im in images}) >= 8
            durations = [max(20, round((b-a)*1000/60)) for a,b in zip(ticks,ticks[1:])] + [500]
            images[0].save(folder / f"survivor-walk-{direction}-{view}.gif",
                           save_all=True, append_images=images[1:], duration=durations, loop=0, disposal=2)
            for col, tick in enumerate((0, 8, 24, 40, 72)):
                j = ticks.index(tick)
                x, y = col*384, row*246
                sheet.paste(images[j].resize((384,216), Image.Resampling.LANCZOS), (x,y+30))
                draw.text((x+8,y+4), f"{direction} | tick {tick} | {seq[j]['stage']}", font=font, fill="white")
            print(view, direction, len(images), "captured instants")
        sheet.save(folder / f"survivor-walk-review-{view}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    build(parser.parse_args().folder)
