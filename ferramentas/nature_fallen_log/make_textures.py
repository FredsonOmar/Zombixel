"""Create deterministic staged albedo maps for the nature props."""
from pathlib import Path
import math, random
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output/nature-props-02/staging/textures"
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 512

def noise_layer(seed, cells):
    rng = random.Random(seed)
    small = Image.new("L", (cells, cells))
    small.putdata([rng.randrange(256) for _ in range(cells * cells)])
    return small.resize((SIZE, SIZE), Image.Resampling.BICUBIC)

def make_bark(name, base, seed):
    streaks = Image.new("L", (34, 9))
    rng = random.Random(seed + 19)
    streaks.putdata([rng.randrange(256) for _ in range(34 * 9)])
    broad = streaks.resize((SIZE, SIZE), Image.Resampling.BICUBIC).load()
    breakup = noise_layer(seed + 73, 22).load()
    fine = noise_layer(seed + 31, 110).load()
    pixels = []
    for y in range(SIZE):
        v = y / SIZE
        for x in range(SIZE):
            u = x / SIZE
            b = (broad[x, y] - 128) / 128
            m = (breakup[x, y] - 128) / 128
            f = (fine[x, y] - 128) / 128
            fiber = max(0.0, math.sin(2 * math.pi * (u * 31 + b * .12 + .025 * math.sin(v * 11 + u * 9)))) ** 10
            crack = max(0.0, math.sin(2 * math.pi * (u * 13 + 0.08 * math.sin(v * 7 + u * 3) + m * .18))) ** 22
            fade = max(0.0, min(1.0, (.48 - abs(m)) * 2.6))
            value = max(0.53, min(1.34, 1 + b * .30 + f * .075 - fiber * fade * .12 - crack * fade * .16))
            pixels.append(tuple(round(max(0, min(255, c * value))) for c in base))
    image = Image.new("RGB", (SIZE, SIZE)); image.putdata(pixels)
    image.save(OUT / f"{name}.png", optimize=True)

def make_cap(name, base, seed):
    broad = noise_layer(seed, 14).load()
    fine = noise_layer(seed + 53, 90).load()
    rng = random.Random(seed + 7)
    spots = [(rng.randrange(SIZE), rng.randrange(SIZE), rng.randrange(2, 7)) for _ in range(85)]
    mask = Image.new("L", (SIZE, SIZE), 0)
    from PIL import ImageDraw
    draw = ImageDraw.Draw(mask)
    for x, y, r in spots:
        draw.ellipse((x-r, y-r, x+r, y+r), fill=rng.randrange(115, 225))
    mask = mask.filter(ImageFilter.GaussianBlur(1.2)).load()
    pixels = []
    for y in range(SIZE):
        for x in range(SIZE):
            b = (broad[x, y] - 128) / 128
            f = (fine[x, y] - 128) / 128
            spot = mask[x, y] / 255
            value = max(.68, min(1.24, 1 + b * .16 + f * .035 - spot * .17))
            pixels.append(tuple(round(max(0, min(255, c * value))) for c in base))
    image = Image.new("RGB", (SIZE, SIZE)); image.putdata(pixels)
    image.save(OUT / f"{name}.png", optimize=True)

def make_endgrain(name, base, seed):
    broad = noise_layer(seed, 20).load()
    rng = random.Random(seed + 113)
    cracks = [(rng.random()*2*math.pi, rng.uniform(.18,.48), rng.uniform(.42,.91), rng.uniform(.010,.023), rng.uniform(.38,.68)) for _ in range(5)]
    cracks.append((rng.random()*2*math.pi, .025, rng.uniform(.50,.85), rng.uniform(.010,.018), .52))
    pixels = []
    for y in range(SIZE):
        py = (y + .5 - SIZE/2) / (SIZE/2)
        for x in range(SIZE):
            px = (x + .5 - SIZE/2) / (SIZE/2)
            radius = math.sqrt(px*px + py*py)
            angle = math.atan2(py, px)
            n = (broad[x, y] - 128) / 128
            phase = radius * 6.6 + .16 * math.sin(angle * 2 + radius * 5) + .10 * math.sin(angle * 5 - radius * 9) + n * .27
            ring = max(0.0, math.cos(2 * math.pi * phase)) ** 14
            crack = 0.0
            for crack_angle, start, end, width, depth in cracks:
                curved_angle=crack_angle+.025*math.sin(radius*13+crack_angle*4)+n*.012
                delta = abs((angle-curved_angle+math.pi)%(2*math.pi)-math.pi)
                radial_gate = max(0.0,min(1.0,(radius-start)/.045))*max(0.0,min(1.0,(end-radius)/.035))
                crack=max(crack, math.exp(-((delta*max(radius,.12))/width)**2)*radial_gate*depth)
            value = max(.36, min(1.28, 1 + n * .18 - ring * .14 - crack * .47))
            pixels.append(tuple(round(max(0, min(255, c * value))) for c in base))
    image = Image.new("RGB", (SIZE, SIZE)); image.putdata(pixels)
    image.save(OUT / f"{name}.png", optimize=True)

def make_bark_normal(name, source):
    """Derive a restrained tangent-space normal map from bark albedo luminance."""
    import numpy as np
    src=np.asarray(Image.open(OUT/f"{source}.png").convert("L"),dtype=np.float32)/255.0
    dx=(np.roll(src,-1,axis=1)-np.roll(src,1,axis=1))*.9
    dy=(np.roll(src,-1,axis=0)-np.roll(src,1,axis=0))*.9
    nx=-dx; ny=-dy; nz=np.ones_like(nx); length=np.sqrt(nx*nx+ny*ny+nz*nz)
    rgb=np.stack(((nx/length*.5+.5)*255,(ny/length*.5+.5)*255,(nz/length*.5+.5)*255),axis=-1).clip(0,255).astype(np.uint8)
    Image.fromarray(rgb,"RGB").save(OUT/f"{name}.png",optimize=True)

make_bark("bark_log_albedo", (86, 49, 29), 412)
make_bark("bark_stump_albedo", (82, 45, 28), 713)
make_bark_normal("bark_log_normal","bark_log_albedo")
make_bark_normal("bark_stump_normal","bark_stump_albedo")
make_cap("mushroom_russet_albedo", (124, 67, 39), 821)
make_cap("mushroom_ochre_albedo", (143, 104, 67), 977)
make_endgrain("wood_endgrain_albedo", (135, 91, 54), 1051)
print("Generated five deterministic staged nature albedo maps:", OUT)
