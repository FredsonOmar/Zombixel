"""Indexed, world-transformed GLB audit; convex SAT, contact clipping and finite rays.
Source Z-up coordinates are recovered by the proper rotation (x,-z,y) from glTF.
No boxes substituted for actual exported triangles; no model writes.
"""
from pathlib import Path
import hashlib, importlib.util, json
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/louvered-weather-instrument-shelter';T=2e-5
X,Y,Z=np.eye(3)

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
reader=load('shelter_reader',ROOT/'ferramentas/rural_livestock_loading_ramp/geometry.py')
c=load('shelter_convex',ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')
def guard():
 p=ROOT/'ferramentas/louvered_weather_instrument_shelter/ownership.json';d=json.loads(p.read_text(encoding='utf8'))
 if d.get('id')!='louvered_weather_instrument_shelter' or d.get('owner')!='fountain-follow-on-louvered-shelter':raise ValueError('Claim mismatch')
 if OUT.is_symlink() or OUT.resolve().parent!=(ROOT/'output').resolve():raise ValueError('Unsafe staging')
 return p
def safe_file(name):
 guard();p=OUT/name
 if p.is_symlink() or p.resolve().parent!=OUT.resolve():raise ValueError('Unsafe staging file')
 return p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def meshes(path):return {n:t[:,:,[0,2,1]]*np.array([1,-1,1]) for n,t in reader.load_triangles(path).items()}
def jobs():
 j=[]
 def add(kind,a,b,n,w,h):j.append(dict(kind=kind,part=a,support=b,direction=c.unit(n).tolist(),width_m=w,height_m=h,target_area_m2=w*h,area_budget_m2=2*(w+h)*T))
 for sx,sign in [('L',-1),('R',1)]:
  for sy,ysign in [('F',-1),('B',1)]:
   corner=sx+sy
   add('leg_foot','leg_'+corner,'foot_'+corner,Z,.09,.09)
   add('floor_leg','raised_floor','leg_'+corner,Z,.09,.09)
   add('underrail_end','underrail_'+sy,'leg_'+corner,-sign*X,.09,.09)
   add('underrail_end','underrail_'+sx,'leg_'+corner,-ysign*Y,.09,.09)
   add('post_floor','post_'+corner,'raised_floor',Z,.09,.09)
   add('wedge_post','roof_wedge_'+sx,'post_'+corner,Z,.09,.09)
  side='left' if sx=='L' else 'right'
  add('wedge_upper','roof_wedge_'+sx,'upper_'+side,Z,.09,.56)
  add('roof_wedge','single_slope_roof','roof_wedge_'+sx,np.array([0.,-.09/.74,1.]),.09,float(np.hypot(.74,.09)))
 for wall,endtags,axis,span in [('front_door',['LF','RF'],X,.81),('back',['LB','RB'],X,.81),('left',['LF','LB'],Y,.56),('right',['RF','RB'],Y,.56)]:
  add('sill_floor','sill_'+wall,'raised_floor',Z,span,.09)
  for k,corner in enumerate(endtags):
   n=axis if k==0 else -axis
   for role in ('sill','upper'):add(role+'_post',role+'_'+wall,'post_'+corner,n,.09,.07)
   for i in range(5):add('louver_end',wall+'_louver_%02d'%i,'post_'+corner,n,.084,.027)
 return j
JOBS=jobs();BASES={'foot_'+s+t for s in ('L','R') for t in ('F','B')}
EXPECTED=BASES|{j[k] for j in JOBS for k in ('part','support')}
from ownhelpers import nominal_meshes
NOMINAL=nominal_meshes()
assert set(NOMINAL)==EXPECTED
def projected(t,n):
 axis=np.eye(3)[np.argmin(abs(n))];x=c.unit(np.cross(n,axis));y=np.cross(n,x)
 return np.stack((t@x,t@y),axis=-1)
for j in JOBS:
 n=np.array(j['direction']);a,ah=c.face(NOMINAL[j['part']],-n);b,bh=c.face(NOMINAL[j['support']],n)
 patches=[c.clip(f,g) for f in projected(a,n) for g in projected(b,n)]
 j['nominal_patch_polygons_2d']=[p.tolist() for p in patches if c.area(p)>1e-14]
 j['nominal_plane_m']=-ah
 assert abs(-ah-bh)<1e-12
 assert abs(sum(c.area(np.array(p)) for p in j['nominal_patch_polygons_2d'])-j['target_area_m2'])<1e-10

def contact(m,j):
 a,b=j['part'],j['support'];n=np.array(j['direction'])
 if a not in m or b not in m:return dict(passed=False,reason='part or support removed')
 try:u,uh=c.face(m[a],-n);v,vh=c.face(m[b],n)
 except ValueError as e:return dict(passed=False,reason=str(e))
 gap=-uh-vh;axis=np.eye(3)[np.argmin(abs(n))];x=c.unit(np.cross(n,axis));y=np.cross(n,x)
 project=lambda t:np.stack((t@x,t@y),axis=-1)
 covered=sum(c.area(c.clip(f,g)) for f in project(u) for g in project(v))
 target,budget=j['target_area_m2'],j['area_budget_m2']
 patches=[np.array(p) for p in j['nominal_patch_polygons_2d']]
 patch_coverage=lambda faces:sum(c.area(c.clip(p,t)) for p in patches for t in projected(faces,n))
 part_covered,support_covered=patch_coverage(u),patch_coverage(v)
 return dict(part_nominal_patch_coverage_m2=float(part_covered),support_nominal_patch_coverage_m2=float(support_covered),passed=bool(abs(gap)<=T and abs(-uh-j['nominal_plane_m'])<=T and abs(vh-j['nominal_plane_m'])<=T and abs(covered-target)<=budget and abs(part_covered-target)<=budget and abs(support_covered-target)<=budget),signed_gap_m=float(gap),covered_area_m2=float(covered),target_area_m2=target,residue_m2=max(0.,target-covered),area_budget_m2=budget)
def interface_controls(m,j):
 a,b=j['part'],j['support'];n=np.array(j['direction']);ta,tb=m[a],m[b]
 tan=c.unit(np.cross(n,np.eye(3)[np.argmin(abs(n))]));span=float(np.ptp(ta.reshape(-1,3)@tan)+np.ptp(tb.reshape(-1,3)@tan)+1)
 # Affine in-plane contraction of BOTH real triangle sets preserves their planes,
 # and quarters their overlap, while the independent nominal target stays fixed.
 u,uh=c.face(ta,-n);v,vh=c.face(tb,n)
 axis=np.eye(3)[np.argmin(abs(n))];xx=c.unit(np.cross(n,axis));yy=np.cross(n,xx)
 pp=np.concatenate([np.array(p) for p in j['nominal_patch_polygons_2d']]).mean(0)
 center=xx*pp[0]+yy*pp[1]+n*j['nominal_plane_m']
 shrink=lambda t:t-.5*((t-center)-np.einsum('...i,i->...',t-center,n)[...,None]*n)
 cases={'removed_support':{k:t for k,t in m.items() if k!=b},'separated_2mm':{**m,a:ta+n*.002},'buried_2mm':{**m,a:ta-n*.002},'lateral_contact_loss':{**m,a:ta+tan*span},'partial_fixed_area_loss':{**m,a:shrink(ta),b:shrink(tb)}}
 # Delete one support contact triangle selected by measured lost coverage.
 normals=np.cross(tb[:,1]-tb[:,0],tb[:,2]-tb[:,0]);normals/=np.linalg.norm(normals,axis=1)[:,None]
 candidates=[]
 for i in np.where(normals@n>1-1e-6)[0]:
  damaged={**m,b:np.delete(tb,int(i),axis=0)};candidates.append((contact(damaged,j).get('covered_area_m2',0),damaged))
 support_losses=[dict(triangle_index=int(i),lost_coverage_m2=float(j['target_area_m2']-contact({**m,b:np.delete(tb,int(i),axis=0)},j).get('covered_area_m2',0)),rejected=not contact({**m,b:np.delete(tb,int(i),axis=0)},j)['passed']) for i in np.where(normals@n>1-1e-6)[0]]
 if candidates:cases['support_contact_triangle_removed']=min(candidates,key=lambda v:v[0])[1]
 normals_a=np.cross(ta[:,1]-ta[:,0],ta[:,2]-ta[:,0]);normals_a/=np.linalg.norm(normals_a,axis=1)[:,None]
 candidates=[]
 for i in np.where(normals_a@(-n)>1-1e-6)[0]:
  damaged={**m,a:np.delete(ta,int(i),axis=0)};candidates.append((contact(damaged,j).get('covered_area_m2',0),damaged))
 part_losses=[dict(triangle_index=int(i),lost_coverage_m2=float(j['target_area_m2']-contact({**m,a:np.delete(ta,int(i),axis=0)},j).get('covered_area_m2',0)),rejected=not contact({**m,a:np.delete(ta,int(i),axis=0)},j)['passed']) for i in np.where(normals_a@(-n)>1-1e-6)[0]]
 if candidates:cases['part_contact_triangle_removed']=min(candidates,key=lambda v:v[0])[1]
 results={}
 for k,mm in cases.items():
  r=contact(mm,j);ok=not r['passed']
  if k=='partial_fixed_area_loss':ok &= 0<r.get('covered_area_m2',0)<j['target_area_m2']-j['area_budget_m2']
  results[k]=dict(rejected=bool(ok),measurement=r)
 contributions=[dict(role=role,**loss) for role,losses in [('support',support_losses),('part',part_losses)] for loss in losses if loss['lost_coverage_m2']>j['area_budget_m2']]
 return dict(kind=j['kind'],part=a,support=b,cases=results,contributing_triangle_removals=contributions,passed=bool(contributions) and all(r['rejected'] for r in contributions) and len(results)==7 and all(r['rejected'] for r in results.values()))
def ground(m):
 rows=[]
 for name in sorted(BASES):
  if name not in m:rows.append(dict(component=name,passed=False));continue
  f,h=c.face(m[name],-Z);area=sum(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2 for t in f)
  rows.append(dict(component=name,passed=bool(abs(h)<=T and abs(area-.18*.18)<=.72*T),bottom_z_m=-h,area_m2=float(area)))
 return dict(passed=all(r['passed'] for r in rows),feet=rows)
def inventory(m):return dict(passed=set(m)==EXPECTED,missing=sorted(EXPECTED-set(m)),extra=sorted(set(m)-EXPECTED))
def first_hit(m,origin,direction,max_distance):
 """Two-sided finite Moller-Trumbore on EVERY transformed assembly triangle."""
 o=np.array(origin,dtype=float);d=c.unit(np.array(direction,dtype=float));hits=[]
 for name,tri in m.items():
  e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];p=np.cross(d,e2);det=np.einsum('ij,ij->i',e1,p)
  valid=abs(det)>1e-12;inv=np.divide(1.,det,out=np.zeros_like(det),where=valid)
  s=o-tri[:,0];u=np.einsum('ij,ij->i',s,p)*inv;q=np.cross(s,e1);v=q@d*inv;t=np.einsum('ij,ij->i',e2,q)*inv
  valid &= (u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>1e-8)&(t<=max_distance+1e-9)
  for i in np.where(valid)[0]:hits.append((float(t[i]),name,int(i)))
 if not hits:return None
 distance,name,index=min(hits)
 return dict(component=name,triangle_index=index,distance_m=distance,point_m=(o+d*distance).tolist(),coincident_first_components=sorted({n for t,n,i in hits if abs(t-distance)<=1e-8}))
