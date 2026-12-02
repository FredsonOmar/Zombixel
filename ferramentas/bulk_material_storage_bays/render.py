"""Render only staging/final-b.glb reimported in an isolated Mixar session.

Run: Mixar -b --factory-startup -t 4 --python-exit-code 5 --python ferramentas/bulk_material_storage_bays/render.py
Front is assumed -Y in Mixar's Z-up coordinates. 'roof' is an overhead view
of this deliberately roofless asset. Inspect all outputs before acceptance.
"""
from pathlib import Path
import hashlib
import json
import math

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = Path(__file__).resolve()
CLAIM = ROOT / 'ferramentas/bulk_material_storage_bays/ownership.json'
PRODUCTION = ROOT / 'ferramentas/bulk_material_storage_bays/production.json'
OUT = ROOT / 'output/bulk-material-storage-bays/staging'
MODEL = OUT / 'final-b.glb'
OWNER = 'fuel-market-urban-industrial-follow-on'
VIEWS = ('hero', 'reverse', 'roof', 'detail')


def guard():
    claim = json.loads(CLAIM.read_text(encoding='utf-8'))
    production = json.loads(PRODUCTION.read_text(encoding='utf-8'))
    if (claim.get('asset_id') != 'bulk_material_storage_bays'
            or production.get('asset_id') != 'bulk_material_storage_bays'
            or claim.get('owner') != OWNER or production.get('owner') != OWNER
            or claim.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending')
            or hashlib.sha256(claim.get('token', '').encode()).hexdigest() != '00ad8b3d645d16de086cb476a602cd80608be3d7826430e79c9829926aa8b30a'):
        raise RuntimeError('Ownership/status guard failed; no render output authorized')


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def light(scene, name, kind, location, target, energy, size=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    if size is not None:
        data.shape = 'DISK'
        data.size = size
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (target - obj.location).to_track_quat('-Z', 'Y').to_euler()


def main():
    guard()
    if not MODEL.is_file():
        raise FileNotFoundError('Awaiting staging/final-b.glb: ' + str(MODEL))
    model_hash, script_hash = sha(MODEL), sha(SCRIPT)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(MODEL))
    if 'FINISHED' not in result:
        raise RuntimeError('GLB reimport failed: ' + str(result))
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('Reimported GLB has no meshes')
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('Non-finite imported bounds')
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center = (lo + hi) / 2
    size = max(hi - lo)
    if size <= 0:
        raise RuntimeError('Empty imported bounds')
    print('REIMPORTED BOUNDS', tuple(lo), tuple(hi))

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1000, 650
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    if not scene.world:
        scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.6, .65, .7, 1)
    bg.inputs['Strength'].default_value = .45
    scene.view_settings.view_transform = 'AgX'
    light(scene, 'Inspection sun', 'SUN', center + Vector((size, -size, size * 2)), center, 2.5)
    light(scene, 'Inspection fill', 'AREA', center + Vector((size, -size, size * 1.5)), center,
          900 * size * size / 100, size * 1.5)
    bpy.ops.mesh.primitive_plane_add(size=size * 7, location=(center.x, center.y, lo.z - .015))
    ground = bpy.context.object
    ground.name = 'inspection_ground_NOT_IN_ASSET'
    mat = bpy.data.materials.new('inspection_ground')
    mat.diffuse_color = (.20, .20, .19, 1)
    ground.data.materials.append(mat)
    camera_data = bpy.data.cameras.new('Inspection camera')
    camera_data.type = 'ORTHO'
    camera = bpy.data.objects.new('Inspection camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.clip_end = size * 20 + 100
    configurations = [
        ('hero', (1.15, -1.8, .9)),
        ('reverse', (-1.15, 1.8, .9)),
        ('roof', (0.8, -1.0, 3.0)),
        ('detail', (0.18, -1.0, .32)),
    ]
    records = []
    aspect = 1000 / 650
    for name, direction in configurations:
        guard()
        if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
            raise RuntimeError('Model or script changed during rendering')
        target = center.copy()
        if name == 'detail':
            target = Vector((center.x, lo.y + (hi.y - lo.y) * .23, lo.z + (hi.z - lo.z) * .45))
        camera.location = target + Vector(direction).normalized() * (size * 4)
        camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
        inverse = camera.rotation_euler.to_quaternion().inverted()
        projected = [inverse @ (p - target) for p in points]
        scale = max(2 * max(abs(p.x) for p in projected),
                    2 * max(abs(p.y) for p in projected) * aspect) * 1.16
        camera_data.ortho_scale = scale * (.50 if name == 'detail' else 1.0)
        path = OUT / (name + '.png')
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in result or not path.is_file():
            raise RuntimeError('Render failed: ' + str(path))
        records.append({'view': name, 'file': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)})

    # Build a 2x2 contact sheet directly from the four rendered PNGs, without
    # importing or changing the GLB. Rows: hero/reverse, roof/detail.
    guard()
    canvas = np.zeros((1300, 2000, 4), dtype=np.float32)
    for index, record in enumerate(records):
        image = bpy.data.images.load(str(ROOT / record['file']), check_existing=False)
        try:
            if tuple(image.size) != (1000, 650):
                raise RuntimeError('Unexpected render image dimensions')
            pixels = np.empty(1000 * 650 * 4, dtype=np.float32)
            image.pixels.foreach_get(pixels)
            row, col = divmod(index, 2)
            canvas[(1-row)*650:(2-row)*650, col*1000:(col+1)*1000] = pixels.reshape(650, 1000, 4)
        finally:
            bpy.data.images.remove(image)
    board = bpy.data.images.new('Inspection board', width=2000, height=1300, alpha=True)
    board.pixels.foreach_set(canvas.ravel())
    board.filepath_raw = str(OUT / 'board.png')
    board.file_format = 'PNG'
    board.save()
    bpy.data.images.remove(board)
    board_path = OUT / 'board.png'
    if not board_path.is_file():
        raise RuntimeError('Board output missing')
    guard()
    if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
        raise RuntimeError('Model or script changed during rendering; manifest not written')
    if any(sha(ROOT / item['file']) != item['sha256'] for item in records):
        raise RuntimeError('Render changed while board was generated')
    manifest = {'status': 'complete', 'model': MODEL.relative_to(ROOT).as_posix(),
                'model_sha256': model_hash, 'script': SCRIPT.relative_to(ROOT).as_posix(),
                'script_sha256': script_hash, 'renderer': 'Mixar / Cycles',
                'resolution': [1000, 650], 'samples': 8, 'threads': 4,
                'assumptions': 'Front -Y, Z-up. Roof means overhead; model has no roof. Detail is cropped. Visual review required.',
                'bounds_min': list(lo), 'bounds_max': list(hi), 'images': records,
                'board': {'file': board_path.relative_to(ROOT).as_posix(), 'sha256': sha(board_path),
                          'resolution': [2000, 1300], 'layout_top_to_bottom': [['hero', 'reverse'], ['roof', 'detail']]}}
    (OUT / 'render-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print('Rendered reimported GLB and board; visual inspection required')


if __name__ == '__main__':
    main()
