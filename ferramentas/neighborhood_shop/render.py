"""Render the exported shop GLB in Mixar, without modifying the source model.

Run: mixar.exe -b --factory-startup --python-exit-code 5 --python render.py
"""
from pathlib import Path
import math

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/neighborhood_shop/loja_bairro.glb'
OUTPUT = ROOT / 'output/neighborhood-shop'
if not MODEL.is_file():
    raise FileNotFoundError(f'Model not found: {MODEL}')

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
if not meshes:
    raise RuntimeError('Imported GLB contains no meshes')
bpy.context.view_layer.update()
points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
size = hi - lo
if min(size) <= 0:
    raise RuntimeError(f'Invalid imported bounds: {size}')
center = (lo + hi) * 0.5
scale = max(size)
print(f'Imported {len(meshes)} meshes; bounds {tuple(lo)} to {tuple(hi)}')

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = False
scene.world.color = (0.18, 0.18, 0.18)

def aim(obj, target):
    obj.rotation_euler = (target - obj.location).to_track_quat('-Z', 'Y').to_euler()

def area(name, offset, energy, light_size):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy * scale * scale
    data.shape = 'DISK'
    data.size = light_size * scale
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = center + Vector(offset) * scale
    aim(obj, center)

area('Key', (1.1, -1.4, 1.8), 350, 1.2)
area('Fill', (-1.3, -0.7, 1.0), 180, 1.4)
area('Rear', (0.1, 1.5, 1.7), 300, 1.0)

cam_data = bpy.data.cameras.new('Preview Camera')
cam = bpy.data.objects.new('Preview Camera', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.type = 'ORTHO'
cam_data.clip_end = max(1000, scale * 100)
OUTPUT.mkdir(parents=True, exist_ok=True)
# glTF +Z front becomes Mixar/Blender -Y after the standard Y-up import.
views = [
    ('frente_3_4.png', (1.5, -2.2, 1.25), 1.55, center),
    ('traseira_telhado.png', (-1.5, 2.0, 2.15), 1.65, center),
    ('detalhe_fachada.png', (0.3, -2.4, 0.75), 1.05,
     Vector((center.x, lo.y, lo.z + size.z * 0.48))),
]
for filename, offset, ortho, target in views:
    cam.location = target + Vector(offset) * scale
    aim(cam, target)
    cam_data.ortho_scale = ortho * scale
    scene.render.filepath = str(OUTPUT / filename)
    bpy.ops.render.render(write_still=True)
    print(f'Rendered {scene.render.filepath}')