def ray_specs():
 specs=[]
 def add(kind,component,o,d,length,distance=None):
  specs.append(dict(kind=kind,expected_component=component,origin=list(o),direction=list(d),max_distance_m=length,expected_distance_m=distance))
 for wall,axis,loc,sign,along in [('front_door',1,-.325,-1,(-.30,0.,.30)),('back',1,.325,1,(-.30,0.,.30)),('left',0,-.45,-1,(-.20,0.,.20)),('right',0,.45,1,(-.20,0.,.20))]:
  for i in range(6):
   for v in along:
    o=np.zeros(3);o[axis]=loc+sign*.12;o[1-axis]=v;o[2]=(.695 if i==0 else 1.416 if i==5 else .71+(i-1)*.145+(.082+.145)/2)
    d=np.zeros(3);d[axis]=-sign
    add('slot',None,o,d,.24)
  for i in range(5):
   o=np.zeros(3);o[axis]=loc+sign*.12;o[2]=.71+i*.145+.041
   d=np.zeros(3);d[axis]=-sign
   # Midheight intersects the upper sloped face from the negative side and
   # the lower sloped face from the positive side. Independent line equation.
   cross=-.042+.084*((.041-.027)/.055) if sign<0 else -.042+.084*(.041/.055)
   dist=(loc+cross-o[axis])/d[axis]
   add('louver',wall+'_louver_%02d'%i,o,d,.24,float(dist))
 for x in (-.3,0.,.3):
  for y in (-.18,0.,.18):
   add('empty_cavity_floor','raised_floor',(x,y,1.40),(0,0,-1),.85,.79)
 for x in (-.45,0.,.45):
  for y in (-.32,0.,.32):
   z=1.55+(y+.37)*(.09/.74)+.08
   add('roof','single_slope_roof',(x,y,2.),(0,0,-1),.6,2.-z)
 return specs
