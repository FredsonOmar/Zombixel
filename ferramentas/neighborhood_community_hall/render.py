"""Render a finished community-hall GLB in a fresh, asset-local directory.

Run with Mixar: -b --factory-startup --python-exit-code 5 --python render.py --
    --input path/to/finished.glb --output path/to/new/capture-directory
Source coordinates are Z-up, with the front on negative Y. Blender's default
GLB importer restores this coordinate convention for a standard Blender export.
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
OUTPUT_ROOT = (ROOT / 'output' / 'neighborhood-community-hall').resolve()


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def look(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def light(name, position, target, energy, size):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy, data.shape, data.size = energy, 'DISK', size
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position
    look(obj, target)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', required=True, type=Path, help='Finished GLB to reimport')
    parser.add_argument('--output', required=True, type=Path, help='New directory under output/neighborhood-community-hall')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    source, dest = args.input.resolve(), args.output.resolve()
    if not source.is_file() or source.suffix.lower() != '.glb':
        raise ValueError('Input must be an existing GLB file')
    if dest == OUTPUT_ROOT or OUTPUT_ROOT not in dest.parents:
        raise ValueError('Output must be a new child directory of ' + str(OUTPUT_ROOT))
    if dest.exists():
        raise FileExistsError('Refusing to overwrite existing output: ' + str(dest))
    source_hash = sha(source)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(source))
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise ValueError('Imported GLB contains no meshes')
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center = (lo + hi) * 0.5
    extent = hi - lo
    radius = extent.length * 0.5
    if not math.isfinite(radius) or radius <= 0:
        raise ValueError('Invalid imported bounds')

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('Studio world')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.32, 0.39, 0.48, 1)
    bg.inputs['Strength'].default_value = 0.55
    bpy.ops.mesh.primitive_plane_add(size=radius * 30, location=(center.x, center.y, lo.z - radius * 0.003))
    floor = bpy.context.object
    floor.name = 'Presentation ground'
    mat = bpy.data.materials.new('Presentation ground material')
    mat.diffuse_color = (0.32, 0.35, 0.36, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (0.32, 0.35, 0.36, 1)
    bsdf.inputs['Roughness'].default_value = 0.85
    floor.data.materials.append(mat)
    light('Key', center + Vector((-2.0, -2.8, 4.0)) * radius, center, 190 * radius**2, radius * 3)
    light('Fill', center + Vector((3.0, -0.5, 2.4)) * radius, center, 110 * radius**2, radius * 3)
    light('Back', center + Vector((0.5, 3.0, 3.2)) * radius, center, 150 * radius**2, radius * 2.5)
    cam_data = bpy.data.cameras.new('Inspection camera')
    cam = bpy.data.objects.new('Inspection camera', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = 'ORTHO'
    cam_data.clip_end = radius * 100 + 100
    # Full views use a bounding-sphere fit with margin; detail intentionally crops.
    views = [
        ('whole_front', (1.6, -2.5, 1.25), center, radius * 2.55),
        ('opposite', (-1.6, 2.5, 1.25), center, radius * 2.55),
        ('elevated', (1.3, -1.6, 3.3), center, radius * 2.55),
        ('detail', (0.32, -3.0, 0.55), Vector((center.x, lo.y, lo.z + extent.z * 0.44)), max(extent.x * 0.62, extent.z * 0.58)),
    ]
    dest.mkdir(parents=True, exist_ok=False)
    records = []
    for name, direction, target, scale in views:
        cam.location = target + Vector(direction).normalized() * radius * 5
        look(cam, target)
        cam_data.ortho_scale = scale
        target_file = dest / (name + '.png')
        scene.render.filepath = str(target_file)
        bpy.ops.render.render(write_still=True)
        if not target_file.is_file() or target_file.stat().st_size == 0:
            raise RuntimeError('Missing render: ' + str(target_file))
        image = bpy.data.images.load(str(target_file), check_existing=False)
        if image.size[0] != 1200 or image.size[1] != 900:
            raise RuntimeError('Invalid render dimensions: ' + str(target_file))
        bpy.data.images.remove(image)
        records.append({'view': name, 'file': target_file.name, 'sha256': sha(target_file),
                        'camera': list(cam.location), 'target': list(target), 'ortho_scale': scale})
    if sha(source) != source_hash:
        raise RuntimeError('Input GLB changed during capture; discard this capture')
    manifest = {'input': str(source), 'sha256': source_hash, 'renderer_sha256': sha(Path(__file__)),
                'mixar_blender_version': bpy.app.version_string, 'engine': scene.render.engine,
                'bounds_min': list(lo), 'bounds_max': list(hi), 'views': records,
                'note': 'Detail crops intentionally. Pixel and independent visual review are still required.'}
    (dest / 'manifest.json').write_text(json.dumps(manifest, indent=2, allow_nan=False), encoding='utf-8')
    print('CAPTURE_COMPLETE', dest)


if __name__ == '__main__':
    main()
