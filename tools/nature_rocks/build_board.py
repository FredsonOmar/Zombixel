from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "output" / "nature-rocks-01" / "staging"
OUT = ROOT / "output" / "nature-rocks-01" / "nature-rocks-board.png"
W, H = 1500, 680
board = Image.new("RGB", (W, H), (236, 235, 230))
draw = ImageDraw.Draw(board)
font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 30)
small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 19)
draw.text((40, 28), "ROCHAS | props ambientais 3D", fill=(43, 46, 43), font=font)
items = [("rock_rounded", "01  Rocha arredondada"), ("rock_fractured", "02  Pedra irregular"), ("rock_slab", "03  Laje rochosa")]
card_w, card_h, gap, top = 450, 550, 30, 100
for i, (slug, label) in enumerate(items):
    x = 30 + i * (card_w + gap)
    draw.rounded_rectangle((x, top, x + card_w, top + card_h), radius=10, fill=(250, 249, 246), outline=(193, 194, 187), width=2)
    im = Image.open(SRC / f"{slug}_preview.png").convert("RGB")
    im.thumbnail((card_w - 24, card_w - 24), Image.Resampling.LANCZOS)
    board.paste(im, (x + (card_w - im.width) // 2, top + 12))
    draw.text((x + 18, top + card_w + 5), label, fill=(43, 46, 43), font=small)
    draw.text((x + 18, top + card_w + 34), "GLB | 5.120 triângulos | proposta", fill=(87, 91, 85), font=small)
OUT.parent.mkdir(parents=True, exist_ok=True)
board.save(OUT, quality=94)
print(OUT)
