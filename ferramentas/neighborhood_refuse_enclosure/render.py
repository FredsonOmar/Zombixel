"""Render evidence from a fresh GLB import in Mixar background mode."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SOURCE = Path(args[0]).resolve() if args else ROOT / 'output/neighborhood-refuse-enclosure/refuse_a.glb'
EXPECTED = 'acd571699ff4f1699169b5dd83a4f549b1f88d703198bb06889198b4ddc4a56a'
claim = json.loads((ROOT / 'ferramentas/neighborhood_refuse_enclosure/ownership.json').read_text(encoding='utf8'))
if claim.get('id') != 'neighborhood_refuse_enclosure' or claim.get('owner') != 'fountain-follow-on-refuse-enclosure':
    raise RuntimeError('Ownership claim mismatch')
OUT = SOURCE.parent

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

source_hash = digest(SOURCE)
if source_hash != EXPECTED:
    raise RuntimeError('Unexpected model hash')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes:
    raise RuntimeError('No meshes in reimported GLB')
bpy.context.view_layer.update()
points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector([min(p[i] for p in points) for i in range(3)])
hi = Vector([max(p[i] for p in points) for i in range(3)])
center = (lo + hi) / 2
span = max(hi - lo)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 32
scene.render.resolution_x = scene.render.resolution_y = 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world = bpy.data.worlds.new('Preview World')
scene.world.color = (0.25, 0.25, 0.25)
bpy.ops.mesh.primitive_plane_add(size=span*20, location=(center.x, center.y, lo.z-span*0.003))
floor = bpy.context.object
floor.name = 'Presentation floor'
material = bpy.data.materials.new('Presentation floor')
material.diffuse_color = (0.32, 0.32, 0.32, 1)
floor.data.materials.append(material)
def area(offset, energy, size):
    data = bpy.data.lights.new('Preview light', 'AREA')
    data.energy = energy * span * span
    data.shape = 'DISK'
    data.size = span * size
    obj = bpy.data.objects.new('Preview light', data)
    scene.collection.objects.link(obj)
    obj.location = center + Vector(offset) * span
    obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()
area((1, -2, 3), 90, 2)
area((-2, -0.5, 2), 45, 2)
area((0, 2, 3), 65, 1.5)
data = bpy.data.cameras.new('Preview camera')
cam = bpy.data.objects.new('Preview camera', data)
scene.collection.objects.link(cam)
scene.camera = cam
report = {'source': str(SOURCE.relative_to(ROOT)), 'source_sha256': source_hash,
          'script_sha256': digest(Path(__file__)), 'engine': scene.render.engine,
          'samples': 32, 'resolution': [1100, 1100], 'bounds_min': list(lo),
          'bounds_max': list(hi), 'mesh_objects': len(meshes), 'images': {}, 'view_records': {}}

def render(name, direction=None):
    data.type = 'ORTHO'
    direction = Vector(direction).normalized()
    target = center if name != 'detail' else Vector((0, 0, .82))
    cam.location = target + direction * span * 4
    cam.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    if name == 'detail':
        data.ortho_scale = 1.55
    else:
        rotation = cam.rotation_euler.to_matrix().transposed()
        projected = [rotation @ (point-center) for point in points]
        minx, maxx = min(p.x for p in projected), max(p.x for p in projected)
        miny, maxy = min(p.y for p in projected), max(p.y for p in projected)
        cam.location += rotation.transposed() @ Vector(((minx+maxx)/2, (miny+maxy)/2, 0))
        data.ortho_scale = max(maxx-minx, maxy-miny)*1.18
    path = OUT / (name + '.png')
    scene.render.filepath = str(path)
    result = bpy.ops.render.render(write_still=True, scene=scene.name)
    if 'FINISHED' not in result or digest(SOURCE) != source_hash:
        raise RuntimeError('Render failed or source changed')
    report['images'][name] = digest(path)
    report['view_records'][name] = {'file': path.name, 'sha256': digest(path),
                              'source_sha256': source_hash,
                              'camera_location': list(cam.location),
                              'camera_rotation_euler': list(cam.rotation_euler),
                              'camera_type': data.type, 'ortho_scale': data.ortho_scale}
    tmp = OUT / 'render-report.json.tmp'
    tmp.write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    tmp.replace(OUT / 'render-report.json')
    print('RENDERED', name, flush=True)

render('whole', (-.45, -2, 1.5))
render('opposite', (2, 2, 1.25))
render('top', (0, 0, 1))
render('detail', (0, -2, 1.5))
