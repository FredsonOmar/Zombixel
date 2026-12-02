"""Build original static access assembly in isolated staging, Mixar only."""
import sys,json
from pathlib import Path
import bpy
R=Path(__file__).resolve().parents[2]; T=R/'ferramentas/urban_underpass_stair_entrance'; O=R/'output/urban-underpass-stair-entrance/raw-build'
c=json.loads((T/'ownership.json').read_text(encoding='utf8'))
if (c['id'],c['owner']) != ('urban_underpass_stair_entrance','fountain-follow-on-underpass-stair'): raise RuntimeError('ownership mismatch')
a=sys.argv[sys.argv.index('--')+1:]
if len(a)!=1 or a[0] not in ('stair_a.glb','stair_b.glb'): raise ValueError('invalid output')
if O.is_symlink() or O.resolve().parent != (R/'output/urban-underpass-stair-entrance').resolve(): raise ValueError('unsafe output')
p=O/a[0]
if p.exists() or p.is_symlink(): raise FileExistsError(p)
O.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def material(name,color):
 m=bpy.data.materials.new(name);m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=.92;b.inputs['Metallic'].default_value=0;return m
concrete=material('Concrete',(.43,.44,.42));cap=material('Coping',(.24,.25,.24))
def box(name,lo,hi,mat):
 bpy.ops.mesh.primitive_cube_add(size=1,location=tuple((a+b)/2 for a,b in zip(lo,hi)));o=bpy.context.object;o.name=name;o.dimensions=tuple(b-a for a,b in zip(lo,hi));bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
box('foundation',(-3,-1.4,0),(3,1.4,.2),concrete)
for i in range(12):
 x=-2+i*.32; box('tread_%02d'%(i+1),(x,-1.1,.2),(-2+(i+1)*.32,1.1,.2+(i+1)*.18),concrete)
box('upper_landing',(1.84,-1.1,.2),(3,1.1,2.36),concrete)
for name,y0,y1 in [('left',-1.4,-1.1),('right',1.1,1.4)]:
 box('wall_'+name,(-3,y0,.2),(3,y1,3.15),concrete);box('coping_'+name,(-3,y0,3.15),(3,y1,3.3),cap)
bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_yup=True)
print('EXPORTED',p)