RAY_SPECS=ray_specs()
def ray_measure(m,s):
 h=first_hit(m,s['origin'],s['direction'],s['max_distance_m'])
 if s['expected_component'] is None:ok=h is None
 else:ok=h is not None and h['component']==s['expected_component'] and h['coincident_first_components']==[s['expected_component']] and abs(h['distance_m']-s['expected_distance_m'])<=T
 return {**s,'first_hit':h,'passed':bool(ok)}
def rays(m):return [ray_measure(m,s) for s in RAY_SPECS]
def ray_controls(m):
 out=[]
 def check(label,mm,selected):
  samples=[ray_measure(mm,s) for s in selected]
  out.append(dict(kind=label,rejected=bool(samples and all(not r['passed'] for r in samples)),sample_count=len(samples),samples=samples))
 for k,s in enumerate(RAY_SPECS):
  if s['kind']!='slot':continue
  o=np.array(s['origin']);d=np.array(s['direction']);mid=o+d*.12
  a=c.unit(np.cross(d,Z));b=Z;r=.01
  blocker=np.array([[mid-a*r-b*r,mid+a*r-b*r,mid+a*r+b*r],[mid-a*r-b*r,mid+a*r+b*r,mid-a*r+b*r]])
  check('slot_blocker_%02d'%k,{**m,'synthetic_slot_blocker':blocker},[s])
 for component in sorted({s['expected_component'] for s in RAY_SPECS if s['expected_component']}):
  selected=[s for s in RAY_SPECS if s['expected_component']==component]
  check(component+'_removed',{k:t for k,t in m.items() if k!=component},selected)
  check(component+'_wrong_identity',{('wrong_component' if k==component else k):t for k,t in m.items()},selected)
  if component=='raised_floor':check('raised_false_floor_2mm',{**m,component:m[component]+Z*.002},selected)
 return out
