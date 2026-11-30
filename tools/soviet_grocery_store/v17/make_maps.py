"""Local deterministic concrete albedo study; no source image sampling.

UV: U=(horizontal+7)/14; vertical image rows z=6..0, horizontal
rows world Y=7..-7. Color-only aging; no geometry or PBR maps.
"""
from pathlib import Path
import sys
import numpy as np
from PIL import Image

W, H = 2048, 1024
KEYS = ('vertical_front', 'vertical_side', 'horizontal_stairs', 'horizontal_trim')
SEEDS = (17101, 17102, 17103, 17104)


def field(rng, nx, ny):
    noise = rng.integers(0, 256, (ny, nx), dtype=np.uint8)
    return np.asarray(Image.fromarray(noise).resize((W, H), Image.Resampling.BICUBIC), dtype=np.float32) / 255


def band(a, center, width):
    return np.exp(-((a-center)/width)**2)


def edge_trails(rng, x, z, lo, hi, top):
    """Narrow irregular traces attached to a real top edge, not blurred blocks."""
    result = np.zeros((H, W), dtype=np.float32)
    for _ in range(max(5, int((hi-lo)*5))):
        center = rng.uniform(lo+.025, hi-.025)
        width = rng.uniform(.013, .045)
        length = rng.uniform(.055, .23)
        depth = np.maximum(top-z, 0)
        # Tiny lateral drift makes imperfect trails without a repeated sine.
        drift = rng.uniform(-.024, .024) * depth / .24
        result += band(x, center+drift, width) * np.exp(-depth/length) * rng.uniform(.45, 1.)
    return np.minimum(result, 1.3)


def render(key, seed):
    rng = np.random.default_rng(seed)
    x = np.linspace(-7, 7, W, dtype=np.float32)[None, :]
    q = np.linspace(6, 0, H, dtype=np.float32)[:, None] if key.startswith('vertical') else np.linspace(7, -7, H, dtype=np.float32)[:, None]
    broad = field(rng, 52, 35)
    mid = field(rng, 180, 120)
    fine = rng.normal(0, 0.85, (H, W)).astype(np.float32)
    # Preserve the inherited physical grain. Broad cloudy color alone made
    # trial A look like clean mottled concrete, not the photographed aging.
    mineral = (broad-.5)*7 + (mid-.5)*8 + fine
    broken = np.clip((.73*broad+.27*mid-.32)*2.2, 0, 1)
    dirt = np.zeros((H, W), dtype=np.float32)
    wear = np.zeros((H, W), dtype=np.float32)
    if key.startswith('vertical'):
        # Plinth groundwater is broken up by mineral fields, not a flat stripe.
        dirt += band(q, .10, .16)*(5+broken*18)
        if key == 'vertical_front':
            # Canopy, window lintel and sill face zones; runoff begins at top edges.
            for lo, hi, top, bottom in ((-4.94,-.46,3.78,3.54),(-.77,6.20,3.65,3.53),(-.78,6.23,1.34,1.21)):
                within = ((x >= lo) & (x <= hi) & (q <= top) & (q >= bottom))
                streak = edge_trails(rng, x, q, lo, hi, top)
                dirt += within*((2+broken*4)*band(q,top-.012,.028)+25*streak)
                wear += within*band(q, bottom+.015, .030)*np.clip((mid-.37)*3,0,1)*16
            # Step risers: exposed edges and subtle tracked contact.
            for lo,hi,top in ((-4.57,-.85,.175),(-4.49,-.93,.35),(-4.41,-1.01,.525),(-4.36,-1.06,.70)):
                within = ((x>=lo)&(x<=hi)&(q<=top)&(q>=top-.175))
                dirt += within*(4+broken*18)*band(q,top-.035,.065)
        else:
            # Left end of canopy, footprint in world Y; no global facade streaking.
            within = (x>=-4.69)&(x<=-3.25)&(q>=3.54)&(q<=3.78)
            streak = edge_trails(rng, x, q, -4.69, -3.25, 3.78)
            dirt += within*((2+broken*4)*band(q,3.768,.028)+23*streak)
            wear += within*band(q,3.56,.03)*np.clip((mid-.37)*3,0,1)*14
    elif key == 'horizontal_stairs':
        # Explicit XY tread footprints, localized near the leading/contact edges.
        for lo, hi, front, back in ((-4.57,-.85,-5.43,-5.07),(-4.49,-.93,-5.07,-4.71),(-4.41,-1.01,-4.71,-4.35),(-4.36,-1.06,-4.35,-3.28)):
            inside = (x>=lo)&(x<=hi)&(q>=front)&(q<=back)
            edge = band(q,front+.045,.075)+.45*(band(x,lo+.045,.07)+band(x,hi-.045,.07))
            track = band(x,-2.7,.65)*band(q,(front+back)/2,max(.15,(back-front)*.5))
            dirt += inside*(edge*(5+broken*22)+track*(3+broken*7))
            wear += inside*band(q,front+.015,.035)*np.clip((mid-.37)*3,0,1)*9
    # horizontal_trim deliberately uses only isotropic mineral fields.
    rgb = np.array([139,138,132], dtype=np.float32)[None,None,:] + mineral[:,:,None]*np.array([1,.98,.92],dtype=np.float32)
    rgb = rgb - dirt[:,:,None]*np.array([1,.98,.89],dtype=np.float32) + wear[:,:,None]*np.array([1,.98,.90],dtype=np.float32)
    return Image.fromarray(np.clip(np.rint(rgb),0,255).astype(np.uint8), 'RGB')


def generate(dest: Path) -> dict[str, Path]:
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    paths = {}
    for key, seed in zip(KEYS, SEEDS):
        path = (dest / (key + '.png')).resolve()
        render(key, seed).save(path, format='PNG', compress_level=9)
        paths[key] = path
    return paths


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python make_maps.py NEW_OUTPUT_DIRECTORY')
    for key, path in generate(Path(sys.argv[1])).items():
        print(f'{key}: {path}')
