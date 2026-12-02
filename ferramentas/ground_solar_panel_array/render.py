"""Run only after coordination and geometry validation of the given SHA-256.

This script does not itself validate geometry. Outputs require a fresh directory.
"""
import bpy, sys, json, hashlib, argparse
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
base = (root / 'output/ground-solar-panel-array').resolve()
parser = argparse.ArgumentParser()
parser.add_argument('--model', type=Path, required=True)
parser.add_argument('--validated-sha256', required=True)
parser.add_argument('--output-dir', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
model = args.model.resolve()
out = args.output_dir.resolve()
if model.parent != base or model.name not in ('solar_a.glb', 'solar_b.glb'):
    raise RuntimeError('Unexpected staged input')
if out.parent != base or out.exists():
    raise RuntimeError('Output must be a new direct child directory of the output root')
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
model_hash = sha(model)
if args.validated_sha256 != model_hash:
    raise RuntimeError('Candidate does not match the supplied validated SHA-256')
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(model))
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes:
    raise RuntimeError('No imported meshes')
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 32
scene.render.resolution_x = 1100
scene.render.resolution_y = 1100
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
scene.world.color = (0.18, 0.18, 0.18)
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.23, 0.26, 0.30, 1)
bg.inputs['Strength'].default_value = 0.8
scene.view_settings.view_transform = 'AgX'

def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()
def area(name, loc, energy, size, target):
    data = bpy.data.lights.new(name, 'AREA'); data.energy = energy; data.shape = 'DISK'; data.size = size
    obj = bpy.data.objects.new(name, data); scene.collection.objects.link(obj); obj.location = loc; aim(obj, target)
    return data
key = area('key', (1,-4,7), 950, 7, (0,0,0.8))
rear = area('rear fill', (-3,4,4), 1000, 6, (0,0,0.8))
under = area('underside fill', (2,-2,-2.5), 900, 5, (0,0,0.8))
data = bpy.data.cameras.new('Inspection camera'); camera = bpy.data.objects.new('Inspection camera',data); scene.collection.objects.link(camera); scene.camera = camera; data.type = 'ORTHO'; data.lens = 50
# Detail points up toward the right-hand panel/front-rail interface. Camera and
# illumination are provisional; check pixels against the validated candidate.
views = [
 ('whole.png', (7,-8,5), (0,0,0.85), 6.7, (950,1000,900)),
 ('rear_underside.png', (-5,7,0.3), (0,0,0.85), 6.7, (950,1000,1100)),
 ('top.png', (0,-0.2,9), (0,0,0.9), 5.8, (500,500,500)),
 ('detail.png', (2.6,-2.6,-1.0), (1.8,-0.62,0.81), 1.65, (450,450,650)),
]
out.mkdir(exist_ok=False)
for name, position, target, scale, energies in views:
    key.energy, rear.energy, under.energy = energies
    camera.location = position; aim(camera, target); data.ortho_scale = scale
    scene.render.filepath = str(out / name)
    bpy.ops.render.render(write_still=True)
if sha(model) != model_hash:
    raise RuntimeError('Model changed during rendering; discard views')
manifest = {'status':'PRELIMINARY', 'limitations':['Geometry validation must be verified independently against model_sha256.', 'No engine import or aesthetic approval.', 'Inspect all final pixels, especially the joint and top view.'], 'renderer':scene.render.engine, 'samples':32, 'resolution':[1100,1100], 'reimported_glb':str(model), 'model_sha256':model_hash, 'script':str(Path(__file__).resolve()), 'script_sha256':sha(Path(__file__).resolve()), 'views':[{'file':str(out/name),'sha256':sha(out/name),'camera_location':position,'target':target,'ortho_scale':scale,'light_energies':energies} for name,position,target,scale,energies in views], 'imported_mesh_objects':len(meshes)}
(out / 'render-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
