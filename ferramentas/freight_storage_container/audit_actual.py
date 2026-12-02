import bpy, json, hashlib, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
P=Path(args[0]).resolve() if args else ROOT/'output/freight-storage-container/container_a.glb'
REPORT=Path(args[1]).resolve() if len(args)>1 else ROOT/'output/freight-storage-container'
H=lambda:hashlib.sha256(P.read_bytes()).hexdigest(); before=H()
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(P));bpy.context.view_layer.update()
obs=[o for o in bpy.context.scene.objects if o.type=='MESH']
def group(n): return [o for o in obs if o.name==n or o.name.startswith(n+'.')]
def samples(o):
 v=[o.matrix_world@x.co for x in o.data.vertices]; pts=list(v)
 for p in o.data.polygons:
  a=[v[i] for i in p.vertices];pts.append(sum(a,Vector())/len(a));pts.extend((a[i]+a[(i+1)%len(a)])/2 for i in range(len(a)))
 return pts
def tree(o):return BVHTree.FromPolygons([o.matrix_world@x.co for x in o.data.vertices],[list(p.vertices) for p in o.data.polygons])
def dist(a,b):
 x,y=tree(a),tree(b)
 if x.overlap(y):return 0.0
 return min([y.find_nearest(p)[3] for p in samples(a)]+[x.find_nearest(p)[3] for p in samples(b)])
def check(o,targets,role):
 vals=[(dist(o,x),x.name) for x in targets if x!=o]; d,n=min(vals) if vals else (999,None)
 return dict(part=o.name,role=role,nearest=n,distance=round(d,6),passed=d<=.002)
def support():
 r=[]
 for w,rail in [('long_wall_left','lower_long_rail'),('long_wall_right','lower_long_rail'),('back_corrugated','end_bottom_rail')]:
  for o in group(w):r.append(check(o,group(rail),'wall to bottom rail'))
 for o in group('corner_post'):r.append(check(o,group('lower_long_rail')+group('end_bottom_rail'),'post to base'))
 for name,targets in [('crowned_roof',group('upper_long_rail')+group('end_top_rail')),('floor',group('lower_long_rail')+group('end_bottom_rail'))]:
  for o in group(name):
   for t in targets:r.append(check(o,[t],name+' to frame rail'))
 for o in group('roof_rib'):r.append(check(o,group('crowned_roof'),'rib to roof'))
 return r
def joints():
 r=[]
 for panel in group('door_panel_-1')+group('door_panel_1'):
  for z in (.4,1.25,2.16):
   match=lambda n:[x for x in group(n) if x.matrix_world.translation.y*panel.matrix_world.translation.y>0 and abs(x.matrix_world.translation.z-z)<.02]
   a,b=match('hinge_leaf'),match('hinge_knuckle')
   if not a or not b:r.append(dict(part=panel.name,role='hinge pair at '+str(z),passed=False));continue
   leaf=a[0];r.append(check(leaf,b,'hinge to knuckle'))
   r.append(check(leaf,[x for x in group('corner_post') if x.matrix_world.translation.x<0 and x.matrix_world.translation.y*panel.matrix_world.translation.y>0],'hinge to post'))
   r.append(check(leaf,[x for x in group('door_stile') if x.matrix_world.translation.y*panel.matrix_world.translation.y>0],'hinge to stile'))
 for bar in group('locking_bar'):
  for z in (.38,1.15,2.2):
   a=[x for x in group('bar_bracket') if abs(x.matrix_world.translation.y-bar.matrix_world.translation.y)<.001 and abs(x.matrix_world.translation.z-z)<.02]
   if not a:r.append(dict(part=bar.name,role='bracket at '+str(z),passed=False));continue
   r.append(check(bar,a,'bar to bracket'));r.append(check(a[0],[x for x in group('door_panel_-1')+group('door_panel_1') if x.matrix_world.translation.y*bar.matrix_world.translation.y>0],'bracket to panel'))
 for n in ('door_stile','door_crossbar','door_panel_rail'):
  for o in group(n):r.append(check(o,[x for x in group('door_panel_-1')+group('door_panel_1') if x.matrix_world.translation.y*o.matrix_world.translation.y>0],n+' to panel'))
 return r
