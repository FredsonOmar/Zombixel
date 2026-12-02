"""Render the actual reimported GLB. Inspect all views before acceptance.

Mixar Z-up; camera framing and stall detail require visual inspection.
"""
from pathlib import Path
import hashlib
import json
import math
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/covered_market_pavilion/pavilhao_feira.glb'
OUT = ROOT / 'output/covered-market-pavilion'
SCRIPT = Path(__file__).resolve()
VIEWS = [('hero', (1.15, -1.8, .75)), ('reverse', (-1.15, 1.8, .75)),
         ('roof', (1.0, -1.3, 2.6)), ('detail', (0, -1.0, .35))]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def reusable(model_hash, script_hash):
    try:
        data = json.loads((OUT / 'render-manifest.json').read_text(encoding='utf-8'))
        rows = data['images']
        return (data['status'] == 'complete' and data['model_sha256'] == model_hash
                and data['script_sha256'] == script_hash and len(rows) == len(VIEWS)
                and {x['view'] for x in rows} == {x[0] for x in VIEWS}
                and all(x['file'] == (OUT / (x['view'] + '.png')).relative_to(ROOT).as_posix()
                        and sha(ROOT / x['file']) == x['sha256'] for x in rows))
    except (OSError, KeyError, ValueError, TypeError):
        return False


if not MODEL.is_file():
    raise FileNotFoundError(f'Model not yet available: {MODEL}')
model_hash, script_hash = sha(MODEL), sha(SCRIPT)
if reusable(model_hash, script_hash):
    print('REUSED: four hash-bound renders match the unchanged model and script')
else:
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(MODEL))
    if 'FINISHED' not in result:
        raise RuntimeError(f'GLB import failed: {result}')
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('Reimported GLB contains no meshes')
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('Non-finite imported bounds')
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center = (lo + hi) / 2
    size = max(hi - lo)
    if size <= 0:
        raise RuntimeError('Invalid model bounds')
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
    sun_data = bpy.data.lights.new('Inspection sun', 'SUN')
    sun_data.energy = 2.5
    sun_data.angle = .08
    sun = bpy.data.objects.new('Inspection sun', sun_data)
    scene.collection.objects.link(sun)
    sun.location = center + Vector((size, -size, size * 2))
    sun.rotation_euler = (center - sun.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.mesh.primitive_plane_add(size=size * 7, location=(center.x, center.y, lo.z - .015))
    ground = bpy.context.object
    ground.name = 'inspection_ground_NOT_IN_ASSET'
    mat = bpy.data.materials.new('inspection_ground')
    mat.diffuse_color = (.20, .20, .19, 1)
    ground.data.materials.append(mat)
    lamp_data = bpy.data.lights.new('Inspection fill', 'AREA')
    lamp_data.energy = 900 * size * size / 100
    lamp_data.shape = 'DISK'
    lamp_data.size = size * 1.5
    lamp = bpy.data.objects.new('Inspection fill', lamp_data)
    scene.collection.objects.link(lamp)
    lamp.location = center + Vector((size, -size, size * 1.5))
    lamp.rotation_euler = (center - lamp.location).to_track_quat('-Z', 'Y').to_euler()
    camera_data = bpy.data.cameras.new('Inspection camera')
    camera_data.type = 'ORTHO'
    camera = bpy.data.objects.new('Inspection camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    aspect = 1000 / 650
    records = []
    for name, direction in VIEWS:
        target = center.copy()
        view_points=points
        if name == 'detail':
            selected=[o for o in meshes if o.name.startswith('Stall_0_')]
            view_points=[o.matrix_world@Vector(c) for o in selected for c in o.bound_box]
            target=(Vector([min(p[i] for p in view_points) for i in range(3)])+Vector([max(p[i] for p in view_points) for i in range(3)]))/2
            # Inspection-only light inside the aisle, not a fixture in the GLB.
            data=bpy.data.lights.new('Stall inspection fill','AREA');data.energy=120;data.size=2
            light=bpy.data.objects.new('Stall inspection fill',data);scene.collection.objects.link(light)
            light.location=Vector((target.x,-1.0,2.3));light.rotation_euler=(target-light.location).to_track_quat('-Z','Y').to_euler()
        camera.location = target + Vector(direction).normalized() * (2.8 if name == 'detail' else size*4)
        camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
        inverse = camera.rotation_euler.to_quaternion().inverted()
        projected = [inverse @ (p - target) for p in view_points]
        camera_data.ortho_scale = max(2 * max(abs(p.x) for p in projected),
                                      2 * max(abs(p.y) for p in projected) * aspect) * 1.16
        camera_data.clip_end = size * 20 + 100
        path = OUT / (name + '.png')
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in result or not path.is_file():
            raise RuntimeError(f'Render failed: {path}')
        records.append({'view': name, 'file': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)})
    if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
        raise RuntimeError('Model or render script changed during rendering; manifest not published')
    manifest = {'status': 'complete', 'model': MODEL.relative_to(ROOT).as_posix(),
                'model_sha256': model_hash, 'script_sha256': script_hash,
                'renderer': 'Mixar / Cycles', 'resolution': [1000, 650], 'samples': 8, 'threads': 4,
                'assumptions': 'Front assumed -Y in Mixar Z-up; inspect framing and unobstructed stall details.',
                'images': records}
    (OUT / 'render-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print('Rendered four views from reimported GLB; visual inspection required')
