"""Reimport an owned GLB and create hero/reverse/detail inspection renders.

Run with Mixar, for example (replace all placeholders with actual paths/values):
  "C:/Program Files/Mixar/mixar.exe" -b --factory-startup --python-exit-code 5 \
    --python "C:/Projects/jogo godot 2/ferramentas/industrial_wall_ladder/render_staging.py" -- \
    --model "C:/Projects/jogo godot 2/output/industrial-wall-ladder/producer/builds/<candidate>.glb" \
    --out "C:/Projects/jogo godot 2/output/industrial-wall-ladder/producer/renders/<new-attempt>" \
    --hero-eye X Y Z --hero-target X Y Z --hero-scale METERS \
    --reverse-eye X Y Z --reverse-target X Y Z --reverse-scale METERS \
    --detail-eye X Y Z --detail-target X Y Z --detail-scale METERS

Camera coordinates are Mixar/Blender world coordinates (Z up), in meters.
Choose the detail to include the supported box, base and adjacent joint. Review
all actual pixels: passing image checks does not guarantee a useful view.
Output is append-only; use a new attempt directory for every run.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = (ROOT / 'output/industrial-wall-ladder/producer').resolve()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def options():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--model', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    for name in ('hero', 'reverse', 'detail'):
        p.add_argument('--' + name + '-eye', required=True, nargs=3, type=float)
        p.add_argument('--' + name + '-target', required=True, nargs=3, type=float)
        p.add_argument('--' + name + '-scale', required=True, type=float)
    return p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


def main():
    args = options()
    claim = json.loads((ROOT / 'ferramentas/industrial_wall_ladder/ownership.json').read_text(encoding='utf8'))
    if claim.get('asset_id') != 'industrial_wall_ladder' or claim.get('owner') != 'workshop-shed-continuous-wall-ladder':
        raise ValueError('owner mismatch')
    model, out = args.model.resolve(), args.out.resolve()
    if not model.is_relative_to(BASE / 'builds') or not model.is_file() or model.suffix.lower() != '.glb':
        raise ValueError('model must be an existing GLB within the owned builds directory')
    if not out.is_relative_to(BASE / 'renders') or out == BASE / 'renders' or out.exists():
        raise ValueError('output must be a new directory under the owned renders directory')
    views = []
    for name in ('hero', 'reverse', 'detail'):
        eye, target, scale = (getattr(args, name + suffix) for suffix in ('_eye', '_target', '_scale'))
        if not all(math.isfinite(v) for v in eye + target + [scale]) or scale <= 0 or eye == target:
            raise ValueError('invalid camera parameters for ' + name)
        views.append({'name': name, 'eye': eye, 'target': target, 'ortho_scale': scale})

    import bpy
    from mathutils import Vector
    model_hash, recipe_hash = digest(model), digest(Path(__file__))
    out.mkdir(parents=True, exist_ok=False)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(model))
    meshes = [ob for ob in bpy.context.scene.objects if ob.type == 'MESH']
    if not meshes:
        raise ValueError('imported GLB contains no mesh objects')
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.render.resolution_x, scene.render.resolution_y = 1100, 850
    scene.render.resolution_percentage = 100
    # Explicit ambient fill: world.color alone does not configure node lighting.
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.32, 0.32, 0.32, 1.0)
    background.inputs['Strength'].default_value = 1.5
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    # Lights follow the center and size of the hero framing, not the origin.
    center = Vector(views[0]['target'])
    radius = views[0]['ortho_scale']
    for direction, power, size in [((-1, -1, 2), 950, 1.2), ((1, 1, 1.5), 800, 1), ((1, -1, 1), 350, 1)]:
        data = bpy.data.lights.new('Area', 'AREA')
        data.energy, data.shape, data.size = power * radius * radius / 16, 'DISK', size * radius
        ob = bpy.data.objects.new('Area', data)
        scene.collection.objects.link(ob)
        ob.location = center + Vector(direction) * radius
        ob.rotation_euler = (center - ob.location).to_track_quat('-Z', 'Y').to_euler()
    camera = bpy.data.cameras.new('Inspection')
    cam = bpy.data.objects.new('Inspection', camera)
    scene.collection.objects.link(cam)
    scene.camera, camera.type = cam, 'ORTHO'
    files = {}
    for view in views:
        cam.location = Vector(view['eye'])
        cam.rotation_euler = (Vector(view['target']) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        camera.ortho_scale = view['ortho_scale']
        path = out / (view['name'] + '.png')
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != (1100, 850) or image.channels != 4:
                raise ValueError('invalid PNG dimensions/channels: ' + str(path))
            pixels = image.pixels[:]
            rgb = pixels[0::4] + pixels[1::4] + pixels[2::4]
            alpha = pixels[3::4]
            if not alpha or max(alpha) <= 0 or max(rgb) - min(rgb) < 0.01:
                raise ValueError('empty or uniform render: ' + str(path))
            files[path.name] = {'sha256': digest(path), 'width': image.size[0], 'height': image.size[1],
                                'alpha_min': min(alpha), 'alpha_max': max(alpha),
                                'rgb_min': min(rgb), 'rgb_max': max(rgb)}
        finally:
            bpy.data.images.remove(image)
    if digest(model) != model_hash or digest(Path(__file__)) != recipe_hash:
        raise RuntimeError('model or recipe changed during rendering; do not use these renders')
    manifest = {'model': str(model), 'sha256': model_hash, 'recipe_sha256': recipe_hash,
                'images': files, 'views': views, 'renderer': bpy.app.version_string,
                'pixel_check': 'decoded PNG dimensions, nonzero alpha and RGB range; visual review still required'}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2, allow_nan=False) + '\n', encoding='utf8')


if __name__ == '__main__':
    main()
