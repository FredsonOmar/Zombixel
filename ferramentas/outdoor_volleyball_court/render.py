"""Render a reimported volleyball-court GLB with Mixar EEVEE.

From the project root:
"C:/Program Files/Mixar/mixar.exe" -b --factory-startup --threads 4 --python-exit-code 1 --python ferramentas/outdoor_volleyball_court/render.py -- "output/outdoor-volleyball-court/court_a.glb"

The optional argument after -- selects the GLB; the path above is the default.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / 'output/outdoor-volleyball-court'
WIDTH, HEIGHT = 1100, 850


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if len(args) > 1:
        raise ValueError('Expected at most one GLB path after --')
    model = Path(args[0]) if args else ROOT / 'output/outdoor-volleyball-court/court_a.glb'
    model = model.resolve()
    if model.suffix.lower() != '.glb' or not model.is_file():
        raise FileNotFoundError('GLB not found: ' + str(model))
    model_hash, script_hash = digest(model), digest(Path(__file__))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    if 'FINISHED' not in bpy.ops.import_scene.gltf(filepath=str(model)):
        raise RuntimeError('GLB import failed')
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if not points or not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('GLB has empty or non-finite mesh bounds')
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center, span = (lo + hi) / 2, max(hi - lo)
    if span <= 0:
        raise RuntimeError('GLB has degenerate bounds')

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
        raise RuntimeError('Cannot set EEVEE render samples to 32')
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('Neutral inspection world')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.55, 0.55, 0.55, 1)
    bg.inputs['Strength'].default_value = 0.4
    bpy.ops.mesh.primitive_plane_add(size=span * 40, location=(center.x, center.y, lo.z - 0.025))
    floor = bpy.context.object
    floor.name = 'Neutral inspection floor (not in GLB)'
    material = bpy.data.materials.new('Neutral inspection floor')
    material.diffuse_color = (0.32, 0.32, 0.32, 1)
    floor.data.materials.append(material)
    for direction, power, size in [((1, -2, 3), 55, 2), ((-2, -0.5, 2), 28, 2), ((0, 2, 3), 40, 1.5)]:
        data = bpy.data.lights.new('Inspection light', 'AREA')
        data.energy, data.shape, data.size = power * span * span, 'DISK', size * span
        light = bpy.data.objects.new('Inspection light', data)
        scene.collection.objects.link(light)
        light.location = center + Vector(direction) * span
        light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
    data = bpy.data.cameras.new('Inspection camera')
    data.type, data.clip_end = 'ORTHO', max(200, span * 20)
    camera = bpy.data.objects.new('Inspection camera', data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    # Authored coordinates: net spans Y, its near post and foot are at y=-4.65.
    target = Vector((0, -4.65, 1.2))
    detail_points = [target + Vector((x, y, z)) for x in (-1.1, 1.1)
                     for y in (-1.1, 1.1) for z in (-1.25, 1.35)]
    views = [('whole', (1.2, -1.5, 1.3), center, points),
             ('opposite', (-1.2, -1.5, 1.3), center, points),
             ('top', (0, 0, 1), center, points),
             ('detail', (1.5, -1.8, 1.25), target, detail_points)]
    OUTPUT.mkdir(parents=True, exist_ok=True)
    report_path = OUTPUT / 'render-manifest.json'
    report = {'status': 'partial', 'model': str(model), 'model_sha256': model_hash,
              'script_sha256': script_hash, 'renderer': 'Mixar ' + scene.render.engine,
              'resolution': [WIDTH, HEIGHT], 'samples': 32, 'images': []}

    def checkpoint():
        report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    checkpoint()
    for name, direction, aim, frame in views:
        v = Vector(direction).normalized()
        camera.location = aim + v * max(span * 4, 20)
        camera.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler()
        inverse = camera.rotation_euler.to_matrix().transposed()
        projected = [inverse @ (p - aim) for p in frame]
        data.ortho_scale = max(2 * max(abs(p.x) for p in projected),
                               2 * max(abs(p.y) for p in projected) * WIDTH / HEIGHT) * 1.16
        path = OUTPUT / (name + '.png')
        path.unlink(missing_ok=True)
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in result or not path.is_file():
            raise RuntimeError('Render failed: ' + name)
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != (WIDTH, HEIGHT) or len(image.pixels[:]) != WIDTH * HEIGHT * 4:
                raise RuntimeError('Invalid image: ' + name)
        finally:
            bpy.data.images.remove(image)
        if digest(model) != model_hash or digest(Path(__file__)) != script_hash:
            raise RuntimeError('Input GLB or script changed during rendering')
        report['images'].append({'view': name, 'file': str(path.relative_to(ROOT)).replace('\\', '/'),
                                 'sha256': digest(path), 'camera': list(camera.location),
                                 'target': list(aim), 'ortho_scale': data.ortho_scale})
        checkpoint()
    report['status'] = 'complete'
    checkpoint()
    print('RENDER_OK', model_hash, flush=True)


if __name__ == '__main__':
    main()
