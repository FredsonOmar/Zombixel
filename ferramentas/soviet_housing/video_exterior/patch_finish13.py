"""Review 13: localized mineral repairs on the existing wall base-color atlas.

Interface: apply_wall_repairs(atlas, aged) -> new PIL RGB image. Pass the
review12 wall atlas itself, not the aggregate source tile. The caller owns GLB
extraction/replacement, staging, and preservation verification. No files are
read or written here; no geometry, UVs, or other material slots are touched.
Coordinates follow macro_fields.uv_wall for the 18-bay front facade. Shapes are
art-directed approximations, not traced or sampled from the reference image.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

WALL_WIDTH = 72.0
WALL_HEIGHT = 16.1
ATLAS_SIZE = (8192, 2048)

# Each footprint stays above its actual opening head or outside its jamb.
# Different outlines and incomplete spans deliberately avoid window rings.
_PATCHES = (
    # Central bay, floor 1: head y = .55 + 2.7 + 2.16 = 5.41.
    ((6.92,5.43),(7.01,5.59),(7.28,5.65),(7.53,5.62),
     (7.76,5.71),(7.99,5.61),(8.08,5.45),(7.81,5.43),
     (7.56,5.46),(7.28,5.42)),
    # Same bay, floor 2: head y = 8.11, shorter and offset.
    ((6.55,8.55),(6.57,8.70),(6.69,8.68),(6.95,8.61),
     (7.22,8.52),(7.45,8.44),(7.73,8.39),(7.94,8.33),
     (8.12,8.21),(8.13,8.13),(7.91,8.15),(7.65,8.13),
     (7.40,8.16),(7.11,8.14),(6.91,8.24),(6.74,8.40)),
    # Left staggered bay, floor 1: head y = 6.60.
    ((3.98,6.62),(4.06,6.78),(4.27,6.84),(4.52,6.80),
     (4.76,6.90),(4.99,6.82),(5.12,6.65),(4.91,6.62),
     (4.62,6.65),(4.32,6.61)),
    # One partial right jamb only, central floor 2, x = 8.08 opening edge.
    ((8.10,7.10),(8.24,7.17),(8.30,7.38),(8.26,7.59),
     (8.33,7.78),(8.25,7.98),(8.10,8.02),(8.11,7.78),
     (8.09,7.50),(8.11,7.28)),
)


def apply_wall_repairs(atlas, aged):
    """Return a repaired copy; `aged` is a boolean condition selector.

    Only nonzero local-mask pixels are modified. UV1 atlas dimensions and mode
    are checked explicitly to prevent accidentally treating a tile as the atlas.
    A low-opacity neutral mineral glaze retains the original aggregate detail.
    """
    if not isinstance(atlas, Image.Image) or atlas.size != ATLAS_SIZE or atlas.mode != 'RGB':
        raise ValueError('expected the 8192x2048 RGB review12 wall atlas')
    if not isinstance(aged, bool):
        raise TypeError('aged must be bool')
    width, height = atlas.size
    # Crop per polygon: bounded allocations and an exactly unchanged exterior.
    result = atlas.copy()
    for patch_index, polygon in enumerate(_PATCHES):
        vertices = [((x + 27.0) * width / WALL_WIDTH,
                     (WALL_HEIGHT - y) * height / WALL_HEIGHT) for x, y in polygon]
        margin = 3
        left = max(0, int(min(x for x, _ in vertices)) - margin)
        top = max(0, int(min(y for _, y in vertices)) - margin)
        right = min(width, int(max(x for x, _ in vertices)) + margin + 1)
        bottom = min(height, int(max(y for _, y in vertices)) + margin + 1)
        mask = Image.new('L', (right-left, bottom-top), 0)
        ImageDraw.Draw(mask).polygon([(x-left, y-top) for x, y in vertices], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(1.15))
        # Local chromatic desaturation plus lift, rather than opaque mortar paint:
        # spatial aggregate contrast remains visible through the treatment.
        source = np.asarray(result.crop((left, top, right, bottom)), dtype=np.float32)
        luminance = source.mean(axis=2, keepdims=True)
        # A repaired mineral surface softens the coarse aggregate rather than
        # retaining it at full contrast beneath a barely visible colour glaze.
        tone = np.array([145, 139, 121] if aged else [158, 152, 135], dtype=np.float32)
        mineral = tone + (luminance-120)*.26 + (source-luminance)*.18
        # A bounded, stable local coverage field breaks the solid polygon/decal
        # reading. It never changes pixels outside the original soft footprint.
        rng=np.random.default_rng(130041+patch_index*37)
        field=Image.fromarray(np.uint8(rng.uniform(40,255,(9,13))),'L').resize(mask.size,Image.Resampling.BICUBIC)
        coverage=.46+.54*np.asarray(field,dtype=np.float32)/255.0
        pores=Image.fromarray(np.uint8(rng.uniform(0,255,(bottom-top,right-left))),'L').filter(ImageFilter.GaussianBlur(.55))
        coverage*=.74+.26*np.asarray(pores,dtype=np.float32)/255.0
        alpha = np.asarray(mask, dtype=np.float32)[..., None] * coverage[...,None] * ((.88 if aged else .70) / 255.0)
        pixels = np.uint8(np.clip(source + (mineral-source)*alpha, 0, 255))
        # Quantization must never change pixels outside the footprint.
        result.paste(Image.fromarray(pixels, 'RGB'), (left, top))
    return result
