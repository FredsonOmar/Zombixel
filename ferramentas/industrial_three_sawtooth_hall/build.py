import json, sys
from pathlib import Path
ROOT=Path('C:/Projects/jogo godot 2')
T=ROOT/'ferramentas/industrial_three_sawtooth_hall'
O=ROOT/'output/industrial-three-sawtooth-hall/raw-build'
p=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if p.parent != O.resolve() or p.name not in ('hall_a.glb','hall_b.glb') or p.exists(): raise RuntimeError('invalid or existing target')
c=json.loads((T/'ownership.json').read_text(encoding='utf8'))
if c['id']!='industrial_three_sawtooth_hall' or c['owner']!='fountain-follow-on-sawtooth-hall': raise RuntimeError('claim mismatch')
import bpy
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(n,c,m,r):
 x=bpy.data.materials.new(n); x.diffuse_color=(*c,1); x.use_nodes=True
 b=x.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*c,1); b.inputs['Metallic'].default_value=m; b.inputs['Roughness'].default_value=r
 return x
materials={'foundation':mat('foundation',(0.32,0.33,0.31),0,0.88),'wall':mat('wall',(0.53,0.50,0.43),0,0.9),'roof':mat('roof',(0.27,0.30,0.31),0.35,0.76),'panel':mat('panel',(0.055,0.11,0.15),0.12,0.83),'door':mat('door',(0.10,0.12,0.13),0.32,0.78)}
def mesh(name,verts,faces,role):
 d=bpy.data.meshes.new(name); d.from_pydata(verts,[],faces); d.update(); ob=bpy.data.objects.new(name,d); bpy.context.collection.objects.link(ob); d.materials.append(materials[role])
def box(name,lo,hi,role):
 x,y,z=lo; X,Y,Z=hi
 v=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
 mesh(name,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],role)
box('foundation',(-4.3,-3.3,0),(4.3,3.3,.2),'foundation')
box('body',(-4,-3,.2),(4,3,3.2),'wall')
for i in range(3):
 a=-3+2*i; b=a+2
 v=[(-4,a,3.2),(-4,b,3.2),(-4,b,4.2),(4,a,3.2),(4,b,3.2),(4,b,4.2)]
 mesh('shed_'+str(i+1),v,[(2,1,0),(4,5,3),(1,4,3,0),(2,5,4,1),(0,3,5,2)],'roof')
 box('panel_'+str(i+1),(-3.5,b,3.6),(3.5,b+.03,4.05),'panel')
box('loading_door',(-1.9,-3.04,.2),(.8,-3,2.6),'door')
box('personnel_door',(1.4,-3.04,.2),(2.35,-3,2.25),'door')
if p.exists(): raise RuntimeError('target appeared')
bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_yup=True,export_apply=True)
if not p.is_file(): raise RuntimeError('export missing')
