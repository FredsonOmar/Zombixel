"""Original arch, local procedural authoring; Z up, metres."""
import bpy, sys, math, json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; C=R/'ferramentas/plaza_mineral_memorial_arch/ownership.json'; O=R/'output/plaza-mineral-memorial-arch/raw-build'
claim=json.loads(C.read_text(encoding='utf8')); assert (claim['id'],claim['owner'])==('plaza_mineral_memorial_arch','fountain-follow-on-memorial-arch')
name=sys.argv[sys.argv.index('--')+1]; assert name in ('arch_a.glb','arch_b.glb')
p=O/name; assert not O.is_symlink() and not p.exists() and not p.is_symlink(); O.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def material(n,c):
 m=bpy.data.materials.new(n); m.diffuse_color=(*c,1); m.use_nodes=True; bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*c,1); bs.inputs['Roughness'].default_value=.9; return m
mats={'stone':material('stone',(.68,.62,.53)),'keystone':material('keystone',(.57,.52,.45))}
def prism(n,poly,d,mat='stone'):
 if (Vector(poly[1])-Vector(poly[0])).cross(Vector(poly[2])-Vector(poly[1])).dot(Vector(d))<0: poly=list(reversed(poly))
 k=len(poly); v=poly+[tuple(Vector(x)+Vector(d)) for x in poly]; f=[tuple(reversed(range(k))),tuple(range(k,2*k))]+[(i,(i+1)%k,(i+1)%k+k,i+k) for i in range(k)]
 me=bpy.data.meshes.new(n); me.from_pydata(v,[],f); me.update(); ob=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(ob); me.materials.append(mats[mat])
def box(n,x0,x1,y0,y1,z0,z1): prism(n,[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)],(0,0,z1-z0))
for side,x0,x1,c in [('left',-1.65,-1.2,-1.425),('right',1.2,1.65,1.425)]:
 box('pad_'+side,c-.45,c+.45,-.6,.6,0,.2); box('pier_'+side,x0,x1,-.325,.325,.2,2.05); box('impost_'+side,x0,x1,-.325,.325,2.05,2.2)
for i in range(9):
 a=i*math.pi/9; b=(i+1)*math.pi/9
 def pt(r,t): return (r*math.cos(t),-.325,2.2+r*math.sin(t))
 prism('voussoir_%02d'%i,[pt(1.2,a),pt(1.65,a),pt(1.65,b),pt(1.2,b)],(0,.65,0),'keystone' if i==4 else 'stone')
bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_apply=True)
assert json.loads(C.read_text(encoding='utf8'))==claim
print('CANDIDATE',p)
