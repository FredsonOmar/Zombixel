"""Reimport an explicit GLB and capture four inspection views in Mixar.

Run Mixar headless with --python-exit-code and pass --glb after `--`.
Outputs are fixed and existing captures are never overwritten.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output' / 'neighborhood-community-hall' / 'parent-render'
NAMES = ('whole', 'opposite', 'top', 'detail')
RESOLUTION = 1100


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb', required=True, help='Exact GLB to reimport')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    model = Path(args.glb).resolve(strict=True)
    if not model.is_file() or model.suffix.lower() != '.glb':
        raise ValueError('Input must be an existing GLB file')
    parent = ROOT / 'output' / 'neighborhood-community-hall'
    if OUT.is_symlink() or OUT.resolve().parent != parent.resolve():
        raise ValueError('Unsafe output directory')
    paths = {name: OUT / ('render-' + name + '.png') for name in NAMES}
    report = OUT / 'render-manifest.json'
    for path in [*paths.values(), report]:
        if path.is_symlink() or path.resolve().parent != OUT.resolve() or path.exists():
            raise FileExistsError('Unsafe or existing output: ' + str(path))
    model_hash, script_hash = sha(model), sha(Path(__file__))

    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    if 'FINISHED' not in bpy.ops.import_scene.gltf(filepath=str(model)):
        raise RuntimeError('GLB import failed')
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == 'MESH']
    if not meshes:
        raise ValueError('GLB contains no imported meshes')
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    engines = [item.identifier for item in scene.render.bl_rna.properties['engine'].enum_items]
    if 'BLENDER_EEVEE' not in engines:
        raise RuntimeError('Mixar EEVEE unavailable: ' + repr(engines))
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    if hasattr(scene.eevee, 'use_gtao'):
        scene.eevee.use_gtao = True
        scene.eevee.gtao_distance = .25
        scene.eevee.gtao_factor = 1.1
    scene.render.resolution_x = scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'
    scene.world = bpy.data.worlds.new('Community hall inspection world')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (.38, .40, .42, 1)
    background.inputs['Strength'].default_value = .35
    lights = []
    for name, pos, power, size in (
        ('key', (-8, -10, 13), 2400, 6),
        ('fill', (8, -7, 9), 1600, 7),
        ('rear', (4, 9, 12), 2400, 6),
        ('top', (-4, 2, 15), 1200, 5),
    ):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy, data.shape, data.size = power, 'DISK', size
        data.use_shadow = True
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (Vector((0, 0, 2.2)) - obj.location).to_track_quat('-Z', 'Y').to_euler()
        lights.append(dict(name=name, type='AREA', position=pos, target=[0, 0, 2.2], power=power, size=size, shadow=True))
    data = bpy.data.cameras.new('Community hall inspection')
    data.type = 'ORTHO'
    data.clip_start, data.clip_end = .01, 100
    camera = bpy.data.objects.new('Community hall inspection', data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    # Front faces source -Y. Detail contains the front wall/roof join and full roof;
    # lower foundation is intentionally cropped only in that view.
    views = (
        ('whole', (10, -14, 8), (0, 0, 2.1), 10.2),
        ('opposite', (-11, 14, 8), (0, 0, 2.1), 10.2),
        ('top', (6, -9, 16), (0, 0, 2.1), 10.5),
        ('detail', (1, -14, 5.7), (0, -.4, 3.0), 8.0),
    )
    detail_points = [Vector((x,y,z)) for x in (-3.3,3.3) for y in (-2.3,2.3) for z in (1.05,4.6)]
    OUT.mkdir(parents=True, exist_ok=True)
    records = {}
    for name, pos, target, scale in views:
        if sha(model) != model_hash or sha(Path(__file__)) != script_hash:
            raise RuntimeError('Input or script changed during rendering')
        path = paths[name]
        if path.exists() or path.is_symlink():
            raise FileExistsError(str(path))
        camera.location = pos
        camera.rotation_euler = (Vector(target) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        data.ortho_scale = scale
        bpy.context.view_layer.update()
        checked_points = detail_points if name == 'detail' else points
        projected = [world_to_camera_view(scene, camera, point) for point in checked_points]
        bounds = {'min': [min(p[i] for p in projected) for i in (0, 1)],
                  'max': [max(p[i] for p in projected) for i in (0, 1)]}
        if not all(.02 <= p.x <= .98 and .02 <= p.y <= .98 and data.clip_start < p.z < data.clip_end for p in projected):
            raise ValueError('Required region outside frame: ' + name + ' ' + repr(bounds))
        scene.render.filepath = str(path)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError('Render failed: ' + name)
        # Loading and reading the entire buffer forces decoding, not just header parsing.
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            width, height = image.size
            pixels = list(image.pixels[:])
            if (width, height) != (RESOLUTION, RESOLUTION) or len(pixels) != width * height * 4:
                raise ValueError('PNG decode/dimensions failed: ' + name)
            if not all(math.isfinite(v) for v in pixels):
                raise ValueError('Non-finite decoded pixels: ' + name)
            rgb = pixels[0::4] + pixels[1::4] + pixels[2::4]
            if max(pixels[3::4]) <= 0 or max(rgb) - min(rgb) < .02:
                raise ValueError('PNG is transparent or uniform: ' + name)
            pixel_range = [min(rgb), max(rgb)]
        finally:
            bpy.data.images.remove(image)
        records[name] = dict(file=path.name, sha256=sha(path), source_sha256=model_hash,
                             camera=pos, target=target, projection='ORTHO', ortho_scale=scale,
                             projected_required_bounds=bounds, decoded_size=[width, height],
                             decoded_rgb_range=pixel_range,
                             crop_intent='front windows/upper door/wall-to-hip-roof contact and roof with margins; foundation intentionally cropped' if name == 'detail' else 'complete imported assembly')
    if sha(model) != model_hash or sha(Path(__file__)) != script_hash:
        raise RuntimeError('Input or script changed during rendering')
    if report.exists() or report.is_symlink():
        raise FileExistsError(str(report))
    manifest = dict(status='complete', source=str(model), source_sha256=model_hash,
                    script_sha256=script_hash, engine=scene.render.engine,
                    mixar_version=bpy.app.version_string, imported_meshes=len(meshes),
                    resolution=[RESOLUTION, RESOLUTION], samples=32,
                    view_transform=scene.view_settings.view_transform,
                    world_color=[.38, .40, .42, 1], world_strength=.35, lights=lights,
                    detail_region={'x': [-3.3,3.3], 'y': [-2.3,2.3], 'z': [1.05,4.6]}, views=records,
                    limitations='Reimported unmodified GLB; framing uses specified Z-up coordinates. No visual approval or engine runtime validation implied.')
    with report.open('x', encoding='utf-8') as handle:
        json.dump(manifest, handle, indent=2, allow_nan=False)
    print('Render manifest:', report)


if __name__ == '__main__':
    main()