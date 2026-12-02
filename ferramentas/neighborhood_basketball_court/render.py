"""Render four inspection views of the actual reimported court GLB in Mixar."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = Path(sys.argv[sys.argv.index('--')+1]).resolve() if '--' in sys.argv else ROOT / 'assets/environment_3d/neighborhood_basketball_court/neighborhood_basketball_court.glb'
OUT = ROOT / 'output/neighborhood-basketball-court'

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

OUT.mkdir(parents=True, exist_ok=True)
source_hash = digest(MODEL)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(MODEL))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes:
    raise RuntimeError('Reimport produced no meshes')
bpy.context.view_layer.update()
def bounds(objects):
    points = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    return points, lo, hi
pts, lo, hi = bounds(meshes)
center = (lo + hi) / 2
span = max(hi-lo)
if span <= 0:
    raise RuntimeError('Empty bounds')
print('MESH_BOUNDS', [(o.name, [round(x,2) for x in bounds([o])[1]], [round(x,2) for x in bounds([o])[2]]) for o in meshes], flush=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 32
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world = bpy.data.worlds.new('Inspection world')
scene.world.color = (0.3, 0.3, 0.3)
scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.name for i in bpy.types.ColorManagedViewSettings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
bpy.ops.mesh.primitive_plane_add(size=span*12, location=(center.x, center.y, lo.z-0.04))
floor = bpy.context.object
floor.name = 'Inspection backdrop (not part of GLB)'
mat = bpy.data.materials.new('Neutral backdrop')
mat.diffuse_color = (0.19, 0.20, 0.20, 1)
floor.data.materials.append(mat)
def light(offset, strength, size):
    data = bpy.data.lights.new('Inspection light', 'AREA')
    data.energy = strength * span * span
    data.shape = 'DISK'
    data.size = span * size
    obj = bpy.data.objects.new('Inspection light', data)
    scene.collection.objects.link(obj)
    obj.location = center + Vector(offset) * span
    obj.rotation_euler = (center-obj.location).to_track_quat('-Z', 'Y').to_euler()
light((1,-2,3), 55, 2)
light((-2,-0.5,2), 28, 2)
light((0,2,3), 40, 1.5)
cd = bpy.data.cameras.new('Inspection camera')
cam = bpy.data.objects.new('Inspection camera', cd)
scene.collection.objects.link(cam)
scene.camera = cam
cd.type = 'ORTHO'
# Look for explicitly named imported hoop/rim/board components; fail rather than fake a detail.
hoops = [o for o in meshes if any(k in o.name.lower() for k in ('rim','aro','ring','backboard','tabela'))]
if not hoops:
    raise RuntimeError('No named hoop/backboard objects found; inspect MESH_BOUNDS and target detail explicitly')
# Isolate one end to avoid framing both hoops.
axis = 0 if (hi.x-lo.x) >= (hi.y-lo.y) else 1
hoops.sort(key=lambda o: (bounds([o])[1][axis]+bounds([o])[2][axis])/2)
first = (bounds([hoops[0]])[1][axis]+bounds([hoops[0]])[2][axis])/2
selected = [o for o in hoops if abs((bounds([o])[1][axis]+bounds([o])[2][axis])/2-first) < span*0.18]
_, hlo, hhi = bounds(selected)
target = (hlo+hhi)/2
records = []
def render(name, direction, target, points=None, scale=None):
    direction = Vector(direction).normalized()
    cam.location = target + direction * span * 3
    cam.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    rot = cam.rotation_euler.to_quaternion().inverted()
    if scale is None:
        projected = [rot @ (p-target) for p in points]
        aspect = scene.render.resolution_x / scene.render.resolution_y
        scale = max(2*max(abs(p.x) for p in projected), 2*max(abs(p.y) for p in projected)*aspect)*1.12
    cd.ortho_scale = scale
    path = OUT / (name + '.png')
    scene.render.filepath = str(path)
    result = bpy.ops.render.render(write_still=True)
    if 'FINISHED' not in result or not path.is_file():
        raise RuntimeError('Render failed: '+name)
    if digest(MODEL) != source_hash:
        raise RuntimeError('GLB changed while rendering')
    records.append({'view':name,'path':str(path),'sha256':digest(path),'camera':list(cam.location),'target':list(target),'ortho_scale':scale})
render('overview', (1,-1.5,1.2), center, pts)
render('opposite', (-1,1.5,1.2), center, pts)
render('elevated', (0.3,-0.4,2.5), center, pts)
direction = [0.0, 0.0, 0.7]
direction[axis] = 1 if target[axis] < center[axis] else -1
direction[1-axis] = -0.8
render('hoop-closeup', direction, target, scale=max(3.5, max(hhi-hlo)*2.2))
report = {'model':str(MODEL),'model_sha256':source_hash,'script_sha256':digest(Path(__file__)),'renderer':'Mixar EEVEE reimport','bounds_xyz':[list(lo),list(hi)],'mesh_objects':len(meshes),'detail_objects':[o.name for o in selected],'images':records}
(OUT/'render-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('RENDER_COMPLETE', json.dumps(report), flush=True)