def eroded_area(poly,radius):
 poly=c.hull(poly) if len(poly)>=3 else np.empty((0,2))
 if len(poly)<3:return 0.
 original=poly.copy()
 for a,b in zip(original,np.roll(original,-1,axis=0)):
  edge=b-a;length=np.linalg.norm(edge)
  if length<1e-14:continue
  out=[]
  for p,q in zip(poly,np.roll(poly,-1,axis=0)):
   dp=c.cross(edge,p-a)/length-radius;dq=c.cross(edge,q-a)/length-radius
   if dp>=0:out.append(p)
   if (dp<0<dq) or (dq<0<dp):out.append(p+(q-p)*dp/(dp-dq))
  poly=np.array(out)
  if len(poly)<3:return 0.
 return c.area(poly)
def coplanar(a,b):
 hits=[]
 for f in a:
  n=c.unit(np.cross(f[1]-f[0],f[2]-f[0]));ff=projected(f,n)
  for g in b:
   if np.any(np.minimum(f.max(0),g.max(0))-np.maximum(f.min(0),g.min(0)) < -T):continue
   ng=c.unit(np.cross(g[1]-g[0],g[2]-g[0]))
   if n@ng<1-1e-6 or np.max(abs((g-f[0])@n))>T:continue
   p=c.clip(ff,projected(g,n))
   if eroded_area(p,T/2)>1e-18:hits.append(float(c.area(p)))
 return hits
