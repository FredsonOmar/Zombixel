"""Render the staged GLB, without modifying or exporting the model.

Run: mixar.exe -b --factory-startup -t 4 --python-exit-code 1 --python ferramentas/industrial_bulk_hopper/render.py
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'output/industrial-bulk-hopper/staging/final-b.glb'
STAGING = MODEL.parent
RENDERS = ROOT / 'output/industrial-bulk-hopper/renders'
MANIFEST = STAGING / 'render-manifest.json'
SCRIPT = Path(__file__).resolve()


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def checkpoint(manifest):
    MANIFEST.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def main():
    if not MODEL.is_file():
        raise FileNotFoundError('Staged GLB does not exist: ' + str(MODEL))
    model_hash, script_hash = sha(MODEL), sha(SCRIPT)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    if sha(MODEL) != model_hash:
        raise RuntimeError('GLB changed during import')
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('GLB contains no mesh objects')
    points = [o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center = (lo + hi) / 2
    span = hi - lo
    size = max(span)
    if not math.isfinite(size) or size <= 1e-6:
        raise RuntimeError('Model bounds invalid')

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x = scene.render.resolution_y = 1050
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('Render World')
    scene.world.color = (0.19, 0.19, 0.19)
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.16, 0.19, 0.23, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.7
    try:
        scene.view_settings.view_transform = 'AgX'
    except TypeError:
        pass
    for name, direction, strength, width in [
        ('Key', (4, -6, 8), 2200, 5),
        ('Fill', (-5, -2, 4), 1400, 5),
        ('Rim', (2, 6, 7), 2600, 4),
    ]:
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = strength * size * size / 25
        data.shape = 'DISK'
        data.size = width * size / 5
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction).normalized() * size * 2
        aim(obj, center)
    camera_data = bpy.data.cameras.new('Render Camera')
    camera_data.type = 'ORTHO'
    camera = bpy.data.objects.new('Render Camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    RENDERS.mkdir(parents=True, exist_ok=True)
    manifest = {'status': 'in_progress', 'model_sha256': model_hash,
                'script_sha256': script_hash, 'images': []}
    checkpoint(manifest)
    views = [
        ('hero', (1.5, -2, 1.05), center, 1.0),
        ('reverse', (-1.5, 2, 0.9), center, 1.0),
        ('roof', (0.8, -1.0, 2.7), center, 1.0),
        ('detail', (0.10, -0.15, -1), Vector((center.x, center.y, 2.20)), 1.0),
    ]
    for view, direction, target, zoom in views:
        if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
            raise RuntimeError('Model or script changed before ' + view)
        camera.location = target + Vector(direction).normalized() * size * 4
        aim(camera, target)
        # Compute an orthographic frame from the imported bounds in camera space.
        inv = camera.matrix_world.copy()
        bpy.context.view_layer.update()
        inv = camera.matrix_world.inverted()
        projected = [inv @ p for p in points]
        half = max(max(abs(p.x) for p in projected), max(abs(p.y) for p in projected))
        camera_data.ortho_scale = max(half * 2 * 1.15 * zoom, 1e-4)
        if view=='detail':camera_data.ortho_scale=2.35
        camera_data.clip_end = size * 20
        image_path = RENDERS / (view + '.png')
        scene.render.filepath = str(image_path)
        bpy.ops.render.render(write_still=True)
        # Force actual image decoding before the checkpoint; verify dimensions.
        image = bpy.data.images.load(str(image_path), check_existing=False)
        try:
            if tuple(image.size) != (1050, 1050) or len(image.pixels[:]) != 1050 * 1050 * 4:
                raise RuntimeError('Unexpected decoded image dimensions: ' + view)
        finally:
            bpy.data.images.remove(image)
        if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
            raise RuntimeError('Model or script changed during ' + view)
        manifest['images'].append({'view': view, 'file': image_path.relative_to(ROOT).as_posix(),
                                   'sha256': sha(image_path)})
        checkpoint(manifest)
        print('CHECKPOINT', view, flush=True)
    if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
        raise RuntimeError('Model or script changed before completion')
    manifest['status'] = 'complete'
    checkpoint(manifest)
    print('COMPLETE', str(MANIFEST), flush=True)


if __name__ == '__main__':
    main()
