"""Original generic closed stone chest tomb; no text, remains or chamber."""
import bpy,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/cemetery-stone-chest-tomb'
claim=json.loads((ROOT/'ferramentas/cemetery_stone_chest_tomb/ownership.json').read_text(encoding='utf8'))
assert claim['owner']=='fountain-follow-on-stone-tomb'
name=sys.argv[sys.argv.index('--')+1];assert name in ('tomb_a.glb','tomb_b.glb')
assert not OUT.is_symlink() and not (OUT/name).is_symlink()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
m=bpy.data.materials.new('Warm gray matte mineral');m.diffuse_color=(.38,.355,.315,1);m.use_nodes=True
p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(.38,.355,.315,1);p.inputs['Metallic'].default_value=0;p.inputs['Roughness'].default_value=.88
if 'Specular IOR Level' in p.inputs:p.inputs['Specular IOR Level'].default_value=.24
def mesh(n,v,f):
 me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();ob=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(ob);me.materials.append(m)
def box(n,x0,x1,y0,y1,z0,z1):
 v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
 mesh(n,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
box('ground_plinth',-.675,.675,-1.25,1.25,0,.12)
box('stepped_base',-.55,.55,-1.13,.88,.12,.27)
box('solid_backing_core',-.43,.43,-1.02,.78,.27,.78)
for label,a,b in [('left',-.48,-.43),('right',.43,.48)]:
 box(label+'_lower',a,b,-1.02,.78,.27,.37)
 box(label+'_upper',a,b,-1.02,.78,.68,.78)
 box(label+'_front',a,b,-1.02,-.87,.37,.68)
 box(label+'_rear',a,b,.63,.78,.37,.68)
box('end_lower',-.48,.48,-1.07,-1.02,.27,.37)
box('end_upper',-.48,.48,-1.07,-1.02,.68,.78)
box('end_left',-.48,-.33,-1.07,-1.02,.37,.68)
box('end_right',.33,.48,-1.07,-1.02,.37,.68)
# A single convex solid with genuine sloped lower/upper bevel bands, not slabs.
rings=[(-.49,.49,-1.08,.84,.78),(-.55,.55,-1.14,.90,.84),(-.55,.55,-1.14,.90,.90),(-.49,.49,-1.08,.84,.96)]
v=[p for x0,x1,y0,y1,z in rings for p in [(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]]
f=[(3,2,1,0),(12,13,14,15)]
for k in range(3):
 for i in range(4):f.append((k*4+i,k*4+(i+1)%4,(k+1)*4+(i+1)%4,(k+1)*4+i))
mesh('single_beveled_lid',v,f)
box('plain_headstone',-.44,.44,.96,1.12,.12,1.55)
bpy.ops.export_scene.gltf(filepath=str(OUT/name),export_format='GLB',export_apply=True)
print('CANDIDATE',OUT/name)
