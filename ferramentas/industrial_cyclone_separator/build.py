import sys, json, math
from pathlib import Path
root=Path(r'C:/Projects/jogo godot 2')
target=Path(sys.argv[sys.argv.index('--')+1]).resolve()
allowed=(root/'output/industrial-cyclone-separator/raw-build-v2').resolve()
if target.parent!=allowed or target.name not in ('cyclone_a.glb','cyclone_b.glb') or any(p.name.startswith(target.stem+'.') for p in allowed.glob('*')): raise RuntimeError('invalid or occupied destination')
claim=json.loads((root/'ferramentas/industrial_cyclone_separator/ownership.json').read_text(encoding='utf8'))
if claim['id']!='industrial_cyclone_separator' or claim['owner']!='fountain-follow-on-cyclone-separator': raise RuntimeError('claim mismatch')
import bpy
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,c,m,r):
 x=bpy.data.materials.new(name); x.use_nodes=True; p=x.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Metallic'].default_value=m; p.inputs['Roughness'].default_value=r; return x
mats={'vessel':mat('vessel',(.32,.38,.40),.72,.52),'frame':mat('frame',(.10,.13,.15),.68,.7),'inlet':mat('inlet',(.23,.29,.31),.72,.57)}
def obj(name,v,f,role):
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(v,[],f); mesh.update(); ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob); mesh.materials.append(mats[role])
def ring(name,r0,r1,z0,z1,role):
 n=16; a=[math.pi/16+2*math.pi*i/n for i in range(n)]; v=[(r*math.cos(t),r*math.sin(t),z) for r,z in [(r0,z0),(r1,z1)] for t in a]; f=[list(reversed(range(n))),list(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]; obj(name,v,f,role)
def box(name,x0,x1,y0,y1,z0,z1,role):
 v=[(x,y,z) for z in (z0,z1) for y in (y0,y1) for x in (x0,x1)]; f=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]; obj(name,v,f,role)
ring('body',1.1,1.1,3,4.05,'vessel')
ring('cone',.22,1.1,1,3,'vessel')
ring('discharge',.22,.22,.78,1,'vessel')
ring('exhaust',.32,.32,4.05,4.5,'vessel')
x=1.1*math.cos(math.pi/16)
box('inlet',x,x+.24,-.16,.95,3.38,3.78,'inlet')
for side in (-1,1):
 y0,y1=((-1.2,-x) if side<0 else (x,1.2))
 box('beam_'+str(side),-1,1,y0,y1,3,3.15,'frame')
 for xx in (-1,1):
  x0,x1=((-1,-.82) if xx<0 else (.82,1))
  box('leg_%s_%s'%(side,xx),x0,x1,y0,y1,0,3,'frame')
allowed.mkdir(parents=True,exist_ok=True)
if any(p.name.startswith(target.stem+'.') for p in allowed.glob('*')): raise RuntimeError('destination appeared')
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_yup=True,export_animations=False)
print('EXPORTED',target,flush=True)
