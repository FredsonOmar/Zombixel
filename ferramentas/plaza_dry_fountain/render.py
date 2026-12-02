"""Render the exported GLB in a clean Mixar session, not its authoring scene."""
import bpy
import hashlib
import json
import math
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'assets/environment_3d/plaza_dry_fountain/chafariz_seco.glb'
OUT = ROOT / 'output/plaza-dry-fountain'
if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)
before = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes:
    raise RuntimeError('GLB contains no imported mesh objects')
bpy.context.view_layer.update()
points = [o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
center = (lo + hi) / 2
size = hi - lo
span = max(size)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 1200
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world.color = (0.25, 0.25, 0.25)
# Neutral floor is presentation-only and is never exported.
bpy.ops.mesh.primitive_plane_add(size=span * 20, location=(center.x, center.y, lo.z - span * .004))
floor = bpy.context.object
floor.name = 'RENDER_ONLY_floor'
mat = bpy.data.materials.new('RENDER_ONLY_floor')
mat.diffuse_color = (0.32, 0.32, 0.32, 1)
floor.data.materials.append(mat)
def area(name, position, energy, scale):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy * span * span
    data.shape = 'DISK'
    data.size = span * scale
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = center + Vector(position) * span
    obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()
area('Key', (1, -2, 3), 90, 2.0)
area('Fill', (-2, -0.5, 2), 45, 2.0)
area('Rim', (0, 2, 3), 65, 1.5)
camdata = bpy.data.cameras.new('RENDER_ONLY_camera')
cam = bpy.data.objects.new('RENDER_ONLY_camera', camdata)
scene.collection.objects.link(cam)
scene.camera = cam
camdata.type = 'ORTHO'
def render(name, direction, target, ortho):
    cam.location = target + Vector(direction).normalized() * span * 4
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    camdata.ortho_scale = ortho * span
    scene.render.filepath = str(OUT / (name + '.png'))
    bpy.ops.render.render(write_still=True)
render('entire', (1, -1.5, 1.25), center, 1.55)
render('opposite', (-1, 1.5, 1.25), center, 1.55)
render('top', (0, 0, 1), center, 1.35)
render('detail', (1, -1.5, 1.5), center, 0.78)
after = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
if after != before:
    raise RuntimeError('GLB changed while rendering; renders are not attributable to final file')
report = {'source': str(SOURCE), 'source_sha256': before, 'bounds_min': list(lo), 'bounds_max': list(hi), 'dimensions': list(size), 'mesh_objects': len(meshes), 'images': {n: hashlib.sha256((OUT / (n + '.png')).read_bytes()).hexdigest() for n in ('entire', 'opposite', 'top', 'detail')}}
(OUT / 'render-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('RENDER_REPORT', json.dumps(report))
