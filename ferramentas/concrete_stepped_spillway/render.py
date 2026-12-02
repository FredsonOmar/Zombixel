"""Render a reimported GLB. From the repository root:

"C:/Program Files/Mixar/mixar.exe" -b --factory-startup --threads 4 --python-exit-code 1 --python ferramentas/concrete_stepped_spillway/render.py -- --model PATH_TO_FINAL.glb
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
OUT = ROOT / 'output/concrete-stepped-spillway/renders'
MANIFEST = ROOT / 'output/concrete-stepped-spillway/render-manifest.json'
WIDTH, HEIGHT = 1200, 820


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def label(path):
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path.resolve())


def corners(objects):
    return [obj.matrix_world @ Vector(c) for obj in objects for c in obj.bound_box]


def bounds(points):
    return (Vector([min(p[i] for p in points) for i in range(3)]),
            Vector([max(p[i] for p in points) for i in range(3)]))


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True, help='Path to the final GLB')
    model = Path(parser.parse_args(args).model).resolve()
    if not model.is_file() or model.suffix.lower() != '.glb':
        raise FileNotFoundError('Final GLB not found: ' + str(model))
    script = Path(__file__).resolve()
    model_hash, script_hash = sha256(model), sha256(script)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(model))
    if 'FINISHED' not in result:
        raise RuntimeError('GLB import failed: ' + str(result))
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    points = corners(meshes)
    if not points or not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('Empty or non-finite mesh bounds')
    lo, hi = bounds(points)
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
    elif hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_samples'):
        scene.eevee.taa_samples = 32
    else:
        raise RuntimeError('Cannot set EEVEE sampling to 32 on this Blender version')
    if hasattr(scene.eevee, 'use_gtao'):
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
            pass
    scene.view_settings.exposure = 0.3
    scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.55, 0.60, 0.66, 1)
    background.inputs['Strength'].default_value = 0.6

    bpy.ops.mesh.primitive_plane_add(size=span * 40, location=(center.x, center.y, lo.z - span * 0.003))
    ground = bpy.data.materials.new('Inspection ground')
    ground.diffuse_color = (0.65, 0.66, 0.65, 1)
    bpy.context.object.data.materials.append(ground)

    def light(direction, energy, light_size):
        data = bpy.data.lights.new('Inspection light', 'AREA')
        data.energy, data.shape, data.size = energy * span * span, 'DISK', light_size * span
        obj = bpy.data.objects.new('Inspection light', data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction) * span
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light((-1, -1.5, 2), 90, 1.5)
    light((1.5, 0.3, 1.5), 65, 1.2)
    light((-0.3, 1.5, 2), 75, 1.3)
    data = bpy.data.cameras.new('Inspection camera')
    data.type, data.clip_end = 'ORTHO', max(200, span * 30)
    camera = bpy.data.objects.new('Inspection camera', data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    # The longest horizontal axis is assumed to run down the channel. Elevated
    # oblique end views expose the treads and the two curbs rather than an outer wall.
    if size.x >= size.y:
        front, rear = Vector((-1, -0.42, 1.05)), Vector((1, 0.8, 1.35))
    else:
        front, rear = Vector((0.7, 1, 1.4)), Vector((-0.6, -1, 1.3))
    step_words = ('step', 'tread', 'degrau', 'escada', 'bed_')
    curb_words = ('curb', 'kerb', 'sidewall', 'wall', 'lateral', 'borda', 'mureta')
    def named(words):
        return [o for o in meshes if any(w in (o.name + ' ' + o.data.name).lower() for w in words)]
    steps, curbs = named(step_words), named(curb_words)
    # Focus on a central named step and its nearest named curb when possible.
    # Otherwise use a central portion of the entire channel, explicitly recorded.
    def obj_center(obj):
        low, high = bounds(corners([obj]))
        return (low + high) / 2
    selected = []
    if steps:
        selected.append(min(steps, key=lambda o: (obj_center(o) - center).length))
    if curbs:
        target = obj_center(selected[0]) if selected else center
        selected.append(min(curbs, key=lambda o: (obj_center(o) - target).length))
    if len(selected) == 2:
        step_center, curb_center = map(obj_center, selected)
        detail_target = step_center.lerp(curb_center, 0.72)
        detail_target.z = step_center.z * 0.35 + curb_center.z * 0.65
        detail_points = None
        method = 'inner interface between named components: ' + ', '.join(o.name for o in selected)
    else:
        detail_target, detail_points = center, None
        method = 'center fallback; no named steps or curbs; visibility requires review'
    views = [('front', front, center, points), ('rear', rear, center, points),
             ('top', Vector((0.15, -0.65, 2.5)), center, points),
             ('detail', Vector((1, -0.65, 1.65)), detail_target, detail_points)]
    OUT.mkdir(parents=True, exist_ok=True)
    report = {'status': 'partial', 'model': label(model), 'model_sha256': model_hash,
              'render_script': label(script), 'render_script_sha256': script_hash,
              'renderer': 'Mixar / ' + scene.render.engine, 'samples': 32, 'threads': 4,
              'resolution': [WIDTH, HEIGHT], 'detail_target_method': method,
              'front_rear_convention': 'different azimuths at opposite elevated channel ends; longest horizontal axis assumed channel direction',
              'images': []}

    def checkpoint():
        MANIFEST.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    checkpoint()
    for name, direction, target, framed in views:
        direction.normalize()
        camera.location = target + direction * max(span * 4, 20)
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        if framed:
            inverse = camera.rotation_euler.to_matrix().transposed()
            projected = [inverse @ (p - target) for p in framed]
            data.ortho_scale = max(2 * max(abs(p.x) for p in projected),
                                   2 * max(abs(p.y) for p in projected) * WIDTH / HEIGHT) * 1.18
        else:
            data.ortho_scale = span * 0.42
        data.ortho_scale = max(data.ortho_scale, span * 0.1)
        path = OUT / (name + '.png')
        path.unlink(missing_ok=True)
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if 'FINISHED' not in result or not path.is_file():
            raise RuntimeError('Render failed: ' + name)
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != (WIDTH, HEIGHT):
                raise RuntimeError('Image dimensions failed: ' + name)
            image.pixels[:]
        finally:
            bpy.data.images.remove(image)
        if sha256(model) != model_hash or sha256(script) != script_hash:
            raise RuntimeError('Model or render script changed during rendering')
        report['images'].append({'view': name, 'file': label(path), 'sha256': sha256(path)})
        checkpoint()
    report['status'] = 'complete'
    checkpoint()
    print('RENDER_OK', model_hash, scene.render.engine, flush=True)


if __name__ == '__main__':
    main()
