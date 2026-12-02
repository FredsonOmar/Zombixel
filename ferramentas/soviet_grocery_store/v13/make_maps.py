"""Locally authored exterior base colors; no photo sampling or engine dependency.

Coordinates: U = (world horizontal + 7)/14. Vertical image top z=6,
 bottom z=0. Horizontal image top world Y=7, bottom Y=-7.
Generate into a nonexistent directory only: generate(dest) -> {key: PNG path}.
"""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

W, H = 2048, 1024
KEYS = ('red_front', 'red_side', 'plaster_front', 'plaster_side',
        'plaster_plain', 'concrete_vertical', 'concrete_horizontal')
SEEDS = dict(zip(KEYS, (13579, 24680, 11171, 22283, 33391, 44497, 55579)))


def field(rng, nx, ny):
    a = rng.integers(0, 256, (ny, nx), dtype=np.uint8)
    return np.asarray(Image.fromarray(a).resize((W, H), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0


def band(value, center, width):
    return np.exp(-((value-center)/width)**2)


def render(key):
    rng = np.random.default_rng(SEEDS[key])
    x = np.linspace(-7, 7, W, dtype=np.float32)[None, :]
    z = np.linspace(6, 0, H, dtype=np.float32)[:, None]
    y = np.linspace(7, -7, H, dtype=np.float32)[:, None]
    broad = field(rng, 46, 25)
    medium = field(rng, 142, 80)
    fine = rng.normal(0, 0.8, (H, W)).astype(np.float32)
    mineral = (broad-.5)*5 + (medium-.5)*3 + fine
    if key.startswith('red'):
        base = np.array([151, 86, 75], dtype=np.float32)
        # Edge/contact-focused masks; calm fascia with a few discontinuous chips.
        ground = band(z, .57, .35)
        edge = band(z, 1.24, .12)
        if key == 'red_front':
            entry = (band(x, -4.94, .22) + band(x, -1.60, .22)) * ((z > .34) & (z < 3.58))
            sill = sum(band(x, p, .22) for p in (-.65, 1.63, 3.87, 6.1)) * band(z, 1.24, .16)
            anchor = .72*ground + .34*edge + .70*entry + .25*sill + .08*band(z, 3.60, .11)
        else:
            anchor = .65*ground + .26*edge + .16*band(x, -3.4, .25)
        if key == 'red_front':
            # Interrupted coating loss at the actual roof/fascia boundary;
            # retain the calm middle instead of restoring whole-wall confetti.
            anchor += .48*band(z,4.25,.075)*(z>4.10)*(z<4.35)*((x>-4.95)&(x<6.51))
        # Coarse connected fields fractured at their edges, not isolated circles.
        structure = .68*field(rng, 93, 46) + .25*field(rng, 265, 120) + .07*field(rng, 530, 250)
        exposure = np.clip((structure - (.71 - np.clip(anchor, 0, 1.2)*.115))*20, 0, 1)
        exposure *= np.clip(anchor*1.2, 0, .80)
        substrate = np.array([161, 151, 139], dtype=np.float32)
        rgb = base[None,None,:] + mineral[:,:,None]*np.array([1.0,.86,.78])
        rgb = rgb*(1-exposure[:,:,None]) + (substrate[None,None,:] + mineral[:,:,None]*.7)*exposure[:,:,None]
        rgb -= (band(z,.38,.22)*2.8)[:,:,None]
    elif key.startswith('plaster'):
        base = np.array([193, 187, 176], dtype=np.float32)
        dirt = band(z,.40,.37)*5 + band(z,4.32,.13)*1.2
        if key == 'plaster_front':
            for p in (-6.48,-4.94,-1.60,-.65,1.63,3.87,6.1):
                dirt = dirt + band(x,p,.10)*band(z,1.45,.90)*1.9
        elif key == 'plaster_side':
            dirt = dirt + band(x,-3.4,.13)*band(z,1.7,1.8)*2
            for p in (.26,1.96):
                dirt = dirt + band(x,p,.09)*band(z,1.15,.52)*2.2
        # The first study left exposed white walls too new. Restrict the larger
        # aging signal to downward roof runoff and the authored front corner;
        # do not invent an even field of exposed gray plaster everywhere.
        fall = np.exp(-np.maximum(4.32-z,0)/1.25)*(z<=4.32)*(z>=1.27)
        broken = np.clip((broad-.30)/.55,0,1)
        if key == 'plaster_front':
            dirt += fall*(3+broken*14)*(x<-4.94)
            dirt += band(x,-6.45,.17)*np.exp(-np.maximum(4.25-z,0)/2)*12*(z<=4.35)
        elif key == 'plaster_side':
            dirt += fall*(4+broken*20)
            dirt += band(x,-3.40,.25)*np.exp(-np.maximum(4.25-z,0)/2)*18*(z<=4.35)
        rgb = base[None,None,:] + mineral[:,:,None]*np.array([.90,.88,.82]) - dirt[:,:,None]*np.array([1,.96,.88])
    else:
        base = np.array([139, 138, 132], dtype=np.float32)
        if key == 'concrete_vertical':
            dirt = band(z,.22,.26)*5 + band(z,4.32,.10)*1.5
        else:
            # Roof perimeter and steps; faint path is only within the tread footprint.
            roof = ((np.abs(x)<=6.55) & (np.abs(y)<=3.46))
            perimeter = (band(np.abs(x),6.48,.16) + band(np.abs(y),3.38,.16))*roof*2.4
            steps = ((x>=-4.4)&(x<=-1.1)&(y>=-5.7)&(y<=-3.28))
            path = band(x,-2.75,.55)*steps*1.8
            dirt = perimeter + path
        rgb = base[None,None,:] + mineral[:,:,None]*np.array([.8,.8,.75]) - dirt[:,:,None]*np.array([1,.98,.9])
    return Image.fromarray(np.clip(np.rint(rgb),0,255).astype(np.uint8), 'RGB')


def generate(dest):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=False)
    paths = {}
    hashes = {}
    statistics = {}
    for key in KEYS:
        p = dest / (key + '.png')
        render(key).save(p, format='PNG', compress_level=9)
        with Image.open(p) as im:
            im.load()
            if im.mode != 'RGB' or im.size != (W,H):
                raise ValueError('Invalid generated PNG: ' + str(p))
            pixels = np.asarray(im)
            statistics[key] = {'mean_rgb': [round(float(v), 3) for v in pixels.mean(axis=(0,1))],
                               'min_rgb': [int(v) for v in pixels.min(axis=(0,1))],
                               'max_rgb': [int(v) for v in pixels.max(axis=(0,1))]}
        paths[key] = p.resolve()
        hashes[key] = hashlib.sha256(p.read_bytes()).hexdigest()
    sheet = Image.new('RGB', (768, 4*216), (30,30,30))
    draw = ImageDraw.Draw(sheet)
    for i, key in enumerate(KEYS):
        col, row = i%2, i//2
        with Image.open(paths[key]) as im:
            sheet.paste(im.resize((384,192), Image.Resampling.LANCZOS), (col*384,row*216+24))
        draw.text((col*384+7,row*216+5), key, fill=(240,240,240))
    sheet.save(dest/'contact-sheet.png')
    with Image.open(dest/'contact-sheet.png') as im:
        im.load()
    manifest = {'method':'local deterministic artistic synthesis, no reference sampling',
                'size':[W,H], 'mode':'RGB', 'seeds':SEEDS, 'sha256':hashes, 'statistics':statistics,
                'masks':'red ground/plinth, entrance and interrupted top-fascia edge; plaster ground, corners, sill anchors and downward roof runoff; concrete ground, roof perimeter and stair footprint',
                'uv_domain':'horizontal world coordinate [-7,7]; vertical image rows z=6 to 0; horizontal image rows world Y=7 to -7',
                'files':{k:Path(v).name for k,v in paths.items()}, 'contact_sheet':'contact-sheet.png',
                'limits':'base-color only; artistic placement, not physically reconstructed; no engine validation'}
    (dest/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    return paths


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python make_maps.py NEW_OUTPUT_DIRECTORY')
    print(json.dumps({k: str(v) for k, v in generate(sys.argv[1]).items()}, indent=2))
