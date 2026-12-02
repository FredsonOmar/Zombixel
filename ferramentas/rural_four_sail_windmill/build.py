import sys, json
from pathlib import Path
root=Path('C:/Projects/jogo godot 2')
source=root/'ferramentas/rural_four_sail_windmill'
allowed=(root/'output/rural-four-sail-windmill/raw-build').resolve()
target=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if target.parent!=allowed or target.name not in ('windmill_a.glb','windmill_b.glb') or any(p.name.startswith(target.stem+'.') for p in allowed.glob('*')):
    raise RuntimeError('invalid or occupied destination')
claim=json.loads((source/'ownership.json').read_text(encoding='utf8'))
if claim['id']!='rural_four_sail_windmill' or claim['owner']!='fountain-follow-on-four-sail-windmill': raise RuntimeError('claim mismatch')
spec=json.loads((source/'specification.json').read_text(encoding='utf8'))
if spec['id']!='rural_four_sail_windmill': raise RuntimeError('spec identity mismatch')
import bpy
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
mats={}
for name,data in spec['materials'].items():
    m=bpy.data.materials.new(name); m.use_nodes=True
    bsdf=m.node_tree.nodes.get('Principled BSDF'); bsdf.inputs['Base Color'].default_value=data['baseColorLinear']; bsdf.inputs['Metallic'].default_value=data['metallic']; bsdf.inputs['Roughness'].default_value=data['roughness']; mats[name]=m
for name,part in spec['parts'].items():
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(part['vertices'],[],part['faces']); mesh.update()
    ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob); mesh.materials.append(mats[part['material']])
allowed.mkdir(parents=True,exist_ok=True)
if any(p.name.startswith(target.stem+'.') for p in allowed.glob('*')): raise RuntimeError('destination appeared')
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_yup=True,export_animations=False)
print('EXPORTED',target,flush=True)
