import bpy, math, sys, os, json
from pathlib import Path
root=Path(r'C:\Projects\jogo godot 2')
claim=json.loads((root/'ferramentas/dry_circular_settling_basin/ownership.json').read_text(encoding='utf8'))
if claim['id']!='dry_circular_settling_basin' or claim['owner']!='fountain-follow-on-settling-basin': raise RuntimeError('ownership mismatch')
target=Path(sys.argv[sys.argv.index('--')+1]).resolve()
allowed=(root/'output/dry-circular-settling-basin/raw-build').resolve()
if target.parent!=allowed or target.name not in ('basin_a.glb','basin_b.glb') or target.exists(): raise RuntimeError('invalid or existing output')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def material(name,color,metal,rough):
 m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough; return m
concrete=material('matte_warm_concrete',(.48,.44,.38),0,.9); metal=material('muted_dark_metal',(.12,.14,.15),.65,.8)
def prism(name,xy,z0,z1,mat):
 k=len(xy); verts=[(x,y,z) for z in (z0,z1) for x,y in xy]; faces=[tuple(reversed(range(k))),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update(); ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob); ob.data.materials.append(mat)
a=[math.pi/16+2*math.pi*i/16 for i in range(16)]
prism('floor',[(3.1*math.cos(t),3.1*math.sin(t)) for t in a],0,.2,concrete)
for i in range(16):
 t,u=a[i],a[(i+1)%16]; prism('wall_%02d'%i,[(2.7*math.cos(t),2.7*math.sin(t)),(3*math.cos(t),3*math.sin(t)),(3*math.cos(u),3*math.sin(u)),(2.7*math.cos(u),2.7*math.sin(u))],.2,1.7,concrete)
prism('central_post',[(-.16,-.16),(.16,-.16),(.16,.16),(-.16,.16)],.2,1.7,concrete)
x=3*math.cos(math.pi/16); prism('beam',[(-x,-.16),(x,-.16),(x,.16),(-x,.16)],1.7,1.8,metal)
allowed.mkdir(parents=True,exist_ok=True)
if target.exists(): raise RuntimeError('target appeared')
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_yup=True,export_animations=False)
print('EXPORTED',target,flush=True)
