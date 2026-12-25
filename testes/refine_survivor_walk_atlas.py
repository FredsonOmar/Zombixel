"""Refine only the 32 original survivor walk cells; all other pixels stay intact.
Run explicitly, never from the automated regression runner.
"""
from pathlib import Path
import argparse
import hashlib
import json
from PIL import Image, ImageDraw

W, H = 40, 48
DIRS = ("south", "east", "north", "west")
INK = "#25302c"
# Contact, loading, passing, push-off, recovery, swing, swing, reach.
STRIDE = (6, 3, 0, -3, -5, -3, 1, 4)
LIFT = (0, 0, 0, 0, 1, 4, 5, 2)

def refine(cell, direction, frame):
    if direction == "west":
        return refine(cell.transpose(Image.Transpose.FLIP_LEFT_RIGHT),
                      "east", frame).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    for i, phase in enumerate(((frame + 4) % 8, frame)):
        stride, lift = STRIDE[phase], LIFT[phase]
        if direction == "east":
            hip = 18 + 3 * i
            foot = 19 + 2 * i + stride
            knee = round((hip + foot) / 2) + (2 if lift else 0)
            y = 44 - lift
            toe = 4
        else:
            hip = 16 + 7 * i
            foot = hip + (-1 if i == 0 else 1)
            # Keep the feet separate and project the step in depth.
            knee = hip + (1 if i == 0 else -1)
            y = 44 - lift
            toe = 2
        ky = min(39, y - 3)
        pants = "#35413f" if i == 0 else "#424c4b"
        light = "#53605b" if i == 0 else "#74807a"
        d.polygon([(hip-3,33),(hip+3,33),(knee+2,ky),
                   (foot+2,y-2),(foot-2,y-2),(knee-2,ky)],
                  fill=pants, outline=INK)
        d.line([(hip,35),(knee,ky),(foot,y-2)],fill=light)
        d.polygon([(foot-3,y-3),(foot+1,y-3),(foot+toe,y-2),
                   (foot+toe,y),(foot-3,y)],fill=INK)
        d.line((foot-2,y-2,foot+toe-1,y-2),
               fill="#666e67" if i == 0 else "#a09b86")
        d.line((foot-2,y,foot+toe-1,y),fill="#4b5650")
    # Keep cap, face, backpack, jacket, arms and belt from the original pose.
    im.alpha_composite(cell.crop((0,0,W,37)), (0,0))
    return im

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    root, out = args.root, args.output
    out.mkdir(parents=True, exist_ok=True)
    path = root/"assets/actors/survivor_atlas.png"
    meta = root/"assets/actors/animations.json"
    infected = root/"assets/actors/infected_atlas.png"
    protected = {p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (meta,infected)}
    before = Image.open(path).convert("RGBA")
    after = before.copy()
    data = json.loads(meta.read_text(encoding="utf-8"))
    assert data["size"] == [W,H] and data["pivot"] == [20,44]
    metrics = {}
    for direction in DIRS:
        clip = data["animations"]["walk_"+direction]
        assert clip["frames"] == 8
        row = clip["row"]
        frames = []
        for f in range(8):
            box=(f*W,row*H,(f+1)*W,(row+1)*H)
            original=before.crop(box)
            changed=refine(original,direction,f)
            assert changed.crop((0,0,W,37)).tobytes() == original.crop((0,0,W,37)).tobytes()
            assert changed.getbbox()[3] == 45
            assert changed.crop((0,45,W,H)).getbbox() is None
            after.paste(changed,box[:2])
            frames.append(changed.tobytes())
        assert len(set(frames)) == 8, direction
        metrics[direction]={"distinct_frames":len(set(frames)),"ground_anchor_y":44}
    assert before.size == after.size
    for row in range(before.height//H):
        if row not in [data["animations"]["walk_"+d]["row"] for d in DIRS]:
            box=(0,row*H,before.width,(row+1)*H)
            assert before.crop(box).tobytes()==after.crop(box).tobytes()
    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in protected.items())
    after.save(path)
    # Pair the same direction and frame on identical backgrounds at 4x nearest.
    from PIL import ImageFont
    board=Image.new("RGB",(1320,1650),"#202824")
    draw=ImageDraw.Draw(board)
    font=ImageFont.truetype("arial.ttf",20)
    for i,direction in enumerate(DIRS):
        y=i*410
        row=data["animations"]["walk_"+direction]["row"]
        for j,(label,atlas) in enumerate((("BEFORE",before),("AFTER",after))):
            top=y+j*202
            draw.text((8,top+3),direction.upper()+" / "+label,fill="white",font=font)
            strip=atlas.crop((0,row*H,W*8,(row+1)*H)).resize((W*8*4,H*4),Image.Resampling.NEAREST)
            board.paste(strip,(32,top+25),strip)
    board.save(out/"survivor-atlas-walk-comparison.png")
    (out/"survivor-atlas-walk-audit.json").write_text(json.dumps(metrics,indent=2))
    print(json.dumps(metrics))
if __name__ == "__main__":
    main()
