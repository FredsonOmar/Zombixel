"""Reimport the exported workshop in Mixar and check facade closure/normals."""
import bpy
import hashlib
import json
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/workshop_shed/galpao_oficina.glb'
OUT = ROOT / 'output/workshop-shed'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
bpy.context.view_layer.update()
scene = bpy.context.scene
depsgraph = bpy.context.evaluated_depsgraph_get()
failures = []
checks = 0
for obj in [o for o in scene.objects if o.type == 'MESH']:
    obj.data.calc_loop_triangles()
    volume = sum(obj.data.vertices[t.vertices[0]].co.dot(
        obj.data.vertices[t.vertices[1]].co.cross(obj.data.vertices[t.vertices[2]].co))
        for t in obj.data.loop_triangles) / 6
    checks += 1
    if volume <= 1e-10:
        failures.append({'check': 'outward_closed_mesh', 'mesh': obj.name, 'signed_volume': volume})
# Check the closed exterior, not the rear wall visible through an accidental hole.
for z in (.60, 1.80, 3.25, 3.80, 4.04):
    for i in range(71):
        x = -8.75 + i * .25
        hit, at, normal, face, obj, matrix = scene.ray_cast(depsgraph, Vector((x, -10, z)), Vector((0, 1, 0)), distance=5)
        checks += 1
        if not hit or at.y > -5.4:
            failures.append({'check': 'front_closed', 'x': x, 'z': z, 'hit': bool(hit), 'y': at.y if hit else None})
points = [o.matrix_world @ v.co for o in scene.objects if o.type == 'MESH' for v in o.data.vertices]
lo = [min(p[i] for p in points) for i in range(3)]
hi = [max(p[i] for p in points) for i in range(3)]
checks += 1
if abs(lo[2]) > 1e-5:
    failures.append({'check':'grounded', 'min_z':lo[2]})
report = {'scope': 'Mixar reimport resource checks; NOT Godot or gameplay', 'model_sha256': hashlib.sha256(MODEL.read_bytes()).hexdigest(), 'checks':checks, 'failures':failures, 'bounds_z_up':{'min':lo,'max':hi,'size':[hi[i]-lo[i] for i in range(3)]}}
OUT.mkdir(parents=True, exist_ok=True)
(OUT / 'reimport-validation.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('WORKSHOP_REIMPORT', json.dumps(report), flush=True)
if failures:
    raise RuntimeError(f'{len(failures)} exported-workshop checks failed')
