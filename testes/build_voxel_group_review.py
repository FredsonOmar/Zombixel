"""Build contact sheets and GIFs from the actual group campaign captures."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def build(folder: Path) -> None:
    for view in ("close", "game"):
        sheet = Image.new("RGB", (1920, 600), (24, 28, 30))
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.truetype("arial.ttf", 20)
        for row, suffix in enumerate(("", "-interrupt")):
            data = json.loads((folder / f"voxel-group{suffix}.json").read_text(encoding="utf-8"))
            frames = data["frames"]
            ticks = [f["tick"] for f in frames]
            assert all(0 < b-a <= 5 for a,b in zip(ticks,ticks[1:]))
            images = [Image.open(folder / f[view]).convert("RGB") for f in frames]
            assert len({hashlib.sha256(im.tobytes()).digest() for im in images}) == len(images)
            durations = [round((b-a)*1000/60) for a,b in zip(ticks,ticks[1:])] + [500]
            images[0].save(folder / f"voxel-group{suffix}-{view}.gif", save_all=True,
                           append_images=images[1:], duration=durations, loop=0, disposal=2)
            for col, tick in enumerate((0, 28, 48, 84)):
                j = ticks.index(tick)
                x, y = col*480, row*300
                sheet.paste(images[j].resize((480,270), Image.Resampling.LANCZOS), (x,y+30))
                label = "{} | +{}t | HP {:.0f}".format("INTERRUPCAO" if suffix else "CONTROLE", tick, frames[j]["health"])
                draw.text((x+8,y+3), label, font=font, fill="white")
            print(view, suffix or "control", len(images), "distinct frames", "shot tick", data.get("shot_tick"))
        sheet.save(folder / f"voxel-group-comparison-{view}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    build(parser.parse_args().folder)
