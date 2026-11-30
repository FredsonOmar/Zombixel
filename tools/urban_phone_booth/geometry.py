"""Finite exported-triangle support and aperture acceptance for one static booth.
Mixar --python geometry.py -- INPUT.glb OUTPUT.json. No physics certification.
"""
from pathlib import Path
import hashlib,json,sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];TOL=.001
REQUIRED={'base','base_inset','roof','post_L_front','post_L_rear','post_R_front','post_R_rear','side_L_lower','side_L_upper','side_L_glass','side_R_lower','side_R_upper','side_R_glass','rear_lower','rear_midrail','rear_toprail','rear_glass','phone_cabinet','phone_face','phone_display_blank','handset_bracket_0.78','handset_bracket_1.04','handset_grip','handset_end_0.78','handset_end_1.04','cord'}|{'button_%d_%d'%(r,c) for r in range(4) for c in range(3)}
def bounds(ts):return [(min(p[k] for t in ts for p in t),max(p[k] for t in ts for p in t)) for k in range(3)]
def tree(ts):
 pts=[Vector(p) for t in ts for p in t];return BVHTree.FromPolygons(pts,[(i,i+1,i+2) for i in range(0,len(pts),3)],all_triangles=True)
def translated(ts,d):return [tuple(tuple(p[k]+d[k] for k in range(3)) for p in t) for t in ts]
def cube(lo,hi):
 p=[(lo[0],lo[1],lo[2]),(hi[0],lo[1],lo[2]),(hi[0],hi[1],lo[2]),(lo[0],hi[1],lo[2]),(lo[0],lo[1],hi[2]),(hi[0],lo[1],hi[2]),(hi[0],hi[1],hi[2]),(lo[0],hi[1],hi[2])]
 return [tuple(p[i] for i in t) for t in [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]]
def audit(meshes):
 checks=[];contacts=[];bb={n:bounds(ts) for n,ts in meshes.items()};trees={n:tree(ts) for n,ts in meshes.items()}
 def add(name,passed,**d):checks.append({'check':name,'passed':bool(passed),**d})
 add('required_inventory',set(meshes)==REQUIRED,missing=sorted(REQUIRED-set(meshes)),extra=sorted(set(meshes)-REQUIRED))
 def contact(a,b):
  if a not in meshes or b not in meshes:return False
  if trees[a].overlap(trees[b]):return True
  for left,right in ((a,b),(b,a)):
   for tri in meshes[left]:
    v=[Vector(p) for p in tri];pts=v+[(v[i]+v[(i+1)%3])/2 for i in range(3)]+[sum(v,Vector())/3]
    if any(trees[right].find_nearest(p,TOL)[0] is not None for p in pts):return True
  return False
 def pair(a,b):
  ok=contact(a,b);add('component_contact',ok,parts=[a,b]);contacts.append([a,b]);return ok
 def seat(a,b):
  if a not in bb or b not in bb:add('seated_support',False,parts=[a,b]);return
  aa=bb[a];support=trees[b];own=trees[a];samples=[]
  for fx,fy in ((.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8)):
   x=aa[0][0]+fx*(aa[0][1]-aa[0][0]);y=aa[1][0]+fy*(aa[1][1]-aa[1][0]);z=aa[2][0]
   lower=own.ray_cast(Vector((x,y,z-.01)),Vector((0,0,1)),.02)[0]
   upper=support.ray_cast(Vector((x,y,z+.01)),Vector((0,0,-1)),3)[0]
   samples.append(lower.z-upper.z if lower is not None and upper is not None else None)
  add('seated_support',all(g is not None and abs(g)<=TOL for g in samples),parts=[a,b],gaps_m=samples,samples=5)
 add('ground_datum','base' in bb and abs(bb['base'][2][0])<=TOL)
 seat('base_inset','base')
 for p in ('post_L_front','post_L_rear','post_R_front','post_R_rear'):
  seat(p,'base')
  if p in bb and 'roof' in trees:
   b=bb[p];hits=[]
   for fx,fy in ((.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8)):
    x=b[0][0]+fx*(b[0][1]-b[0][0]);y=b[1][0]+fy*(b[1][1]-b[1][0]);h=trees['roof'].ray_cast(Vector((x,y,b[2][1]-.01)),Vector((0,0,1)),.03)[0];hits.append(h.z-b[2][1] if h is not None else None)
   add('roof_on_post',all(g is not None and abs(g)<=TOL for g in hits),post=p,gaps_m=hits)
 for s in ('L','R'):
  for level in ('lower','upper'):
   pair('side_'+s+'_'+level,'post_'+s+'_front');pair('side_'+s+'_'+level,'post_'+s+'_rear');pair('side_'+s+'_'+level,'side_'+s+'_glass')
  pair('side_'+s+'_glass','post_'+s+'_front');pair('side_'+s+'_glass','post_'+s+'_rear')
 seat('rear_lower','base');seat('rear_midrail','rear_lower');seat('rear_glass','rear_midrail');pair('rear_toprail','rear_glass')
 for n in ('rear_lower','rear_midrail','rear_toprail','rear_glass'):
  pair(n,'post_L_rear');pair(n,'post_R_rear')
 for a,b in [('phone_cabinet','rear_lower'),('phone_face','phone_cabinet'),('phone_display_blank','phone_face'),('handset_grip','handset_end_0.78'),('handset_grip','handset_end_1.04'),('cord','handset_end_0.78'),('cord','phone_cabinet')]:pair(a,b)
 for z in ('0.78','1.04'):
  pair('handset_bracket_'+z,'phone_face');pair('handset_bracket_'+z,'handset_end_'+z)
 for r in range(4):
  for c in range(3):pair('button_%d_%d'%(r,c),'phone_face')
 # Check the whole assembly for the finite front entrance corridor, clipped
 # before the installed rear phone. Recessed wall/glass is outside this slab.
 alltree=tree([t for ts in meshes.values() for t in ts]);free=[];edge=[]
 for x in (-.3,-.15,0,.15,.3):
  for z in (.25,.65,1.05,1.45,1.85,2.1):free.append(alltree.ray_cast(Vector((x,-.6,z)),Vector((0,1,0)),.75)[0] is None)
 for x in (-.48,.48):
  for z in (.3,1,2):edge.append(alltree.ray_cast(Vector((x,-.6,z)),Vector((0,1,0)),.2)[0] is not None)
 add('front_entrance_corridor',all(free) and all(edge),clear_samples=len(free),blocked_samples=sum(not v for v in free),boundary_hits=sum(edge),ray_region={'x':[-.3,.3],'z':[.25,2.1],'origin_y':-.6,'length_y':.75})
 opaque=tree([t for n,ts in meshes.items() if not n.endswith('_glass') for t in ts]);panes=[]
 for sign in (-1,1):
  for y in (-.25,0,.25):
   for z in (.65,1.2,1.8):panes.append(opaque.ray_cast(Vector((sign*.55,y,z)),Vector((-sign,0,0)),.14)[0] is None)
 for x in (-.28,0,.28):
  for z in (1.3,1.6,1.9):panes.append(opaque.ray_cast(Vector((x,.55,z)),Vector((0,-1,0)),.14)[0] is None)
 add('opaque_pane_apertures',all(panes),clear_samples=len(panes),blocked_samples=sum(not v for v in panes),scope='0.14m slabs through both sides and rear upper pane, excluding glazing only; no full interior transmission claim')
 return {'passed':all(c['passed'] for c in checks),'checks':checks,'required_contact_pairs':contacts,'tolerance_m':TOL,'scope':'Finite seating/contact and aperture rays on transformed triangles. Not continuous navigation, engineering, physics or complete interference proof.'}
