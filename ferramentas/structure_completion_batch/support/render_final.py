"""Render non-supply support GLBs in Mixar. Usage: mixar -b --factory-startup --python-exit-code 5 --python render_final.py
Each invocation creates a fresh timestamped directory and manifest; no model is modified.
"""
import bpy
from mathutils import Vector
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'assets/environment_3d/structure_completion_batch/support'
OUT = ROOT / 'output/structure-completion-batch/support' / ('final_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
SCOPE=json.loads((ROOT/'ferramentas/structure_completion_batch/manifest.json').read_text(encoding='utf-8'))
NAMES=[row['id']+'_'+state for row in SCOPE['items'] if row['group']=='support' for state in row['states']]

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

OUT.mkdir(parents=True, exist_ok=False)
records = []
for name in NAMES:
    path = SRC / (name + '.glb')
    before = digest(path)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(path))
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes: raise RuntimeError('No meshes in ' + str(path))
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center, extent = (lo + hi) / 2, max(hi - lo)
    bpy.ops.object.camera_add(location=center + Vector((extent*1.45, -extent*2.9, extent*1.1)))
    cam = bpy.context.object
    cam.rotation_euler = (center-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = extent*1.55
    scene = bpy.context.scene; scene.camera = cam
    for offset, power, size in [((3,-4,6),600,5),((-3,-2,4),400,4)]:
        bpy.ops.object.light_add(type='AREA', location=center + Vector(offset))
        light=bpy.context.object; light.data.energy=power; light.data.shape='DISK'; light.data.size=size
        light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='CYCLES'; scene.cycles.samples=16
    scene.render.resolution_x=800; scene.render.resolution_y=800; scene.render.resolution_percentage=100
    scene.world.color=(.25,.25,.25); scene.render.image_settings.file_format='PNG'
    frame=OUT / (name + '.png'); scene.render.filepath=str(frame)
    bpy.ops.render.render(write_still=True)
    after = digest(path)
    if before != after: raise RuntimeError('GLB changed during rendering: '+str(path))
    records.append({'glb':str(path), 'glb_sha256':before, 'frame':str(frame), 'frame_sha256':digest(frame), 'meshes':len(meshes), 'resolution':[800,800]})
    (OUT/'manifest.json').write_text(json.dumps({'status':'in_progress','frames':records},indent=2), encoding='utf8')
    print('RENDERED', name, flush=True)
(OUT/'manifest.json').write_text(json.dumps({'status':'complete','excluded':[],'frames':records},indent=2), encoding='utf8')
print('OUTPUT_DIR', OUT, flush=True)
