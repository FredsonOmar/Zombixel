"""Deterministic original painted-metal wear, not photographic source pixels."""
from pathlib import Path
import random
from PIL import Image, ImageFilter, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/environment_3d/fuel_station/textures'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = random.Random(417)
    coarse = Image.new('L', (32, 32))
    coarse.putdata([rng.randrange(80, 180) for _ in range(32 * 32)])
    coarse = coarse.resize((512, 512), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    colors = {'paint_pale': (175, 180, 174), 'paint_red': (133, 70, 49), 'paint_yellow': (162, 125, 49)}
    for name, color in colors.items():
        im = Image.new('RGB', (512, 512))
        im.putdata([tuple(max(0, min(255, int(c + (n - 128) * .24))) for c in color) for n in coarse.getdata()])
        dirt = Image.new('RGBA', im.size)
        draw = ImageDraw.Draw(dirt)
        for _ in range(95):
            x, y = rng.randrange(512), rng.randrange(512)
            w, h = rng.randrange(1, 5), rng.randrange(8, 105)
            draw.ellipse((x, y, x + w, y + h), fill=(71, 63, 49, rng.randrange(12, 48)))
        dirt = dirt.filter(ImageFilter.GaussianBlur(2))
        im = Image.alpha_composite(im.convert('RGBA'), dirt).convert('RGB')
        draw = ImageDraw.Draw(im)
        for _ in range(95):
            x, y = rng.randrange(512), rng.randrange(512)
            draw.line((x, y, x + rng.randrange(1, 9), y + rng.randrange(-1, 2)), fill=(104, 86, 68), width=1)
        im.save(OUT / (name + '_albedo.png'))
    rough = coarse.point(lambda n: min(248, 176 + n // 4))
    rough.save(OUT / 'paint_roughness.png')
    print('Generated four original paint maps:', OUT)


if __name__ == '__main__':
    main()