def main():
 args=sys.argv[sys.argv.index('--')+1:];assert len(args)==2;p=Path(args[0]);out=Path(args[1]);sha=hashlib.sha256(p.read_bytes()).hexdigest()
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update();meshes={}
 for o in bpy.context.scene.objects:
  if o.type!='MESH':continue
  o.data.calc_loop_triangles();meshes[o.name]=[tuple(tuple(o.matrix_world@o.data.vertices[i].co) for i in tri.vertices) for tri in o.data.loop_triangles]
 result=audit(meshes);controls={}
 for name,part,d,check in [('raised_post','post_L_front',(0,0,.03),'seated_support'),('detached_roof','roof',(0,0,.06),'roof_on_post'),('floating_phone','phone_cabinet',(0,-.2,0),'component_contact'),('disconnected_cord','cord',(0,-.2,0),'component_contact')]:
  mut=dict(meshes);mut[part]=translated(mut[part],d);r=audit(mut);controls[name]=any(c['check']==check and not c['passed'] for c in r['checks'])
 for name,part,ts,check in [('capped_entrance','negative_front_cap',cube((-.4,-.55,.1),(.4,-.53,2.2)),'front_entrance_corridor'),('opaque_pane','negative_side_cap',cube((-.49,-.4,.5),(-.47,.4,2.0)),'opaque_pane_apertures')]:
  mut=dict(meshes);mut[part]=ts;r=audit(mut);controls[name]=any(c['check']==check and not c['passed'] for c in r['checks'])
 result.update(sha256=sha,negative_controls=controls,geometry_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest());result['passed']=result['passed'] and all(controls.values());assert sha==hashlib.sha256(p.read_bytes()).hexdigest()
 out.write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps({'passed':result['passed'],'sha256':sha,'checks':len(result['checks']),'failed':[c for c in result['checks'] if not c['passed']],'controls':controls},indent=2));raise SystemExit(0 if result['passed'] else 1)
if __name__=='__main__':main()