def corr():
 r=[]
 for n,axis in [('long_wall_left',1),('long_wall_right',1),('back_corrugated',0)]:
  for o in group(n):
   v=sorted(set(round((o.matrix_world@x.co)[axis],5) for x in o.data.vertices)); out=v[:2] if n=='long_wall_left' else v[-2:];d=round(abs(out[-1]-out[0]),5) if len(out)>1 else 0
   r.append(dict(part=n,levels=v,outer_depth=d,passed=len(v)>=3 and d>=.04))
 return r
def rib_seating():
 roof=tree(group('crowned_roof')[0]);rows=[]
 for rib in group('roof_rib'):
  vertices=[rib.matrix_world@v.co for v in rib.data.vertices]
  x=(min(p.x for p in vertices)+max(p.x for p in vertices))/2
  mesh=tree(rib)
  for y in (-.9,-.5,0,.5,.9):
   top=roof.ray_cast(Vector((x,y,5)),Vector((0,0,-1)),10)[0]
   bottom=mesh.ray_cast(Vector((x,y,0)),Vector((0,0,1)),5)[0]
   gap=bottom.z-top.z if top is not None and bottom is not None else None
   rows.append(dict(part=rib.name,role='rib underside seated on crown',xy=[x,y],gap=gap,passed=gap is not None and abs(gap)<=.002))
 return rows
def summary(rows):return dict(passed=bool(rows) and all(x['passed'] for x in rows),checks=len(rows),failed=sum(not x['passed'] for x in rows),details=rows)
s,j,c,ribs=support(),joints(),corr(),rib_seating();controls=[]
def mutate(name,do,undo,fn,baseline):
 do();bpy.context.view_layer.update();rows=fn();undo();bpy.context.view_layer.update()
 old={(x['part'],x.get('role','corrugation')) for x in baseline if not x['passed']};new=[x for x in rows if not x['passed'] and (x['part'],x.get('role','corrugation')) not in old]
 controls.append(dict(name=name,detected=bool(new),new_failures=new))
leaf=group('hinge_leaf')[0]
mutate('missing hinge leaf',lambda:obs.remove(leaf),lambda:obs.append(leaf),joints,j)
bar=group('locking_bar')[0];loc=bar.location.copy()
mutate('detached bar',lambda:setattr(bar,'location',loc+Vector((-.2,0,0))),lambda:setattr(bar,'location',loc),joints,j)
roof=group('crowned_roof')[0];loc2=roof.location.copy()
mutate('detached roof',lambda:setattr(roof,'location',loc2+Vector((0,0,.3))),lambda:setattr(roof,'location',loc2),support,s)
w=group('long_wall_right')[0];saved=[v.co.copy() for v in w.data.vertices]
def flat():
 inv=w.matrix_world.inverted()
 for v in w.data.vertices:
  p=w.matrix_world@v.co
  if p.y>1.14:p.y=1.12
  v.co=inv@p
 w.data.update()
def restore():
 for v,p in zip(w.data.vertices,saved):v.co=p
 w.data.update()
mutate('flattened corrugation',flat,restore,corr,c)
rib=group('roof_rib')[0];ribloc=rib.location.copy()
mutate('raised roof rib',lambda:setattr(rib,'location',ribloc+Vector((0,0,.1))),lambda:setattr(rib,'location',ribloc),rib_seating,ribs)
common=dict(asset=str(P),sha256_before=before,sha256_after=H(),tolerance=.002,object_count=len(obs),method='Imported GLB world-space meshes; triangle BVH overlap and bidirectional vertex/edge midpoint/face centroid samples against actual triangles; finite sampling, not exhaustive contact or physics proof. Controls are independent in-memory mutations.')
geo={**common,'support':summary(s),'corrugation':summary(c),'rib_seating':summary(ribs),'negative_controls':controls[2:]};joint={**common,'joints':summary(j),'negative_controls':controls[:2]}
geo['passed']=all(geo[k]['passed'] for k in ('support','corrugation','rib_seating')) and all(c['detected'] for c in geo['negative_controls']) and before==H()
joint['passed']=joint['joints']['passed'] and all(c['detected'] for c in joint['negative_controls']) and before==H()
for n,d in [('geometry-report.json',geo),('joint-report.json',joint)]: (REPORT/n).write_text(json.dumps(d,indent=2),encoding='utf8')
print('RESULT',json.dumps({'support':(len(s),sum(not x['passed'] for x in s)),'joints':(len(j),sum(not x['passed'] for x in j)),'corrugation':c,'controls':[(x['name'],x['detected']) for x in controls],'unchanged':before==H()}))
if not geo['passed'] or not joint['passed']:raise SystemExit(1)
