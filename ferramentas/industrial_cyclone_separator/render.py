"""Render the exported GLB in Mixar (Blender-compatible bpy), not the source scene.

Run with --python-exit-code 5 and pass optional arguments after `--`.
The output directory must not exist; failed attempts are intentionally retained.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = ROOT / 'output/industrial-cyclone-separator/raw-build-v2/cyclone_a.glb'
RENDER_ROOT = ROOT / 'output/industrial-cyclone-separator/renders'


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, default=DEFAULT_MODEL)
    parser.add_argument('--output', type=Path, default=RENDER_ROOT,
                        help='Fresh renders directory or fresh child of renders')
    return parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])


def point_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def area_light(name, position, target, energy, size):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position
    point_at(obj, target)


def main():
    args = arguments()
    model = args.model.resolve()
    output = args.output.resolve()
    root = RENDER_ROOT.resolve()
    if output != root and root not in output.parents:
        raise ValueError('Output must be renders or a descendant of renders')
    if not model.is_file() or model.suffix.lower() != '.glb':
        raise FileNotFoundError('GLB not found: ' + str(model))
    if output.exists():
        raise FileExistsError('Fresh output directory required: ' + str(output))
    model_hash = sha256(model)
    script_hash = sha256(Path(__file__).resolve())
    # mkdir without exist_ok protects existing evidence, including failed attempts.
    output.mkdir(parents=True, exist_ok=False)

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(model))
    if 'FINISHED' not in result:
        raise RuntimeError('glTF import failed: ' + repr(result))
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('Imported GLB contains no mesh objects')
    corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if not all(math.isfinite(v) for p in corners for v in p):
        raise ValueError('Non-finite imported bounds')
    lo = Vector(tuple(min(p[i] for p in corners) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in corners) for i in range(3)))
    center = (lo + hi) * 0.5
    extent = hi - lo
    span = max(extent)
    if span <= 1e-8:
        raise ValueError('Degenerate imported bounds')

    scene = bpy.context.scene
    engines = {item.identifier for item in scene.render.bl_rna.properties['engine'].enum_items}
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else 'BLENDER_EEVEE'
    scene.render.resolution_x = scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    world = bpy.data.worlds.new('Render world')
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.17, 0.19, 0.22, 1)
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.7
    area_light('Key', center + Vector((4, -6, 7)) * span, center, 1200 * span**2, 4 * span)
    area_light('Fill', center + Vector((-5, -2, 3)) * span, center, 850 * span**2, 5 * span)
    area_light('Rim', center + Vector((2, 5, 5)) * span, center, 1400 * span**2, 3 * span)
    cam_data = bpy.data.cameras.new('Inspection camera')
    cam = bpy.data.objects.new('Inspection camera', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = 'ORTHO'
    cam_data.clip_start = span * 0.001
    cam_data.clip_end = span * 50

    # Frame contact: cylindrical lower wall, upper beam and the legs' connections.
    detail_center = Vector((center.x, center.y, lo.z + extent.z * 0.68))
    views = [
        ('whole', Vector((4, -6, 3.2)), center, True),
        ('opposite', Vector((-4, 6, 2.8)), center, True),
        ('top', Vector((0, 0, 1)), center, True),
        ('detail', Vector((4, -6, 2.0)), detail_center, False),
    ]
    images = {}
    for name, direction, target, fit_all in views:
        cam.location = target + direction.normalized() * (span * 8)
        point_at(cam, target)
        bpy.context.view_layer.update()
        inv = cam.matrix_world.inverted()
        projected = [inv @ p for p in corners]
        if fit_all:
            # Symmetric around target, accounting for depth and all transformed corners.
            radius = max(max(abs(p.x), abs(p.y)) for p in projected)
            cam_data.ortho_scale = max(radius * 2.3, span * 0.01)
        else:
            cam_data.ortho_scale = span * 0.57
        path = output / (name + '.png')
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        # Decode the saved PNG and verify dimensions and non-uniform visible pixels.
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != (1100, 1100) or image.channels < 3:
                raise RuntimeError('Invalid PNG dimensions/channels: ' + str(path))
            pixels = image.pixels[:]
            channels = image.channels
            samples = [tuple(pixels[i:i + 3]) for i in range(0, len(pixels), channels * 97)]
            if not samples or max(max(p[c] for p in samples) - min(p[c] for p in samples) for c in range(3)) < 0.01:
                raise RuntimeError('PNG appears uniform: ' + str(path))
        finally:
            bpy.data.images.remove(image)
        images[name] = {'file': path.name, 'sha256': sha256(path), 'width': 1100, 'height': 1100,
                        'camera_location': list(cam.location), 'camera_target': list(target),
                        'ortho_scale': cam_data.ortho_scale}
        print('Rendered', path, flush=True)
    if sha256(model) != model_hash or sha256(Path(__file__).resolve()) != script_hash:
        raise RuntimeError('Model or script changed during rendering; manifest not written')
    manifest = {'model': str(model), 'model_sha256': model_hash,
                'script': str(Path(__file__).resolve()), 'script_sha256': script_hash,
                'import': 'bpy.ops.import_scene.gltf', 'engine': scene.render.engine,
                'imported_mesh_objects': len(meshes), 'bounds_min': list(lo), 'bounds_max': list(hi),
                'detail_note': 'Lower vessel and frame connection; not selected by component name.', 'images': images}
    with (output / 'manifest.json').open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
    print('Manifest:', output / 'manifest.json', flush=True)


if __name__ == '__main__':
    main()
