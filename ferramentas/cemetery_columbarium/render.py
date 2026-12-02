"""Reimport the columbarium GLB and render four inspection views in Mixar EEVEE.

Run from the project root:
"C:/Program Files/Mixar/mixar.exe" -b --factory-startup --threads 4 --python-exit-code 1 --python ferramentas/cemetery_columbarium/render.py
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / 'output/cemetery-columbarium'
OUT = OUTPUT / 'renders'
WIDTH, HEIGHT = 1200, 820


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    models = sorted((OUTPUT / 'round-b').glob('*.glb'))
    if not models:
        raise RuntimeError('No GLB found under %s' % OUTPUT)
    # Prefer the newest round by name; refuse ambiguity inside that round.
    latest_dir = max(p.parent for p in models)
    candidates = [p for p in models if p.parent == latest_dir]
    if len(candidates) != 1:
        raise RuntimeError('Ambiguous GLBs in %s: %s' % (latest_dir, candidates))
    model = candidates[0]
    print('RENDER_MODEL', model, flush=True)
    model_hash, script_hash = sha256(model), sha256(Path(__file__).resolve())
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    if 'FINISHED' not in bpy.ops.import_scene.gltf(filepath=str(model)):
        raise RuntimeError('GLB import failed')
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    points = [o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
    if not points or not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('Empty or non-finite mesh bounds')
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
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
    for transform in ('AgX', 'Filmic'):
        try:
            scene.view_settings.view_transform = transform
            break
        except TypeError:
            pass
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
    data = bpy.data.cameras.new('Inspection camera')
    data.type = 'ORTHO'
    data.clip_end = max(200, span * 20)
    camera = bpy.data.objects.new('Inspection camera', data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    # glTF +Z front maps to -Y in Blender. Detail is a close frontal view.
    views = [('front', (0.35, -2, 0.55), False),
             ('rear', (-0.6, 2, 0.6), False),
             ('detail', (0.12, -2, 0.15), True),
             ('top', (0, 0, 1), False)]
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = OUTPUT / 'render-manifest.json'
    # Remove an old manifest first; never advertise stale renders as current.
    manifest.unlink(missing_ok=True)
    images = []
    for name, direction, detail in views:
        direction = Vector(direction).normalized()
        camera.location = center + direction * max(span * 4, 20)
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        inverse = camera.rotation_euler.to_matrix().transposed()
        projected = [inverse @ (p - center) for p in points]
        full_scale = max(2 * max(abs(p.x) for p in projected),
                         2 * max(abs(p.y) for p in projected) * WIDTH / HEIGHT) * 1.18
        data.ortho_scale = full_scale * (0.55 if detail else 1.0)
        path = OUT / (name + '.png')
        path.unlink(missing_ok=True)
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if 'FINISHED' not in result or not path.is_file():
            raise RuntimeError('Render failed: ' + name)
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            pixels = image.pixels[:]
            if tuple(image.size) != (WIDTH, HEIGHT) or len(pixels) != WIDTH * HEIGHT * 4:
                raise RuntimeError('Incomplete PNG decode: ' + name)
            if max(pixels) - min(pixels) < 0.01:
                raise RuntimeError('Blank image: ' + name)
        finally:
            bpy.data.images.remove(image)
        if sha256(model) != model_hash or sha256(Path(__file__).resolve()) != script_hash:
            raise RuntimeError('Model or render script changed during rendering')
        images.append({'view': name, 'file': path.relative_to(ROOT).as_posix(), 'sha256': sha256(path)})
    manifest.write_text(json.dumps({'model_sha256': model_hash, 'render_script_sha256': script_hash,
                                    'images': images}, indent=2) + '\n', encoding='utf-8')
    print('RENDER_OK', model_hash, scene.render.engine, flush=True)


if __name__ == '__main__':
    main()
