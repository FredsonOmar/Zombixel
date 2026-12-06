from pathlib import Path
import json
import math
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
W, H = 40, 48
DIRECTIONS = ("south", "east", "north", "west")
CLIPS = (("run", 8, 16), ("crouch_walk", 8, 9), ("crouch_idle", 4, 4))
INK = "#25302c"

def polygon(d, points, color):
    d.polygon(points, fill=color, outline=INK)

def pose(base, kind, direction, state, frame):
    # Reuse the original head/backpack and palette, but draw articulated
    # lower limbs and swinging arms for each new gait.
    side = direction in ("east", "west")
    zombie = kind == "infected"
    moving = state != "crouch_idle"
    running = state == "run"
    crouch = not running
    phase = frame * math.pi / 4
    stride = math.sin(phase) if moving else 0
    # Source art always faces right before the final mirror.
    source_dir = "east" if direction == "west" else direction
    row = DIRECTIONS.index(source_dir)
    source = base.crop((0, row * H, W, (row + 1) * H))
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    pants = "#494b40" if zombie else "#424c4b"
    pants_light = "#747467" if zombie else "#64706a"
    jacket = "#62694e" if zombie else "#4d707b"
    jacket_light = "#818163" if zombie else "#75909a"
    skin = "#a2aa7c" if zombie else "#d4ad7d"
    skin_light = "#c4c59a" if zombie else "#edc693"
    lean = (2 if running else 3) if side else 0
    bob = (-2 if frame in (1, 2, 5, 6) else 0) if running else (-1 if frame in (2, 6) else 0) if moving else (1 if frame == 2 else 0)
    hip_y = 32 + (3 if crouch else 0) + bob
    body_y = (5 if crouch else 0) + bob
    # Far leg first: knee flexes as that foot swings forward.
    for index, p in enumerate((-stride, stride)):
        h = (16, 23)[index] + (lean // 2)
        bend = max(0, -p) * (5 if running else 2)
        step = p * (7 if running else 3)
        footx = h + round(step) if side else h + round(p * 2)
        footy = 44 - round(bend)
        kx = round((h + footx) / 2 + (3 if crouch and side else 1 if side else 0))
        ky = min(footy - 4, hip_y + (4 if running else 2))
        polygon(d, [(h-2,hip_y),(h+3,hip_y),(kx+2,ky),(footx+2,footy-2),(footx-3,footy-2),(kx-2,ky+1)], pants)
        d.line((h,hip_y+1,kx,ky,footx,footy-3), fill=pants_light)
        d.rectangle((footx-3,footy-2,footx+4,footy), fill=INK)
        d.line((footx-2,footy-2,footx+2,footy-2), fill="#87877a")
    # Far arm and torso retain the recognizable original silhouette.
    swing = round(stride * (5 if running else 2))
    far_x = 10 + lean + (swing if side else 0)
    far_y = 32 + body_y - (abs(swing) // 2 if running else 1)
    far_points = [(12+lean,26+body_y), (round((12+lean+far_x)/2),far_y-2), (far_x,far_y)]
    d.line(far_points, fill=INK, width=5, joint="curve")
    d.line(far_points, fill=jacket, width=3, joint="curve")
    d.rectangle((far_x-1,far_y-1,far_x+1,far_y+1), fill=skin)
    # Cut off the old legs and arms, keeping the original torso/backpack detail.
    torso = source.crop((12, 24, 27, 37))
    if crouch:
        torso = torso.resize((15, 10), Image.Resampling.NEAREST)
    im.alpha_composite(torso, (12+lean, 24+body_y))
    if source_dir in ("east", "north"):
        backpack = source.crop((7, 25, 14, 35))
        if crouch:
            backpack = backpack.resize((7, 8), Image.Resampling.NEAREST)
        im.alpha_composite(backpack, (7+lean, 25+body_y))
    # Near arm: bent elbows on sprint, arms braced forward while crouched.
    shoulder = (25+lean, 26+body_y)
    elbow = (27+lean-(swing if side else 0), 31+body_y)
    hand = (min(36, 29+lean-(swing*2 if side else 0)), 29+body_y-round(abs(swing)*0.35)) if running else (min(36, 30+lean-(swing if side else 0)), 31+body_y)
    arm_points = [shoulder, elbow, hand]
    d.line(arm_points, fill=INK, width=5, joint="curve")
    d.line(arm_points, fill=jacket, width=3, joint="curve")
    d.line((shoulder[0],shoulder[1],elbow[0],elbow[1]), fill=jacket_light)
    d.rectangle((hand[0]-1,hand[1]-1,hand[0]+1,hand[1]+1), fill=skin)
    d.point((hand[0],hand[1]-1), fill=skin_light)
    head = source.crop((0, 0, W, 26))
    im.alpha_composite(head, (lean, body_y))
    if direction == "west":
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im

def main():
    metadata_path = ROOT / "animations.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    # The first sixteen rows are the original idle/walk/attack/hurt art.
    base_rows = 16
    for kind in ("survivor", "infected"):
        path = ROOT / (kind + "_atlas.png")
        with Image.open(path) as source:
            base = source.convert("RGBA").crop((0, 0, W*8, H*base_rows))
        atlas = Image.new("RGBA", (W*8, H*(base_rows + 4*len(CLIPS))))
        atlas.paste(base, (0, 0))
        for i, (state, count, fps) in enumerate(CLIPS):
            for j, direction in enumerate(DIRECTIONS):
                row = base_rows + 4*i + j
                metadata["animations"][state+"_"+direction] = {"row":row,"frames":count,"fps":fps,"loop":True}
                for frame in range(count):
                    atlas.paste(pose(base,kind,direction,state,frame), (frame*W,row*H))
        atlas.save(path)
    metadata_path.write_text(json.dumps(metadata,indent=2)+"\n", encoding="utf-8")

if __name__ == "__main__":
    main()
