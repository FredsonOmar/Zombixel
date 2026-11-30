"""Measure coplanar face area of imported transformed spoke/blade triangles."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]; p=Path(args[0]); report=Path(args[1])
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
def cross(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def area(poly): return abs(sum(poly[i][0]*poly[(i+1)%len(poly)][1]-poly[(i+1)%len(poly)][0]*poly[i][1] for i in range(len(poly)))/2) if len(poly)>2 else 0
def clip(subject,tri):
 if cross(*tri)<0: tri=tri[::-1]
 for i in range(3):
  a,b=tri[i],tri[(i+1)%3]; old=subject;subject=[]
  if not old: break
  for j,q in enumerate(old):
   r=old[j-1];u,v=cross(a,b,r),cross(a,b,q);ins=v>=-1e-10; prev=u>=-1e-10
   if ins!=prev:
    t=u/(u-v);subject.append((r[0]+t*(q[0]-r[0]),r[1]+t*(q[1]-r[1])))
   if ins:subject.append(q)
 return subject
def faces(o):
 o.data.calc_loop_triangles(); vs=[o.matrix_world@v.co for v in o.data.vertices]; result=[]
 for t in o.data.loop_triangles:
  v=[vs[i] for i in t.vertices]; normal=(v[1]-v[0]).cross(v[2]-v[0]);
  if normal.length and abs(normal.normalized().y)>.99999:result.append((sum(x.y for x in v)/3,[(x.x,x.z) for x in v]))
 return result
objs={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}; pairs=[]
for i in range(14):
 a=objs['Raio %02d'%i];b=objs['Pa %02d'%i];fa,fb=faces(a),faces(b); coinc=[]
 for ya,ta in fa:
  for yb,tb in fb:
   if abs(ya-yb)<1e-5:
    ar=area(clip(ta[:],tb[:]))
    if ar>1e-10:coinc.append({'y':(ya+yb)/2,'area':ar})
 ya=[x[0] for x in fa];yb=[x[0] for x in fb]; overlap=sum(x['area'] for x in coinc)
 pairs.append({'pair':i,'fronts_spoke':[min(ya),max(ya)],'fronts_blade':[min(yb),max(yb)],'coplanar_area':overlap,'contact_area':overlap if abs(max(yb)-min(ya))<1e-5 else 0})
red=any(x['coplanar_area']>.0001 and abs(x['fronts_blade'][0]-x['fronts_spoke'][0])<1e-5 for x in pairs)
valid=all(x['contact_area']>.005 and abs(x['fronts_blade'][0]-x['fronts_spoke'][0])>1e-5 and abs(x['fronts_blade'][1]-x['fronts_spoke'][1])>1e-5 for x in pairs)
result={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'tolerance':1e-5,'pairs':pairs,'red_same_facing_coplanar_overlay':red,'valid_opposed_face_contact':valid,'note':'Coplanar opposed mating faces necessarily overlap; forbidden overlap means same-facing exterior coincident faces.'}
report.write_text(json.dumps(result,indent=2));print('CONTACT',json.dumps({'red':red,'green':valid,'pairs':len(pairs),'min_contact':min(x['contact_area'] for x in pairs)}))
if not (red if 'red' in args else valid): raise RuntimeError('contact check failed')
