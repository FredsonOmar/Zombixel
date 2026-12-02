"""Local Mixar procedural authoring. Two independent invocations, staging only."""
import sys,json
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2]
claim=json.loads((ROOT/'ferramentas/small_concrete_casemate/ownership.json').read_text(encoding='utf8'))
if (claim.get('id'),claim.get('owner')) != ('small_concrete_casemate','fountain-follow-on-concrete-casemate'): raise RuntimeError('ownership mismatch')
args=sys.argv[sys.argv.index('--')+1:]
if len(args)!=1 or args[0] not in ('casemate_a.glb','casemate_b.glb'): raise ValueError('target must be casemate_a.glb or casemate_b.glb')
out=ROOT/'output/small-concrete-casemate'/args[0]
if out.exists(): raise FileExistsError(out)
out.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
mat=bpy.data.materials.new('Concrete');mat.use_nodes=True
p=mat.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.39,.40,.37,1);p.inputs['Roughness'].default_value=.92;p.inputs['Metallic'].default_value=0
boxes=[('floor',(-2.1,-1.6,0),(2.1,1.6,.2)),('side_l',(-2,-1.5,.2),(-1.7,1.5,2.25)),('side_r',(1.7,-1.5,.2),(2,1.5,2.25)),('front_lower',(-1.7,-1.5,.2),(1.7,-1.2,1.18)),('front_upper',(-1.7,-1.5,1.48),(1.7,-1.2,2.25)),('front_l',(-1.7,-1.5,1.18),(-.85,-1.2,1.48)),('front_r',(.85,-1.5,1.18),(1.7,-1.2,1.48)),('rear_l',(-1.7,1.2,.2),(-.55,1.5,2)),('rear_r',(.55,1.2,.2),(1.7,1.5,2)),('rear_upper',(-1.7,1.2,2),(1.7,1.5,2.25)),('roof',(-2.1,-1.6,2.25),(2.1,1.6,2.5))]
for name,lo,hi in boxes:
    bpy.ops.mesh.primitive_cube_add(size=1,location=tuple((a+b)/2 for a,b in zip(lo,hi)))
    ob=bpy.context.object;ob.name=name;ob.dimensions=tuple(b-a for a,b in zip(lo,hi));bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);ob.data.materials.append(mat)
bpy.ops.export_scene.gltf(filepath=str(out),export_format='GLB',export_yup=True)
print('EXPORTED',out)
