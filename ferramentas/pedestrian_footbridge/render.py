"""Render the actual exported fuel-station GLB in Mixar/Cycles."""
from pathlib import Path
import math
import hashlib
import json

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / 'assets/environment_3d/pedestrian_footbridge/passarela_metalica.glb'
OUT = ROOT / 'output/pedestrian-footbridge'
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
scene.cycles.samples = 8
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1000, 650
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
# A large area light makes details visible without adding geometry to the asset.
light_data = bpy.data.lights.new('Preview key', 'AREA')
light_data.energy = 1200 * size * size / 100
light_data.shape = 'DISK'
light_data.size = size * 1.5
light = bpy.data.objects.new('Preview key', light_data)
scene.collection.objects.link(light)
light.location = center + Vector((size, -size, size * 2))
light.rotation_euler = (center - light.location).to_track_quat('-Z', 'Y').to_euler()
# Fill underside so structural connections can be inspected.
fill_data = bpy.data.lights.new('Underside fill', 'AREA')
fill_data.energy = 900
fill_data.shape = 'DISK'
fill_data.size = 10
fill = bpy.data.objects.new('Underside fill', fill_data)
scene.collection.objects.link(fill)
fill.location = (0, -2, -7)
fill.rotation_euler = (center - fill.location).to_track_quat('-Z', 'Y').to_euler()
cam_data = bpy.data.cameras.new('Preview camera')
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('Preview camera', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
aspect = scene.render.resolution_x / scene.render.resolution_y
records = []
for name, direction in [('geral', (1, -1.5, .9)), ('lateral', (0, -1, .05)), ('inferior', (0, -1, -1.4)), ('detalhe',(1,-1,.6))]:
    target = Vector((-3.8,-.6,.8)) if name == 'detalhe' else center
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
    if name == 'detalhe':
        cam_data.ortho_scale = 3.2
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
