"""Render the actual exported hospital-reception GLB in Mixar/Cycles."""
from pathlib import Path
import math
import hashlib
import json
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / 'assets/environment_3d/hospital_reception/hospital_reception.glb'
OUT = ROOT / 'output/hospital-reception'
if not GLB.is_file():
    raise FileNotFoundError(f'Build the GLB first: {GLB}')
OUT.mkdir(parents=True, exist_ok=True)
model_hash = hashlib.sha256(GLB.read_bytes()).hexdigest()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(GLB))
meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
if not meshes:
    raise RuntimeError('Imported GLB contains no mesh objects')
bpy.context.view_layer.update()
points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
lo = Vector([min(p[i] for p in points) for i in range(3)])
hi = Vector([max(p[i] for p in points) for i in range(3)])
print('IMPORTED_BOUNDS_Z_UP',tuple(lo),tuple(hi),'EXTENTS',tuple(hi-lo))
center = (lo + hi) / 2
size = max(hi - lo)
if not math.isfinite(size) or size <= 0:
    raise RuntimeError('Invalid imported mesh bounds')
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 20
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1200, 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world.use_nodes = True
background = scene.world.node_tree.nodes.get('Background')
sky = scene.world.node_tree.nodes.new('ShaderNodeTexSky')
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
bpy.ops.mesh.primitive_plane_add(size=size*7, location=(0,0,lo.z-.015))
ground = bpy.context.object
ground.name = 'inspection_ground_NOT_IN_ASSET'
ground_mat = bpy.data.materials.new('inspection_ground')
ground_mat.use_nodes = True
ground_shader = ground_mat.node_tree.nodes.get('Principled BSDF')
ground_shader.inputs['Base Color'].default_value = (.16,.16,.15,1)
ground_shader.inputs['Roughness'].default_value = .96
ground.data.materials.append(ground_mat)
# A large area light makes details visible without adding geometry to the asset.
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
views = [('hero', (1, -1, .85)), ('front', (0, -1, .5)), ('reverse', (-1, 1, 1.3)), ('detail',(.5,-1,.8)), ('staff',(0,1,.7))]
if '--staff-only' in sys.argv:
    previous = json.loads((OUT/'render-manifest.json').read_text(encoding='utf-8'))
    if previous['model_sha256'] != model_hash:
        raise RuntimeError('Cannot append render to a different model revision')
    records = [row for row in previous['images'] if row['view'] != 'staff']
    views = [row for row in views if row[0] == 'staff']
for name, direction in views:
    import unicodedata
    desk = [obj for obj in meshes if 'balcao' in unicodedata.normalize('NFKD', obj.name).encode('ascii','ignore').decode().lower()]
    detail_points = [obj.matrix_world @ Vector(corner) for obj in desk for corner in obj.bound_box]
    target = Vector([sum(p[i] for p in detail_points)/len(detail_points) for i in range(3)]) if name == 'detail' and detail_points else center
    cam.location = target + Vector(direction).normalized() * size * 4
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    rotation = cam.rotation_euler.to_quaternion().inverted()
    projected = [rotation @ (p - center) for p in points]
    width = max(p.x for p in projected) - min(p.x for p in projected)
    height = max(p.y for p in projected) - min(p.y for p in projected)
    # Camera looks at center of world AABB; use max displacement, not just span.
    half_w = max(abs(p.x) for p in projected)
    half_h = max(abs(p.y) for p in projected)
    cam_data.ortho_scale = max(2 * half_w, 2 * half_h * aspect) * 1.15
    if name == 'detail':
        cam_data.ortho_scale = 5.2
    if name == 'staff':
        target = Vector((-.35,.15,.70))
        cam.location = Vector((-.35,1.90,4.50))
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam_data.ortho_scale = 5.2
    cam_data.clip_end = size * 20 + 100
    scene.render.filepath = str(OUT / (name + '.png'))
    path = Path(scene.render.filepath)
    before = path.stat().st_mtime_ns if path.exists() else 0
    result = bpy.ops.render.render(write_still=True)
    if 'FINISHED' not in result or not path.is_file() or path.stat().st_mtime_ns <= before:
        raise RuntimeError('Expected a fresh render: '+str(path))
    records.append({'view':name,'file':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    print('Rendered', scene.render.filepath)
if hashlib.sha256(GLB.read_bytes()).hexdigest() != model_hash:
    raise RuntimeError('GLB changed during inspection renders')
(OUT/'render-manifest.json').write_text(json.dumps({'model_sha256':model_hash,'renderer':'Mixar / Cycles','images':records},indent=2),encoding='utf-8')