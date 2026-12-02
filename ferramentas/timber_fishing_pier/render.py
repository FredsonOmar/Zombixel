"""Reimport the pier GLB and render four dry inspection views in Mixar.

Run after the builder finishes:
"C:/Program Files/Mixar/mixar.exe" -b --factory-startup --threads 4 --python-exit-code 1 --python ferramentas/timber_fishing_pier/render.py
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/timber-fishing-pier'
MODEL = OUT / 'round-a/pier_madeira.glb'
WIDTH, HEIGHT = 1200, 820


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def main():
    if not MODEL.is_file():
        raise FileNotFoundError('Missing model: ' + str(MODEL))
    model_hash = sha256(MODEL)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(MODEL))
    if 'FINISHED' not in result:
        raise RuntimeError('GLB import failed: ' + str(result))
    bpy.context.view_layer.update()
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    if not meshes:
        raise RuntimeError('Imported GLB has no meshes')
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    if not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('Non-finite model bounds')
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center = (lo + hi) / 2
    span = max(hi - lo)
    if span <= 0:
        raise RuntimeError('Empty model bounds')

    scene = bpy.context.scene
    try:
        scene.render.engine = 'BLENDER_EEVEE'
    except TypeError:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples'):
        scene.eevee.taa_render_samples = 32
    if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'use_gtao'):
        scene.eevee.use_gtao = True
    if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples') is False and hasattr(scene.eevee, 'taa_samples'):
        scene.eevee.taa_samples = 32
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('Dry inspection world')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.55, 0.60, 0.66, 1)
    background.inputs['Strength'].default_value = 0.7

    # Neutral dry inspection ground, not water or part of the exported GLB.
    bpy.ops.mesh.primitive_plane_add(size=150, location=(center.x, center.y, lo.z - 0.02))
    ground = bpy.data.materials.new('Dry inspection ground')
    ground.diffuse_color = (0.30, 0.31, 0.30, 1)
    bpy.context.object.data.materials.append(ground)

    def light(offset, energy, size):
        data = bpy.data.lights.new('Inspection light', 'AREA')
        data.energy = energy
        data.shape = 'DISK'
        data.size = size
        obj = bpy.data.objects.new('Inspection light', data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset)
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light((-6, -8, 12), 2400, 9)
    light((8, 1, 9), 1700, 8)
    light((-2, 10, 10), 2000, 8)
    camera_data = bpy.data.cameras.new('Inspection camera')
    camera_data.type = 'ORTHO'
    camera_data.clip_end = 200
    camera = bpy.data.objects.new('Inspection camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    # Plan: x=-3..3, y=0..9.4, z=0..1.4. Front is the y=0 end.
    # Reimported bounds, rather than those nominal numbers, frame the full views.
    detail_target = Vector((center.x, lo.y + (hi.y - lo.y) * 0.25,
                            lo.z + (hi.z - lo.z) * 0.45))
    views = [
        ('front', Vector((1.0, -1.5, 0.9)), center, None),
        ('rear', Vector((-1.0, 1.5, 0.9)), center, None),
        ('detail', Vector((1.0, -1.4, 1.2)), detail_target, 4.8),
        ('top', Vector((0.0, 0.0, 1.0)), center, None),
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    report = {'status': 'partial', 'model': relative(MODEL), 'model_sha256': model_hash,
              'renderer': 'Mixar / ' + scene.render.engine, 'resolution': [WIDTH, HEIGHT],
              'bounds_min': list(lo), 'bounds_max': list(hi), 'images': []}
    manifest = OUT / 'render-manifest.json'
    # A failed run must not leave a stale complete report.
    manifest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    for name, direction, target, scale in views:
        direction.normalize()
        camera.location = target + direction * max(span * 4, 20)
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        inverse = camera.rotation_euler.to_matrix().transposed()
        projected = [inverse @ (p - target) for p in points]
        camera_data.ortho_scale = scale or max(
            2 * max(abs(p.x) for p in projected),
            2 * max(abs(p.y) for p in projected) * WIDTH / HEIGHT) * 1.15
        path = OUT / (name + '.png')
        path.unlink(missing_ok=True)
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if 'FINISHED' not in result or not path.is_file():
            raise RuntimeError('Render failed: ' + name)
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != (WIDTH, HEIGHT):
                raise RuntimeError('Unexpected image dimensions: ' + name)
        finally:
            bpy.data.images.remove(image)
        if sha256(MODEL) != model_hash:
            raise RuntimeError('Model changed during rendering')
        report['images'].append({'view': name, 'file': relative(path), 'sha256': sha256(path),
                                 'intentional_detail': scale is not None})
        manifest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    report['status'] = 'complete'
    manifest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print('RENDER_OK', model_hash, scene.render.engine, flush=True)


if __name__ == '__main__':
    main()
