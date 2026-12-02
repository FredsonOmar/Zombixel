"""Bounded renders of exact kit exports; run Mixar --python render.py -- START COUNT."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
TOOL = Path(__file__).parent
ASSETS = ROOT / 'assets/environment_3d/hospital_wayfinding_lighting'
OUT = ROOT / 'output/hospital-wayfinding-lighting'
OUT.mkdir(parents=True, exist_ok=True)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
start, count = (int(args[0]), int(args[1])) if args else (0, 15)
scope = json.loads((TOOL / 'manifest.json').read_text(encoding='utf-8'))
items = [(i['id'], state) for i in scope['items'] for state in i['states']]
manifest_path = OUT / 'render-manifest.json'
records = json.loads(manifest_path.read_text(encoding='utf-8'))['images'] if manifest_path.exists() else []


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


for ident, state in items[start:start + count]:
    slug = ident + '__' + state
    model = ASSETS / (slug + '.glb')
    digest = sha(model)
    for record in records:
        if record['slug'] == slug and record['model_sha256'] != digest:
            raise ValueError('Existing render belongs to a different GLB; archive it before replacing: ' + slug)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(model))
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    target, span = (lo + hi) / 2, max(hi - lo)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 6
    scene.render.resolution_x, scene.render.resolution_y = 1100, 850
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (.65, .65, .65, 1)
    bg.inputs['Strength'].default_value = .7
    scene.view_settings.view_transform = 'AgX'
    direction = Vector((.28, -1, .16))
    key_direction = Vector((1, -2, 2))
    if ident == 'ceiling_fixture':
        direction = Vector((1, -2, -1.45))
        key_direction = Vector((1, -2, -3))
    for offset, energy in [(key_direction, 90), (Vector((-2, 1, 1)), 35)]:
        bpy.ops.object.light_add(type='AREA')
        lamp = bpy.context.object
        lamp.location = target + offset * span
        lamp.rotation_euler = (target - lamp.location).to_track_quat('-Z', 'Y').to_euler()
        lamp.data.energy = energy * span * span
        lamp.data.shape = 'DISK'
        lamp.data.size = span * 2
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.location = target + direction.normalized() * span * 4
    camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
    inverse = camera.rotation_euler.to_quaternion().inverted()
    projected = [inverse @ (p - target) for p in points]
    aspect = scene.render.resolution_x / scene.render.resolution_y
    camera.data.ortho_scale = max(2 * max(abs(p.x) for p in projected), 2 * max(abs(p.y) for p in projected) * aspect) * 1.18
    camera.data.clip_start = .001
    camera.data.clip_end = max(100, span * 20)
    scene.camera = camera
    image = OUT / (slug + '.png')
    previous_time = image.stat().st_mtime_ns if image.exists() else 0
    scene.render.filepath = str(image)
    result = bpy.ops.render.render(write_still=True)
    if 'FINISHED' not in result or image.stat().st_mtime_ns <= previous_time or sha(model) != digest:
        raise RuntimeError('No fresh stable-model render: ' + slug)
    records = [r for r in records if r['slug'] != slug]
    records.append({'id': ident, 'state': state, 'slug': slug, 'file': image.relative_to(ROOT).as_posix(), 'sha256': sha(image), 'model_sha256': digest, 'renderer': 'Mixar / Cycles'})
    manifest_path.write_text(json.dumps({'images': records}, indent=2, ensure_ascii=False), encoding='utf-8')
    print('RENDERED', slug, flush=True)
