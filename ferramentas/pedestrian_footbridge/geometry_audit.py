"""Audit world-space triangles imported from the delivered GLB; run via Mixar --background."""
import bpy, json, hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[2]
model=R/'assets/environment_3d/pedestrian_footbridge/passarela_metalica.glb'
out=R/'output/pedestrian-footbridge/geometry-validation.json'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(model)); bpy.context.view_layer.update()
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
def bounds(o):
 p=[o.matrix_world@v.co for v in o.data.vertices]
 return [[min(v[i] for v in p),max(v[i] for v in p)] for i in range(3)]
def tree(o):
 verts=[o.matrix_world@v.co for v in o.data.vertices]
 return BVHTree.FromPolygons(verts,[list(p.vertices) for p in o.data.polygons])
# Importer restores Blender Z-up. Names select physical roles; contact and clearance
# are tested on actual imported triangle surfaces, not source dimensions.
panels=[o for o in objs if o.name.startswith('Painel piso')]
girders=[o for o in objs if o.name.startswith('Longarina')]
supports=[o for o in objs if o.name.startswith('Apoio concreto')]
assert len(panels)==20 and len(girders)==2 and len(supports)==2
T={o.name:tree(o) for o in objs}; contacts=[]
def downward(x,y,z,targets):
 hits=[]
 for o in targets:
  loc,normal,index,dist=T[o.name].ray_cast(Vector((x,y,z)),Vector((0,0,-1)),0.05)
  if loc is not None: hits.append((dist,o.name))
 return min(hits) if hits else None
for p in panels:
 b=bounds(p); x=(b[0][0]+b[0][1])/2
 for y in (-1.0,1.0):
  hit=downward(x,y,b[2][0]+0.01,girders)
  assert hit and abs(hit[0]-.01)<0.001, (p.name,y,hit)
  contacts.append({'panel':p.name,'x':x,'y':y,'gap_m':hit[0]-.01,'support':hit[1]})
for g in girders:
 b=bounds(g); y=sum(b[1])/2
 for x in (-4.2,4.2):
  hit=downward(x,y,b[2][0]+.01,supports)
  assert hit and abs(hit[0]-.01)<.001, (g.name,x,hit)
# Reject any imported triangle intersecting the open box under the deck.
# A triangle fully inside is detected as well as crossing the box surface.
lo=Vector((-3.99,-.85,.02)); hi=Vector((3.99,.85,.44))
verts=[Vector((x,y,z)) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z)]
faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
box=BVHTree.FromPolygons(verts,faces); obstacles=[]
for o in objs:
 if box.overlap(T[o.name]) or any(all(lo[i]<v[i]<hi[i] for i in range(3)) for v in (o.matrix_world@q.co for q in o.data.vertices)):
  obstacles.append(o.name)
assert not obstacles, obstacles
under_box={'min':list(lo),'max':list(hi)}
# Pedestrian corridor above the walking surface: 1.8 m wide and 1.8 m high.
lo=Vector((-3.99,-.90,.81)); hi=Vector((3.99,.90,2.61))
verts=[Vector((x,y,z)) for x in (lo.x,hi.x) for y in (lo.y,hi.y) for z in (lo.z,hi.z)]
box=BVHTree.FromPolygons(verts,faces); corridor_obstacles=[]
for o in objs:
 if box.overlap(T[o.name]) or any(all(lo[i]<v[i]<hi[i] for i in range(3)) for v in (o.matrix_world@q.co for q in o.data.vertices)):
  corridor_obstacles.append(o.name)
assert not corridor_obstacles, corridor_obstacles
report={'model':model.relative_to(R).as_posix(),'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'coordinates':'Mixar Z-up, meters','panel_girder_contacts':contacts,'girder_abutment_contacts':4,'clear_box_m':{'min':list(lo),'max':list(hi)},'underpass_box_m':under_box,'obstacles':obstacles,'corridor_obstacles':corridor_obstacles,'passed':True,'scope':'Geometric surface intersection and sampled contacts; not structural certification, collision or engine test.'}
out.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8'); print('GEOMETRY_PASS',len(contacts),json.dumps(report['clear_box_m']))
