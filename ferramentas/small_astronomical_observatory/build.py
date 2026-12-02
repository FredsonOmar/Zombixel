"""Original local exterior, Z-up metres. Static solid cosmetic construction."""
import bpy, math, sys, json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; T=R/'ferramentas/small_astronomical_observatory'; O=R/'output/small-astronomical-observatory/raw-build'
c=json.loads((T/'ownership.json').read_text(encoding='utf8'))
if (c['id'],c['owner']) != ('small_astronomical_observatory','fountain-follow-on-small-observatory'): raise ValueError('wrong claim')
name=sys.argv[sys.argv.index('--')+1]
if name not in ('observatory_a.glb','observatory_b.glb'): raise ValueError('wrong output')
p=O/name
if O.is_symlink() or p.exists() or p.is_symlink(): raise FileExistsError(str(p))
O.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
def mat(name,col,rough):
 m=bpy.data.materials.new(name); m.diffuse_color=(*col,1); m.use_nodes=True; b=m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=0; return m
M={n:mat(n,c,r) for n,c,r in [('mineral',(.37,.37,.34),.92),('offwhite',(.78,.76,.69),.9),('cornice',(.58,.58,.54),.9),('dome_bluegrey',(.25,.34,.39),.82),('shutter_dark',(.105,.15,.18),.84),('door',(.22,.19,.16),.9)]}
def mesh(n,v,f,materials,indices=None):
 me=bpy.data.meshes.new(n); me.from_pydata(v,[],f); me.update(); ob=bpy.data.objects.new(n,me); bpy.context.collection.objects.link(ob)
 for m in materials: me.materials.append(M[m])
 if indices:
  for face,idx in zip(me.polygons,indices): face.material_index=idx
 return ob
def ring(r,z): return [(r*math.cos(math.pi/16+i*math.pi/8),r*math.sin(math.pi/16+i*math.pi/8),z) for i in range(16)]
def cylinder(n,r,z0,z1,m):
 v=ring(r,z0)+ring(r,z1); f=[tuple(reversed(range(16))),tuple(range(16,32))]+[(i,(i+1)%16,(i+1)%16+16,i+16) for i in range(16)]; mesh(n,v,f,[m])
cylinder('plinth',2.3,0,.2,'mineral')
cylinder('body',2.0,.2,3.2,'offwhite')
cylinder('cornice',2.15,3.2,3.4,'cornice')
v=[]
for j in range(5):
 a=j*math.pi/10; v.extend(ring(2*math.cos(a),3.4+2*math.sin(a)))
v.append((0,0,5.4)); faces=[tuple(reversed(range(16)))]; indices=[0]
for j in range(4):
 for i in range(16):
  k=(i+1)%16; faces.append((j*16+i,j*16+k,(j+1)*16+k,(j+1)*16+i)); indices.append(1 if i in (10,11) else 0)
for i in range(16): faces.append((64+i,64+(i+1)%16,80)); indices.append(1 if i in (10,11) else 0)
mesh('dome',v,faces,['dome_bluegrey','shutter_dark'],indices)
# Door's rear lies in the front (-Y) polygon face; extrude out, not into the body.
y=-2*math.cos(math.pi/16); poly=[(-.34,y,.2),(.34,y,.2),(.34,y,1.94),(-.34,y,1.94)]; d=Vector((0,-.045,0))
if (Vector(poly[1])-Vector(poly[0])).cross(Vector(poly[2])-Vector(poly[1])).dot(d)<0: poly.reverse()
v=poly+[tuple(Vector(q)+d) for q in poly]; f=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]; mesh('door_panel',v,f,['door'])
if 'FINISHED' not in bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_apply=True): raise RuntimeError('export failed')
if json.loads((T/'ownership.json').read_text(encoding='utf8'))!=c: raise RuntimeError('claim changed')
print('CANDIDATE',p)
