"""Reimport the GLB for inspection. Run from the repository root:

"C:/Program Files/Mixar/mixar.exe" -b --factory-startup --threads 4 --python-exit-code 1 --python ferramentas/road_noise_barrier/render.py
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'output/road-noise-barrier/round-a/barreira_acustica.glb'
OUTPUT = ROOT / 'output/road-noise-barrier'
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


def mesh_corners(objects):
    return [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]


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
    points = mesh_corners(meshes)
    if not points or not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('Empty or non-finite mesh bounds')
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center, size = (lo + hi) / 2, hi - lo
    span = max(size)
    if span <= 0 or size.z <= 0:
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
    for transform in ('AgX', 'Filmic'):
        try:
            scene.view_settings.view_transform = transform
            break
        except TypeError:
            continue
    scene.view_settings.exposure = 0.5
    scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.55, 0.60, 0.66, 1)
    background.inputs['Strength'].default_value = 0.65

    bpy.ops.mesh.primitive_plane_add(size=span * 40, location=(center.x, center.y, lo.z - span * 0.003))
    ground = bpy.data.materials.new('Inspection ground')
    ground.diffuse_color = (0.65, 0.66, 0.65, 1)
    bpy.context.object.data.materials.append(ground)

    def light(direction, energy, light_size):
        data = bpy.data.lights.new('Inspection light', 'AREA')
        data.energy = energy * span * span
        data.shape = 'DISK'
        data.size = light_size * span
        obj = bpy.data.objects.new('Inspection light', data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction) * span
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light((-1, -1.5, 2), 100, 1.5)
    light((1.5, 0.3, 1.5), 70, 1.2)
    light((-0.3, 1.5, 2), 80, 1.3)
    camera_data = bpy.data.cameras.new('Inspection camera')
    camera_data.type = 'ORTHO'
    camera_data.clip_end = max(200, span * 30)
    camera = bpy.data.objects.new('Inspection camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    # Infer the broad side from horizontal bounds; front/rear are opposing
    # inspection sides, not a claim about the author's intended facing.
    if size.x >= size.y:
        front = Vector((0.18, -1, 0.16))
        rear = Vector((-0.18, 1, 0.16))
    else:
        front = Vector((-1, -0.18, 0.16))
        rear = Vector((1, 0.18, 0.16))
    # Aim at a named joint/base when available; otherwise inspect the central
    # lower wall. The method is disclosed rather than implying joint coverage.
    words = ('joint', 'junta', 'emenda', 'base', 'foot', 'sapata', 'post', 'poste')
    candidates = [o for o in meshes if any(w in (o.name + ' ' + o.data.name).lower() for w in words)]
    if candidates:
        def score(obj):
            p = sum((obj.matrix_world @ Vector(c) for c in obj.bound_box), Vector()) / 8
            return abs(p.x - center.x) + abs(p.y - center.y) + abs(p.z - lo.z) * 0.5
        selected = min(candidates, key=score)
        detail_target = sum(mesh_corners([selected]), Vector()) / 8
        detail_target.z = lo.z + size.z * 0.20
        detail_method = 'central lower wall near named component: ' + selected.name
    else:
        detail_target = Vector((center.x, center.y, lo.z + size.z * 0.25))
        detail_method = 'central lower wall fallback; inspect joint and base visibility'
    views = [('front', front, center, points), ('rear', rear, center, points),
             ('detail', front + Vector((0, 0, 0.12)), detail_target, None),
             ('top', Vector((0, 0, 1)), center, points)]
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = OUTPUT / 'render-manifest.json'
    report = {'status': 'partial', 'model': relative(MODEL), 'model_sha256': model_hash,
              'render_script': relative(Path(__file__)), 'render_script_sha256': script_hash,
              'renderer': 'Mixar / ' + scene.render.engine, 'resolution': [WIDTH, HEIGHT],
              'detail_target_method': detail_method,
              'front_rear_convention': 'opposite broad sides inferred from bounds', 'images': []}

    def checkpoint():
        manifest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    checkpoint()
    for name, direction, target, framed_points in views:
        direction.normalize()
        camera.location = target + direction * max(span * 4, 20)
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        if framed_points is not None:
            inverse = camera.rotation_euler.to_matrix().transposed()
            projected = [inverse @ (p - target) for p in framed_points]
            camera_data.ortho_scale = max(2 * max(abs(p.x) for p in projected),
                                          2 * max(abs(p.y) for p in projected) * WIDTH / HEIGHT) * 1.18
        else:
            camera_data.ortho_scale = max(size.z * 0.8, span * 0.12)
        camera_data.ortho_scale = max(camera_data.ortho_scale, span * 0.01)
        path = OUT / (name + '.png')
        path.unlink(missing_ok=True)
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if 'FINISHED' not in result or not path.is_file():
            raise RuntimeError('Render failed: ' + name)
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != (WIDTH, HEIGHT) or len(image.pixels[:]) != WIDTH * HEIGHT * 4:
                raise RuntimeError('Image decode/dimensions failed: ' + name)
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
