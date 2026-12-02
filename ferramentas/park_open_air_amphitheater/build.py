import bpy, math, sys, json
from pathlib import Path

root = Path('C:/Projects/jogo godot 2')
tool = root / 'ferramentas/park_open_air_amphitheater'
outroot = (root / 'output/park-open-air-amphitheater/raw-build').resolve()
claim = json.loads((tool / 'ownership.json').read_text(encoding='utf8'))
if claim['id'] != 'park_open_air_amphitheater' or claim['owner'] != 'fountain-follow-on-open-air-amphitheater':
    raise RuntimeError('claim mismatch')
args = sys.argv[sys.argv.index('--')+1:]
if len(args) != 1: raise ValueError('one output required')
target = Path(args[0]).resolve()
if target.parent != outroot or target.name not in ('amphitheater_a.glb','amphitheater_b.glb') or target.exists():
    raise ValueError('invalid or occupied output')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def material(name, color, roughness):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color,1); m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value = (*color,1); p.inputs['Metallic'].default_value = 0; p.inputs['Roughness'].default_value = roughness
    return m
concrete = material('terrace_concrete', (0.42,0.40,0.36), 0.88)
stone = material('stage_stone', (0.27,0.29,0.28), 0.91)
def prism(name, xy, height, mat):
    v=[(x,y,0) for x,y in xy]+[(x,y,height) for x,y in xy]
    f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(v,[],f); mesh.update()
    ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob); ob.data.materials.append(mat)
for row,(inner,outer,height) in enumerate(((2.4,3.3,.36),(3.3,4.2,.60),(4.2,5.1,.84)),1):
    for sector in range(8):
        a=math.pi*sector/8; b=math.pi*(sector+1)/8
        xy=[(inner*math.cos(a),inner*math.sin(a)),(outer*math.cos(a),outer*math.sin(a)),(outer*math.cos(b),outer*math.sin(b)),(inner*math.cos(b),inner*math.sin(b))]
        prism('terrace_%02d_sector_%02d'%(row,sector+1),xy,height,concrete)
prism('stage',[(-1.8,-.8),(1.8,-.8),(1.8,.8),(-1.8,.8)],.24,stone)
if target.exists(): raise FileExistsError(str(target))
result=bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_yup=True)
if 'FINISHED' not in result: raise RuntimeError(str(result))
