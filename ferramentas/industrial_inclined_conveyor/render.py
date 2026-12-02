"""Render four evidence views of the staged GLB without modifying it.

Run from the project root:
"C:/Program Files/Mixar/mixar.exe" -b --factory-startup -t 4 --python-exit-code 1 --python ferramentas/industrial_inclined_conveyor/render.py
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'output/industrial-inclined-conveyor/staging/final-b.glb'
MANIFEST = MODEL.parent / 'render-manifest.json'
RENDERS = ROOT / 'output/industrial-inclined-conveyor/renders'
SCRIPT = Path(__file__).resolve()
RESOLUTION = 1050


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def checkpoint(manifest):
    # Replace atomically so a reader never sees a partially written checkpoint.
    temporary = MANIFEST.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    temporary.replace(MANIFEST)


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
    bpy.context.view_layer.update()
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    if not meshes:
        raise RuntimeError('GLB contains no mesh objects')
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    if not all(math.isfinite(value) for point in points for value in point):
        raise RuntimeError('Model bounds are not finite')
    lo = Vector(tuple(min(point[i] for point in points) for i in range(3)))
    hi = Vector(tuple(max(point[i] for point in points) for i in range(3)))
    center = (lo + hi) / 2
    span = hi - lo
    size = max(span)
    if size <= 1e-6:
        raise RuntimeError('Model bounds are empty')

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x = scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('Render World')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes['Background']
    background.inputs['Color'].default_value = (0.16, 0.19, 0.23, 1)
    background.inputs['Strength'].default_value = 0.7
    try:
        scene.view_settings.view_transform = 'AgX'
    except (TypeError, ValueError):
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
        light = bpy.data.objects.new(name, data)
        scene.collection.objects.link(light)
        light.location = center + Vector(direction).normalized() * size * 2
        aim(light, center)
    camera_data = bpy.data.cameras.new('Render Camera')
    camera_data.type = 'ORTHO'
    camera_data.clip_end = size * 20
    camera = bpy.data.objects.new('Render Camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    RENDERS.mkdir(parents=True, exist_ok=True)
    manifest = {'status': 'in_progress', 'model': MODEL.relative_to(ROOT).as_posix(),
                'model_sha256': model_hash, 'script': SCRIPT.relative_to(ROOT).as_posix(),
                'script_sha256': script_hash, 'images': []}
    checkpoint(manifest)
    # Full views frame the complete imported bounds. The last view intentionally
    # crops in on the raised discharge end and belt/drive details.
    detail_target = Vector((lo.x + span.x * 0.77, center.y, lo.z + span.z * 0.72))
    views = [
        ('hero', (1.4, -2.5, 1.3), center),
        ('reverse', (-1.4, 2.5, 1.1), center),
        ('roof', (0.45, -0.65, 3.0), center),
        ('detail', (1.2, -2.0, 1.3), detail_target),
    ]
    for name, direction, target in views:
        if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
            raise RuntimeError('Model or script changed before ' + name)
        camera.location = target + Vector(direction).normalized() * size * 4
        aim(camera, target)
        bpy.context.view_layer.update()
        inverse = camera.matrix_world.inverted()
        projected = [inverse @ point for point in points]
        half = max(max(abs(point.x) for point in projected),
                   max(abs(point.y) for point in projected))
        camera_data.ortho_scale = max(half * 2 * 1.15, 1e-4)
        if name == 'detail':
            camera_data.ortho_scale = size * 0.48
        image_path = RENDERS / (name + '.png')
        scene.render.filepath = str(image_path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(image_path), check_existing=False)
        try:
            if tuple(image.size) != (RESOLUTION, RESOLUTION) or len(image.pixels[:]) != RESOLUTION * RESOLUTION * 4:
                raise RuntimeError('Unexpected decoded image dimensions: ' + name)
        finally:
            bpy.data.images.remove(image)
        if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
            raise RuntimeError('Model or script changed during ' + name)
        manifest['images'].append({'view': name, 'file': image_path.relative_to(ROOT).as_posix(),
                                   'sha256': sha(image_path)})
        checkpoint(manifest)
        print('CHECKPOINT', name, flush=True)
    if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
        raise RuntimeError('Model or script changed before completion')
    manifest['status'] = 'complete'
    checkpoint(manifest)
    print('COMPLETE', str(MANIFEST), flush=True)


if __name__ == '__main__':
    main()
