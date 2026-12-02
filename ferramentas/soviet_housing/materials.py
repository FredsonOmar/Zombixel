"""Reuse verified project-owned CC0 maps; never modify their source bytes.
The painted albedo is a documented local derivative, not a photograph of the building.
"""
from pathlib import Path
import hashlib
import json
import random
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageStat

ROOT = Path(__file__).resolve().parents[2]
TEXTURES = ROOT / 'assets/residential_quality/textures'


def rgb(value):
    values = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in values]


def load(asset, role):
    suffix = {'diffuse': 'diff', 'normal_opengl': 'nor_gl', 'roughness': 'rough'}[role]
    path = TEXTURES / asset / (asset + '_' + suffix + '_1k.jpg')
    image = Image.open(path); image.load()
    records = json.loads((TEXTURES.parent / 'PROVENANCE.json').read_text(encoding='utf-8'))
    record = next(item for item in records['assets'] if item['asset_id'] == asset)['maps'][role]
    if hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']:
        raise ValueError('Material source changed: ' + str(path))
    return image


def tinted_scan(asset, target, grain=.55):
    # Retain the real fine grain, but avoid repeating large cloudy color patches.
    gray=ImageOps.grayscale(load(asset,'diffuse'))
    fine=ImageChops.subtract(gray,gray.filter(ImageFilter.GaussianBlur(10)),offset=128)
    detail=Image.blend(fine,gray,.28)
    mean=ImageStat.Stat(detail).mean[0]
    return Image.merge('RGB',[detail.point([max(0,min(255,round(c+(i-mean)*grain))) for i in range(256)]) for c in target])


def painted_albedo(aged):
    # One mineral earth family; age changes value/wear, not a new hue scheme.
    return tinted_scan('white_plaster_02',(149,110,91) if aged else (164,116,92),.95)


def cached_texture(model, name, image):
    cache=getattr(model,'surface_texture_cache',None)
    if cache is None:
        cache={};model.surface_texture_cache=cache
    key=(image.mode,image.size,hashlib.sha256(image.tobytes()).digest())
    if key not in cache:
        cache[key]=model.texture(name,image)
    return cache[key]


def add_surface(model, name, asset, *, color=(1, 1, 1), albedo=None, normal_strength=.55, roughness=.98, roughness_floor=0):
    diffuse = albedo if albedo is not None else load(asset, 'diffuse').convert('RGB')
    index = model.material(name, color, 0, roughness, cached_texture(model,name + '_albedo', diffuse))
    normal = cached_texture(model,name + '_normal_OpenGL', load(asset, 'normal_opengl').convert('RGB'))
    scalar = load(asset, 'roughness').convert('L')
    if roughness_floor:
        # Preserve spatial variation while keeping weathered mineral/paint surfaces matte.
        floor=round(255*roughness_floor)
        scalar=scalar.point([round(floor+(255-floor)*i/255) for i in range(256)])
    # Core glTF metallicRoughness: green roughness, blue metalness, red unused.
    packed = Image.merge('RGB', (Image.new('L', scalar.size, 255), scalar, Image.new('L', scalar.size, 0)))
    rough = cached_texture(model,name + '_roughness_G_metalness_B', packed)
    model.doc['materials'][index]['normalTexture'] = {'index': normal, 'scale': normal_strength}
    model.doc['materials'][index]['pbrMetallicRoughness']['metallicRoughnessTexture'] = {'index': rough}
    return index


def rain_streak(aged):
    rng = random.Random(1904)
    image = Image.new('RGBA', (128, 256), (42, 34, 23, 0))
    draw = ImageDraw.Draw(image)
    for i in range(85):
        x = rng.randint(6, 121); length = rng.randint(20, 235)
        opacity = rng.randint(12, 50) if aged else rng.randint(3, 13)
        width = rng.choice((1, 1, 2, 3, 5))
        draw.line((x, 0, x + rng.randint(-3, 3), length), fill=(37, 32, 22, opacity), width=width)
    alpha = image.getchannel('A').filter(ImageFilter.GaussianBlur(2))
    # Fade the lower end; no hard decal border.
    fade = Image.new('L', image.size)
    fp = fade.load()
    for y in range(image.height):
        for x in range(image.width):
            fp[x, y] = round(255 * (1 - y / (image.height - 1)) ** .6)
    from PIL import ImageChops
    image.putalpha(ImageChops.multiply(alpha, fade))
    return image


def source_records():
    doc = json.loads((TEXTURES.parent / 'PROVENANCE.json').read_text(encoding='utf-8'))
    return [entry for entry in doc['assets'] if entry['asset_id'] in ('white_plaster_02', 'concrete_floor_worn_001','asphalt_03')]
