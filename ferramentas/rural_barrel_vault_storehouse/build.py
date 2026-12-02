import bpy, bmesh, math, json, sys
from pathlib import Path
root=Path('C:/Projects/jogo godot 2'); tool=root/'ferramentas/rural_barrel_vault_storehouse'; out=(root/'output/rural-barrel-vault-storehouse/raw-build').resolve()
a=sys.argv[sys.argv.index('--')+1:]
if len(a)!=1: raise ValueError('one output required')
target=Path(a[0]).resolve()
if target.parent!=out or target.name not in ('storehouse_a.glb','storehouse_b.glb') or target.exists(): raise ValueError('invalid or occupied output')
claim=json.loads((tool/'ownership.json').read_text(encoding='utf8'))
if claim['id']!='rural_barrel_vault_storehouse' or claim['owner']!='fountain-follow-on-vault-storehouse': raise ValueError('claim mismatch')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,c,r):
 m=bpy.data.materials.new(name); m.diffuse_color=(*c,1); m.use_nodes=True; p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*c,1); p.inputs['Metallic'].default_value=0; p.inputs['Roughness'].default_value=r; return m
mats={'masonry':mat('masonry',(.42,.36,.28),.9),'plinth':mat('plinth',(.29,.27,.23),.92),'roof':mat('roof',(.28,.25,.21),.92),'timber':mat('timber',(.19,.095,.04),.88)}
def solid(name,profile,y0,y1,role):
 n=len(profile); v=[(x,y,z) for y in (y0,y1) for x,z in profile]; f=[list(range(n)),list(range(n,2*n))]+[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)]
 mesh=bpy.data.meshes.new(name); mesh.from_pydata(v,[],f); mesh.update(); bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]); bm.to_mesh(mesh); bm.free(); mesh.update()
 obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mats[role])
def box(name,x0,x1,y0,y1,z0,z1,role): solid(name,[(x0,z0),(x1,z0),(x1,z1),(x0,z1)],y0,y1,role)
box('plinth',-2.3,2.3,-3.2,3.2,0,.2,'plinth')
box('body',-1.8,1.8,-3,3,.2,2.4,'masonry')
profile=[(-1.8,2.4)]+[(1.8*math.cos(math.pi-i*math.pi/16),2.4+1.2*math.sin(math.pi-i*math.pi/16)) for i in range(1,16)]+[(1.8,2.4)]
solid('barrel_roof',profile,-3,3,'roof')
for side in (-1,1):
 for idx,ym in enumerate((-1.7,1.7),1):
  solid(('left' if side<0 else 'right')+'_buttress_'+str(idx),[(side*1.8,.2),(side*2.18,.2),(side*1.98,1.9),(side*1.8,1.9)],ym-.22,ym+.22,'masonry')
box('closed_door',-.55,.55,-3.1,-3,.2,1.85,'timber')
if target.exists(): raise FileExistsError(target)
res=bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_yup=True)
if 'FINISHED' not in res: raise RuntimeError(str(res))