def audit(m):
 errors=[];inv=inventory(m)
 if not inv['passed']:errors.append('semantic inventory mismatch')
 shapes={};invalid={}
 for name,t in m.items():
  try:shapes[name]=c.shape(t)
  except Exception as e:invalid[name]=str(e)
 if invalid:errors.append('invalid/nonclosed/nonconvex meshes')
 nominal=[]
 for name,t in m.items():
  p=np.unique(t.reshape(-1,3),axis=0);q=np.unique(NOMINAL[name].reshape(-1,3),axis=0) if name in NOMINAL else np.empty((0,3))
  delta=float(max(np.min(np.linalg.norm(p[:,None,:]-q[None,:,:],axis=2),axis=1).max(),np.min(np.linalg.norm(q[:,None,:]-p[None,:,:],axis=2),axis=1).max())) if len(p) and len(q) else 1e9
  nominal.append(dict(component=name,passed=len(p)==len(q) and delta<=T,max_vertex_deviation_m=delta))
 if not all(r['passed'] for r in nominal):errors.append('independent nominal geometry mismatch')
 overlaps=[];coplanars=[];opposed=[];tested=0;broadphase=0;names=sorted(shapes)
 for i,a in enumerate(names):
  for b in names[i+1:]:
   tested+=1;pa,pb=shapes[a][0],shapes[b][0]
   if np.any(np.minimum(pa.max(0),pb.max(0))-np.maximum(pa.min(0),pb.min(0)) < -T):broadphase+=1;continue
   hit,depth=c.overlap(shapes[a],shapes[b])
   if hit:overlaps.append(dict(a=a,b=b,minimum_sat_depth_m=depth))
   cp=coplanar(m[a],m[b])
   if cp:coplanars.append(dict(a=a,b=b,overlap_areas_m2=cp))
   # Reverse B's winding solely for detecting opposed coplanar contact patches.
   oc=coplanar(m[a],m[b][:,[0,2,1]])
   if oc:opposed.append(dict(a=a,b=b,area_m2=float(sum(oc))))
 if overlaps:errors.append('positive convex-volume intersections')
 if coplanars:errors.append('same-facing exterior coplanar overlaps')
 contacts=[];controls=[]
 for j in JOBS:
  r=contact(m,j);contacts.append({**j,**r})
  if not r['passed']:errors.append('interface '+j['part']+' / '+j['support'])
  if j['part'] in m and j['support'] in m:
   nc=interface_controls(m,j);controls.append(nc)
   if not nc['passed']:errors.append('negative control '+j['part']+' / '+j['support'])
 expectedpairs={tuple(sorted((j['part'],j['support']))) for j in JOBS}
 actualpairs={(r['a'],r['b']) for r in opposed};unexpected=sorted(actualpairs-expectedpairs);missing=sorted(expectedpairs-actualpairs)
 if unexpected or missing:errors.append('opposed-contact graph mismatch')
 reached=set(BASES)&set(m);edges=[(j['part'],j['support']) for j,r in zip(JOBS,contacts) if r['passed']]
 while True:
  new=reached|{a for a,b in edges if b in reached}|{b for a,b in edges if a in reached}
  if new==reached:break
  reached=new
 disconnected=sorted(set(m)-reached)
 if disconnected:errors.append('parts without area-contact path to ground')
 g=ground(m);gc={}
 if not g['passed']:errors.append('absolute slab ground datum')
 for name in sorted(BASES&set(m)):
  for label,d in (('raised_2mm',.002),('buried_2mm',-.002)):gc[name+'_'+label]=not ground({**m,name:m[name]+Z*d})['passed']
 for label,d in (('whole_assembly_raised_2mm',.002),('whole_assembly_buried_2mm',-.002)):gc[label]=not ground({k:t+Z*d for k,t in m.items()})['passed']
 if len(gc)!=10 or not all(gc.values()):errors.append('ground controls')
 observers=[]
 for name in ('foot_LF','front_door_louver_00','roof_wedge_L','single_slope_roof'):
  t=m[name];sat=c.overlap(shapes[name],shapes[name])[0];cp=bool(coplanar(t,t));face=t[:1]
  observers.append(dict(kind='duplicate_and_partial_real_'+name,passed=bool(sat and cp and coplanar(t,face))))
 if not all(o['passed'] for o in observers):errors.append('observer controls')
 samples=rays(m);rc=ray_controls(m)
 if not all(r['passed'] for r in samples):errors.append('finite rays/blockers')
 if not rc or not all(r['rejected'] for r in rc):errors.append('first-impact identity/depth negative controls')
 points=np.concatenate(list(m.values())).reshape(-1,3)
 return dict(passed=not errors,errors=errors,inventory=inv,nominal_geometry=nominal,mesh_count=len(m),triangle_count=sum(len(t) for t in m.values()),world_bounds_m=dict(min=points.min(0).tolist(),max=points.max(0).tolist(),size=np.ptp(points,axis=0).tolist()),convex_count=len(shapes),invalid_shapes=invalid,distinct_component_pairs_reconciled=tested,aabb_separated_pairs=broadphase,positive_volume_intersections=overlaps,same_facing_exterior_coplanars=coplanars,opposed_contacts=opposed,contact_graph=dict(expected_pair_count=len(expectedpairs),actual_pair_count=len(actualpairs),missing=missing,unexpected=unexpected,ground_reachable_components=len(reached),disconnected=disconnected),interfaces=contacts,interface_negative_controls=controls,ground_datum=g,ground_negative_controls=gc,observer_controls=observers,finite_ray_samples=samples,first_impact_negative_controls=rc)

