from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "environment_3d"
SIZE = 512
RNG = random.Random(1847)


def noise(size: int, blur: float = 0) -> Image.Image:
    image = Image.effect_noise((size, size), 90).convert("L")
    if blur:
        image = image.filter(ImageFilter.GaussianBlur(blur))
    return image.resize((SIZE, SIZE), Image.Resampling.BICUBIC)


def layered_noise() -> Image.Image:
    a = ImageEnhance.Contrast(noise(32, 1)).enhance(1.8)
    b = ImageEnhance.Contrast(noise(128, 0.5)).enhance(1.4)
    c = noise(SIZE)
    return Image.blend(Image.blend(a, b, 0.55), c, 0.38)


def asphalt() -> Image.Image:
    grain = layered_noise()
    base = Image.new("RGB", (SIZE, SIZE), (67, 68, 64))
    tint = Image.merge("RGB", (grain, grain.point(lambda p: int(p * 0.98)), grain.point(lambda p: int(p * 0.91))))
    image = ImageChops.add(base, ImageChops.subtract(tint, Image.new("RGB", (SIZE, SIZE), (128, 128, 128))), scale=1, offset=0)
    draw = ImageDraw.Draw(image, "RGBA")
    # Fine aggregate and embedded grit.
    for _ in range(1600):
        x, y = RNG.randrange(SIZE), RNG.randrange(SIZE)
        shade = RNG.choice([(20, 22, 20, 95), (170, 162, 145, 65), (110, 111, 105, 95)])
        r = RNG.choice((1, 1, 1, 2))
        draw.ellipse((x-r, y-r, x+r, y+r), fill=shade)
    # Broken, branching hairline cracks.
    for _ in range(13):
        x, y = RNG.randrange(SIZE), RNG.randrange(SIZE)
        points = [(x, y)]
        for _step in range(RNG.randrange(7, 18)):
            x += RNG.randrange(-10, 11)
            y += RNG.randrange(5, 17)
            points.append((x, y))
        draw.line(points, fill=(27, 28, 27, 190), width=2)
        if len(points) > 5:
            px, py = points[4]
            draw.line([(px, py), (px+RNG.randrange(-22, 23), py+RNG.randrange(12, 30))], fill=(29, 29, 27, 170), width=1)
    return image.filter(ImageFilter.GaussianBlur(0.25))


def concrete() -> Image.Image:
    grain = layered_noise()
    base = Image.new("RGB", (SIZE, SIZE), (112, 107, 96))
    tint = Image.merge("RGB", (grain, grain.point(lambda p: int(p * 0.98)), grain.point(lambda p: int(p * 0.90))))
    image = ImageChops.add(base, ImageChops.subtract(tint, Image.new("RGB", (SIZE, SIZE), (128, 128, 128))), scale=1, offset=0)
    overlay = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    for _ in range(40):
        x, y = RNG.randrange(SIZE), RNG.randrange(SIZE)
        w, h = RNG.randrange(8, 55), RNG.randrange(10, 75)
        draw.ellipse((x, y, x+w, y+h), fill=RNG.choice([(43, 46, 43, 18), (42, 31, 25, 30), (154, 144, 123, 28)]))
    for _ in range(600):
        x, y = RNG.randrange(SIZE), RNG.randrange(SIZE)
        draw.point((x, y), fill=(25, 23, 20, RNG.randrange(20, 90)))
    return Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB").filter(ImageFilter.GaussianBlur(0.3))


def brick() -> Image.Image:
    image = Image.new("RGB", (SIZE, SIZE), (63, 59, 53))
    draw = ImageDraw.Draw(image)
    brick_w, brick_h = 64, 28
    for row, y in enumerate(range(0, SIZE + brick_h, brick_h)):
        shift = -(brick_w // 2) if row % 2 else 0
        for x in range(shift, SIZE + brick_w, brick_w):
            x0, x1 = max(0, x+2), min(SIZE-1, x+brick_w-2)
            y0, y1 = y+2, min(SIZE-1, y+brick_h-2)
            if x1 < x0 or y1 < y0:
                continue
            c = RNG.randrange(-13, 14)
            color = (max(0, 112+c), max(0, 62+c//2), max(0, 45+c//3))
            draw.rectangle((x0, y0, x1, y1), fill=color)
            draw.line((x0+3, y0+3, x1-4, y0+3), fill=(190, 118, 83), width=1)
    noise_layer = Image.merge("RGB", (noise(SIZE), noise(SIZE), noise(SIZE)))
    image = Image.blend(image, ImageChops.multiply(image, noise_layer), 0.28)
    overlay = Image.new("RGBA", image.size, (0,0,0,0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    for _ in range(45):
        x, y = RNG.randrange(SIZE), RNG.randrange(SIZE)
        draw.line((x,y,x+RNG.randrange(-4,5),y+RNG.randrange(10,45)), fill=(45,74,49,RNG.randrange(25,80)), width=RNG.randrange(1,4))
    return Image.alpha_composite(image.convert("RGBA"), overlay).convert("RGB")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, maker in (("asphalt_weathered.png", asphalt), ("concrete_weathered.png", concrete), ("brick_weathered.png", brick)):
        image = maker()
        image.save(OUT / name, optimize=True)
        print(f"{name}: {image.size[0]}x{image.size[1]}")


if __name__ == "__main__":
    main()
