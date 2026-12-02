"""Render four inspection views of the reimported garage GLB in Mixar.

Run only after the model is available. The inspection ground and lighting are
not exported into the asset. Front assumes the authored facade faces -Y in
Mixar's Z-up coordinates; verify that assumption against the resulting views.
"""
from pathlib import Path
import hashlib
import json
import math

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / 'assets/environment_3d/neighborhood_garage_row/garagens_bairro.glb'
OUT = ROOT / 'output/neighborhood-garage-row'


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


if not GLB.is_file():
    raise FileNotFoundError(f'Build the GLB first: {GLB}')
model_hash = sha256(GLB)
script_hash = sha256(Path(__file__).resolve())
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
result = bpy.ops.import_scene.gltf(filepath=str(GLB))
if 'FINISHED' not in result:
    raise RuntimeError(f'GLB import failed: {result}')
meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
if not meshes:
    raise RuntimeError('Imported GLB contains no mesh objects')
bpy.context.view_layer.update()
points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
if not all(math.isfinite(value) for point in points for value in point):
    raise RuntimeError('Non-finite imported mesh bounds')
lo = Vector([min(p[i] for p in points) for i in range(3)])
hi = Vector([max(p[i] for p in points) for i in range(3)])
center = (lo + hi) / 2
size = max(hi - lo)
if size <= 0:
    raise RuntimeError('Invalid imported mesh bounds')
print('IMPORTED_BOUNDS_Z_UP', tuple(lo), tuple(hi), 'EXTENTS', tuple(hi - lo))

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 8
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1000, 650
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
if scene.world is None:
    scene.world = bpy.data.worlds.new('Inspection world')
scene.world.use_nodes = True
nodes = scene.world.node_tree.nodes
background = nodes.get('Background')
sky = nodes.new('ShaderNodeTexSky')
sky_types = {item.identifier for item in sky.bl_rna.properties['sky_type'].enum_items}
sky.sky_type = 'NISHITA' if 'NISHITA' in sky_types else 'MULTIPLE_SCATTERING'
sky.sun_elevation = math.radians(38)
sky.sun_rotation = math.radians(125)
sky.sun_disc = False
scene.world.node_tree.links.new(sky.outputs['Color'], background.inputs['Color'])
background.inputs['Strength'].default_value = .18
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = -.20

sun_data = bpy.data.lights.new('Daylight', 'SUN')
sun_data.energy = 3.0
sun_data.angle = .035
sun = bpy.data.objects.new('Daylight', sun_data)
scene.collection.objects.link(sun)
sun.location = center + Vector((size, -size, size * 2))
sun.rotation_euler = (center - sun.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=size * 7, location=(center.x, center.y, lo.z - .015))
ground = bpy.context.object
ground.name = 'inspection_ground_NOT_IN_ASSET'
ground_mat = bpy.data.materials.new('inspection_ground')
ground_mat.use_nodes = True
shader = ground_mat.node_tree.nodes.get('Principled BSDF')
shader.inputs['Base Color'].default_value = (.16, .16, .15, 1)
shader.inputs['Roughness'].default_value = .96
ground.data.materials.append(ground_mat)
light_data = bpy.data.lights.new('Preview key', 'AREA')
light_data.energy = 1200 * size * size / 100
light_data.shape = 'DISK'
light_data.size = size * 1.5
light = bpy.data.objects.new('Preview key', light_data)
scene.collection.objects.link(light)
light.location = center + Vector((size, -size, size * 2))
light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
cam_data = bpy.data.cameras.new('Preview camera')
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('Preview camera', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
aspect = scene.render.resolution_x / scene.render.resolution_y
records = []
views = [('hero', (1, -1, .45)), ('detail', (0, -1, .08)),
         ('reverse', (-1, 1, .8)), ('roof', (1, -1, 2.5))]
for name, direction in views:
    selected = [obj for obj in meshes if obj.name.startswith(('Portao_2','Junta_2','Tira_2','Ferragem_2','Puxador_2','Soleira_2'))] if name == 'detail' else meshes
    view_points = [obj.matrix_world @ Vector(corner) for obj in selected for corner in obj.bound_box]
    target = (Vector([min(p[i] for p in view_points) for i in range(3)]) + Vector([max(p[i] for p in view_points) for i in range(3)])) / 2
    cam.location = target + Vector(direction).normalized() * size * 4
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    rotation = cam.rotation_euler.to_quaternion().inverted()
    projected = [rotation @ (p - target) for p in view_points]
    half_w = max(abs(p.x) for p in projected)
    half_h = max(abs(p.y) for p in projected)
    cam_data.ortho_scale = max(2 * half_w, 2 * half_h * aspect) * 1.15
    cam_data.clip_end = size * 20 + 100
    path = OUT / f'{name}.png'
    before = path.stat().st_mtime_ns if path.exists() else 0
    scene.render.filepath = str(path)
    result = bpy.ops.render.render(write_still=True)
    if 'FINISHED' not in result or not path.is_file() or path.stat().st_mtime_ns <= before:
        raise RuntimeError(f'Expected a fresh render: {path}')
    records.append({'view': name, 'file': path.relative_to(ROOT).as_posix(), 'sha256': sha256(path)})
    print('Rendered', path)
if sha256(GLB) != model_hash:
    raise RuntimeError('GLB changed during inspection renders')
if sha256(Path(__file__).resolve()) != script_hash:
    raise RuntimeError('Render script changed during inspection renders')
manifest = {'status': 'complete', 'model': GLB.relative_to(ROOT).as_posix(),
            'model_sha256': model_hash, 'script_sha256': script_hash,
            'renderer': 'Mixar / Cycles', 'resolution': [1000, 650],
            'samples': 8, 'threads_requested_on_command_line': 4,
            'front_assumption': 'facade faces -Y in Mixar Z-up; verify visually',
            'images': records}
(OUT / 'render-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
