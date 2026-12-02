"""Reimport the washhouse GLB and render inspection views with Mixar EEVEE.

Run from the repository root:
"C:/Program Files/Mixar/mixar.exe" -b --factory-startup --threads 4 --python-exit-code 1 --python ferramentas/rural_washhouse/render.py
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'output/rural-washhouse/round-a/lavadouro_comunitario.glb'
OUTPUT = ROOT / 'output/rural-washhouse'
OUT = OUTPUT / 'renders'
WIDTH, HEIGHT = 1200, 820


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def corners(objects):
    return [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]


def bounds(points):
    if not points or not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('Empty or non-finite mesh bounds')
    return (Vector([min(p[i] for p in points) for i in range(3)]),
            Vector([max(p[i] for p in points) for i in range(3)]))


def main():
    if not MODEL.is_file():
        raise FileNotFoundError('Missing model: ' + str(MODEL))
    model_hash, script_hash = sha256(MODEL), sha256(Path(__file__))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(MODEL))
    if 'FINISHED' not in result:
        raise RuntimeError('GLB import failed: ' + str(result))
    bpy.context.view_layer.update()
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    points = corners(meshes)
    lo, hi = bounds(points)
    center = (lo + hi) / 2
    span = max(hi - lo)
    if span <= 0:
        raise RuntimeError('Degenerate model bounds')

    scene = bpy.context.scene
    try:
        scene.render.engine = 'BLENDER_EEVEE'
    except TypeError:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples'):
        scene.eevee.taa_render_samples = 32
    if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'use_gtao'):
        scene.eevee.use_gtao = True
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    # Use a highlight-compressing display transform where available.
    for transform in ('AgX', 'Filmic'):
        try:
            scene.view_settings.view_transform = transform
            break
        except TypeError:
            continue
    scene.view_settings.exposure = -0.5
    scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.55, 0.60, 0.66, 1)
    background.inputs['Strength'].default_value = 0.35

    bpy.ops.mesh.primitive_plane_add(size=span * 40, location=(center.x, center.y, lo.z - span * 0.003))
    ground = bpy.data.materials.new('Inspection ground')
    ground.diffuse_color = (0.30, 0.31, 0.30, 1)
    bpy.context.object.data.materials.append(ground)

    def light(direction, energy, size):
        data = bpy.data.lights.new('Inspection light', 'AREA')
        data.energy = energy * span * span
        data.shape = 'DISK'
        data.size = size * span
        obj = bpy.data.objects.new('Inspection light', data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction) * span
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light((-1, -1.5, 2), 35, 1.5)
    light((1.5, 0.3, 1.5), 22, 1.2)
    light((-0.3, 1.5, 2), 25, 1.3)
    camera_data = bpy.data.cameras.new('Inspection camera')
    camera_data.type = 'ORTHO'
    camera_data.clip_end = max(200, span * 20)
    camera = bpy.data.objects.new('Inspection camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    # Prefer actual named basin/scrub meshes. If names were lost in export,
    # frame the upper center from above instead of aiming at a vertical wall.
    keywords = ('tanque', 'basin', 'washbasin', 'cuba', 'scrub', 'esfrega')
    detail_meshes = [obj for obj in meshes if any(k in (obj.name + ' ' + obj.data.name).lower() for k in keywords)]
    if detail_meshes:
        detail_points = corners(detail_meshes)
        detail_lo, detail_hi = bounds(detail_points)
        detail_target = (detail_lo + detail_hi) / 2
        detail_method = 'named basin/scrub meshes'
    else:
        detail_target = Vector((center.x, center.y, lo.z + (hi.z - lo.z) * 0.65))
        detail_points = []
        detail_method = 'upper-center fallback; inspect whether basins are visible'
    views = [
        ('front', Vector((1, -1.5, 1)), center, points),
        ('rear', Vector((-1, 1.5, 1)), center, points),
        ('detail', Vector((0.65, -1, 2.2)), detail_target, detail_points),
        ('top', Vector((0, 0, 1)), center, points),
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = OUTPUT / 'render-manifest.json'
    report = {'status': 'partial', 'model_sha256': model_hash,
              'render_script_sha256': script_hash, 'model': relative(MODEL),
              'renderer': 'Mixar / ' + scene.render.engine,
              'resolution': [WIDTH, HEIGHT], 'detail_target_method': detail_method,
              'images': []}

    def checkpoint():
        manifest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    checkpoint()
    for name, direction, target, framed_points in views:
        direction.normalize()
        camera.location = target + direction * max(span * 4, 20)
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        inverse = camera.rotation_euler.to_matrix().transposed()
        projected = [inverse @ (p - target) for p in framed_points]
        if projected:
            camera_data.ortho_scale = max(2 * max(abs(p.x) for p in projected),
                                          2 * max(abs(p.y) for p in projected) * WIDTH / HEIGHT) * 1.18
        else:
            camera_data.ortho_scale = span * 0.65
        camera_data.ortho_scale = max(camera_data.ortho_scale, span * 0.1)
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
            # Reading the pixel buffer forces a complete decode before checkpointing.
            if len(image.pixels[:]) != WIDTH * HEIGHT * 4:
                raise RuntimeError('Incomplete image decode: ' + name)
        finally:
            bpy.data.images.remove(image)
        if sha256(MODEL) != model_hash or sha256(Path(__file__)) != script_hash:
            raise RuntimeError('Model or render script changed during rendering')
        report['images'].append({'view': name, 'file': relative(path), 'sha256': sha256(path)})
        checkpoint()
    report['status'] = 'complete'
    checkpoint()
    print('RENDER_OK', model_hash, scene.render.engine, flush=True)


if __name__ == '__main__':
    main()
