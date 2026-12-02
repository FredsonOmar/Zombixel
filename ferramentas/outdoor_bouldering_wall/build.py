"""Original static bouldering wall; offline staging only."""
from pathlib import Path
import json,sys
import bpy,bmesh
ROOT=Path(__file__).resolve().parents[2]
CLAIM=ROOT/'ferramentas/outdoor_bouldering_wall/ownership.json'
OUT=(ROOT/'output/outdoor-bouldering-wall').resolve()
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if len(args)!=1 or args[0] not in ('climb_a.glb','climb_b.glb'):
    raise SystemExit('Only climb_a.glb or climb_b.glb in owned staging permitted')
claim=json.loads(CLAIM.read_text(encoding='utf8'))
if claim.get('owner')!='fountain-follow-on-bouldering-wall' or claim.get('id')!='outdoor_bouldering_wall':
    raise SystemExit('Ownership mismatch')
if OUT != (ROOT/'output'/'outdoor-bouldering-wall').resolve() or OUT.parent != (ROOT/'output').resolve():
    raise SystemExit('Unsafe output path')
target=(OUT/args[0]).resolve()
if target.parent!=OUT: raise SystemExit('Unsafe target')
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def material(name,color,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.82;p.inputs['Metallic'].default_value=metal
    return m
steel=material('Powder coated steel',(.16,.19,.18),.35)
panel=material('Muted mineral panel',(.46,.43,.36))
colors=[material('Mineral sage',(.31,.42,.33)),material('Mineral ochre',(.61,.43,.23)),material('Mineral slate',(.27,.34,.38))]
def cube(name,lo,hi,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=tuple((a+b)/2 for a,b in zip(lo,hi)))
    o=bpy.context.object;o.name=name;o.dimensions=tuple(b-a for a,b in zip(lo,hi));bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
def prism(name,xlo,xhi,poly,mat):
    verts=[(x,y,z) for x in (xlo,xhi) for y,z in poly];n=len(poly)
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj);obj.data.materials.append(mat)
for side,x in [('left',-1.47),('right',1.47)]:
    cube('foot_'+side,(x-.09,-.55,0),(x+.09,1.25,.14),steel)
    cube('post_'+side,(x-.09,-.04,.14),(x+.09,.14,2.65),steel)
    prism('brace_'+side,x-.07,x+.07,[(.14,1.78),(.14,2.02),(.99,.14),(.78,.14)],steel)
for z in (.45,2.35):cube('rail_'+str(z),(-1.38,-.04,z-.075),(1.38,.12,z+.075),steel)
for i in range(2):cube('panel_'+str(i),(-1.38+i*1.38,-.14,.34),(-.012+i*1.392,-.04,2.48),panel)
placements=[(-1.05,.62),(-.62,.8),(-.19,.56),(.3,.72),(.83,.57),(1.12,.96),(.59,1.13),(.19,1.0),(-.48,1.22),(-1.05,1.43),(-.75,1.84),(-.16,1.68),(.37,1.83),(.98,1.65),(.7,2.19),(-.37,2.21)]
for i,(x,z) in enumerate(placements):
    w=.11+.015*(i%3);h=.085+.012*(i%4);d=.08+.012*(i%3)
    base=[(x-w,-.14,z-h),(x+w,-.14,z-h),(x+w,-.14,z+h),(x-w,-.14,z+h)]
    front=[(x-w*.52+d*.08,-.14-d,z-h*.50),(x+w*.46+d*.08,-.14-d,z-h*.55),(x+w*.52+d*.08,-.14-d,z+h*.48),(x-w*.45+d*.08,-.14-d,z+h*.54)]
    mesh=bpy.data.meshes.new('hold_mesh');mesh.from_pydata(base+front,[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(mesh);bm.free()
    o=bpy.data.objects.new('hold_%02d'%i,mesh);bpy.context.collection.objects.link(o);o.data.materials.append(colors[i%3])
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',use_selection=True,export_yup=True,export_apply=True,export_animations=False)
print('EXPORTED',target)
