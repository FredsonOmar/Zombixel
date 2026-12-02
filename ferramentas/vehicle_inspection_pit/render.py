"""Render the reimported inspection pit GLB; never overwrite earlier previews.

From the project root, for example:
"C:/Program Files/Mixar/mixar.exe" -b --factory-startup -t 4 --python-exit-code 5 --python ferramentas/vehicle_inspection_pit/render.py
"""
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output' / 'vehicle-inspection-pit'
MODEL = OUT / 'round-a' / 'fosso_inspecao.glb'
MANIFEST = OUT / 'render-manifest.json'
SCRIPT = Path(__file__).resolve()
RESOLUTION = 1200


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def aim(obj, target):
    obj.rotation_euler = (target - obj.location).to_track_quat('-Z', 'Y').to_euler()


def main():
    if not MODEL.is_file():
        raise FileNotFoundError('GLB não encontrado: ' + str(MODEL))
    model_hash, script_hash = sha(MODEL), sha(SCRIPT)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    if sha(MODEL) != model_hash:
        raise RuntimeError('GLB alterado durante importação')
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('GLB sem malhas')
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center, span = (lo + hi) / 2, hi - lo
    size = max(span)
    if not all(math.isfinite(v) for p in points for v in p) or size <= 1e-6:
        raise RuntimeError('Limites inválidos')

    scene = bpy.context.scene
    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
        scene.eevee.taa_render_samples = 32
    except (TypeError, AttributeError):
        scene.render.engine = 'BLENDER_EEVEE'
        scene.eevee.taa_render_samples = 32
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x = scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.18, 0.21, 0.25, 1)
    bg.inputs['Strength'].default_value = 0.8
    for name, direction, power, width in [
        ('Key', (4, -6, 8), 2200, 5),
        ('Fill', (-5, -2, 4), 1600, 5),
        ('Rim', (2, 6, 7), 2400, 4),
    ]:
        light = bpy.data.lights.new(name, 'AREA')
        light.energy = power * size * size / 25
        light.shape = 'DISK'
        light.size = width * size / 5
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction).normalized() * size * 2
        aim(obj, center)
    cam_data = bpy.data.cameras.new('Inspection camera')
    cam_data.type = 'ORTHO'
    cam = bpy.data.objects.new('Inspection camera', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.clip_end = max(size * 30, 100)

    # Each run gets a new immutable directory; even failed captures are preserved.
    run = OUT / 'renders' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run.mkdir(parents=True, exist_ok=False)
    images = []
    for name, direction in [('front', (1.5, -2.3, 1.6)),
                            ('rear', (-1.6, 2.3, 1.2)),
                            ('top', (0.05, -0.08, 4)),
                            ('detail', (1.5, -2.3, 2.5))]:
        if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
            raise RuntimeError('Modelo ou receita alterados antes de ' + name)
        cam.location = center + Vector(direction).normalized() * size * 4
        aim(cam, center)
        bpy.context.view_layer.update()
        projected = [cam.matrix_world.inverted() @ p for p in points]
        half = max(max(abs(p.x) for p in projected), max(abs(p.y) for p in projected))
        cam_data.ortho_scale = max(2 * half * (0.65 if name == 'detail' else 1.15), 1e-4)
        path = run / (name + '.png')
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != (RESOLUTION, RESOLUTION):
                raise RuntimeError('Imagem inválida: ' + str(path))
        finally:
            bpy.data.images.remove(image)
        images.append({'view': name, 'file': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)})
    if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
        raise RuntimeError('Modelo ou receita alterados durante renders')
    manifest = {'status': 'complete', 'model': MODEL.relative_to(ROOT).as_posix(),
                'model_sha256': model_hash, 'script': SCRIPT.relative_to(ROOT).as_posix(),
                'script_sha256': script_hash, 'blender_version': bpy.app.version_string,
                'engine': scene.render.engine, 'samples': 32, 'threads': 4,
                'resolution': [RESOLUTION, RESOLUTION], 'images': images}
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Manifesto:', MANIFEST, flush=True)


if __name__ == '__main__':
    main()