def recipe_hashes():
 paths=[ROOT/'ferramentas/louvered_weather_instrument_shelter'/n for n in ('build.py','exported_checks.py','geometry_complete.py','ownhelpers.py','ownership.json')]+[ROOT/p for p in ('ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/fuel_station/validate.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/ground_solar_panel_array/qa_convex_coverage.py','ferramentas/industrial_pipe_rack/geometry.py')]
 return {str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in paths}
def main():
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path,default=safe_file('shelter_a.glb'));parser.add_argument('--report',type=Path,default=safe_file('geometry-report.json'));args=parser.parse_args()
 path=args.model.resolve();report=args.report.resolve();assert path.parent==OUT.resolve() and report.parent==OUT.resolve() and path.suffix=='.glb' and report.suffix=='.json'
 h=sha(path);deps=recipe_hashes();result=audit(meshes(path))
 assert sha(path)==h and recipe_hashes()==deps
 result.update(sha256=h,model_sha256=h,model=str(path),recipe_hashes=deps,tolerance_m=T,convex_sat_tolerance_m=c.TOL,coplanar_tolerance_m=T,axes='Actual GLB world triangles rotated from glTF (x,y,z) to source (x,-z,y); source Z-up',limitations=['Independent nominal fixed interface polygons and areas; both terminal faces of all 20 inclined louvers, all feet/legs/underrails/floor/posts/sills/upper rails/wedges and inclined roof contacts audited.','All component pairs reconciled for proven-convex SAT and concordant exterior coplanarity; no family exemptions.','Finite whole-assembly rays: all six apertures (below, between and above five blades) on four walls at three width positions; 20 positive louver hits, nine floor/cavity and nine roof first impacts. Not exhaustive volumetric ventilation or weather performance.','Normal attributes, winding, closure and signed volume audited separately on reimport.','No structural, load, safety, historical, physics, collision, Godot, gameplay or aesthetic certification.'])
 report.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
 print(json.dumps(dict(passed=result['passed'],sha256=h,meshes=result['mesh_count'],triangles=result['triangle_count'],interfaces=len(JOBS),rays=len(result['finite_ray_samples']),errors=result['errors']),indent=2))
 return 0 if result['passed'] else 1
