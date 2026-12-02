"""Reimport the delivered GLB and render inspection views; does not modify the model."""
from pathlib import Path
import bpy
from mathutils import Vector
import hashlib

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/hospital_waiting_room/hospital_waiting_room.glb'
OUT = ROOT / 'output/hospital-waiting-room/mixar-inspection'
OUT.mkdir(parents=True, exist_ok=True)
before = hashlib.sha256(MODEL.read_bytes()).hexdigest()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert len(meshes) == 74, f'Unexpected imported meshes: {len(meshes)}'
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 1200
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world.color = (0.28, 0.28, 0.28)
scene.view_settings.view_transform = 'AgX'

def area(location, energy, size, target):
    data = bpy.data.lights.new('Inspection light', 'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = size
    obj = bpy.data.objects.new('Inspection light', data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

area((1, -4, 8), 1600, 7, (0, 0, 0))
area((5, 2, 6), 900, 5, (0, 0, 0))
data = bpy.data.cameras.new('Inspection camera')
cam = bpy.data.objects.new('Inspection camera', data)
scene.collection.objects.link(cam)
scene.camera = cam
data.type = 'ORTHO'
views = [
    ('conjunto.png', (10, -12, 10), (0, 0, 1.1), 13.0),
    ('oposto.png', (-8, -10, 12), (0, 0, 1.1), 13.2),
    ('assentos.png', (3.4, -5.0, 3.0), (-0.65, 0.35, 0.65), 4.6),
]
for name, location, target, scale in views:
    cam.location = location
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    data.ortho_scale = scale
    scene.render.filepath = str(OUT / name)
    bpy.ops.render.render(write_still=True)
    assert (OUT / name).is_file()
    print('RENDER', name, hashlib.sha256((OUT / name).read_bytes()).hexdigest(), flush=True)
assert hashlib.sha256(MODEL.read_bytes()).hexdigest() == before
print('MODEL_SHA256', before, 'IMPORTED_MESHES', len(meshes), flush=True)
