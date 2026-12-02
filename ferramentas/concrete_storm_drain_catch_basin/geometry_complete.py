"""Indexed, world-transformed GLB audit; convex SAT, contact clipping and finite rays.
Source Z-up coordinates are recovered by the proper rotation (x,-z,y) from glTF.
No boxes substituted for actual exported triangles; no model writes.
"""
from pathlib import Path
import hashlib, importlib.util, json
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/concrete-storm-drain-catch-basin';T=2e-5
X,Y,Z=np.eye(3)

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
reader=load('drain_reader',ROOT/'ferramentas/rural_livestock_loading_ramp/geometry.py')
c=load('drain_convex',ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')
def guard():
 p=ROOT/'ferramentas/concrete_storm_drain_catch_basin/ownership.json';d=json.loads(p.read_text(encoding='utf8'))
 if d.get('id')!='concrete_storm_drain_catch_basin' or d.get('owner')!='fountain-follow-on-storm-drain':raise ValueError('Claim mismatch')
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
  add('wall_slab','wall_'+sx,'slab',Z,.15,1.2)
  add('ledge_wall','ledge_'+sx,'wall_'+sx,-sign*X,.9,.05)
  add('frame_ledge','frame_'+sx,'ledge_'+sx,Z,.10,.9)
  add('frame_wall','frame_'+sx,'wall_'+sx,-sign*X,.9,.06)
  for i in range(7):add('bar_side_wall','bar_%02d'%i,'wall_'+sx,-sign*X,.035,.04)
  for sy,ysign in [('B',-1),('F',1)]:
   add('ledge_perpendicular_wall','ledge_'+sx,'wall_'+sy,-ysign*Y,.1,.05)
   add('frame_perpendicular_wall','frame_'+sx,'wall_'+sy,-ysign*Y,.1,.06)
  for sy in ('B','F'):
   add('wall_corner','wall_'+sy,'wall_'+sx,-sign*X,.15,.68)
   add('ledge_corner','ledge_'+sy,'ledge_'+sx,-sign*X,.1,.05)
   add('frame_corner','frame_'+sy,'frame_'+sx,-sign*X,.1,.06)
  for i in range(7):add('bar_end','bar_%02d'%i,'frame_'+sx,Z,.1,.035)
 for sy,sign in [('B',-1),('F',1)]:
  add('wall_slab','wall_'+sy,'slab',Z,1.5,.15)
  add('ledge_wall','ledge_'+sy,'wall_'+sy,-sign*Y,1.3,.05)
  add('frame_ledge','frame_'+sy,'ledge_'+sy,Z,1.3,.1)
  add('frame_wall','frame_'+sy,'wall_'+sy,-sign*Y,1.3,.06)
 return j
JOBS=jobs();BASES={'slab'}
EXPECTED=BASES|{j[k] for j in JOBS for k in ('part','support')}
def contact(m,j):
 a,b=j['part'],j['support'];n=np.array(j['direction'])
 if a not in m or b not in m:return dict(passed=False,reason='part or support removed')
 try:u,uh=c.face(m[a],-n);v,vh=c.face(m[b],n)
 except ValueError as e:return dict(passed=False,reason=str(e))
 gap=-uh-vh;axis=np.eye(3)[np.argmin(abs(n))];x=c.unit(np.cross(n,axis));y=np.cross(n,x)
 project=lambda t:np.stack((t@x,t@y),axis=-1)
 covered=sum(c.area(c.clip(f,g)) for f in project(u) for g in project(v))
 target,budget=j['target_area_m2'],j['area_budget_m2']
 return dict(passed=bool(abs(gap)<=T and abs(covered-target)<=budget),signed_gap_m=float(gap),covered_area_m2=float(covered),target_area_m2=target,residue_m2=max(0.,target-covered),area_budget_m2=budget)
def interface_controls(m,j):
 a,b=j['part'],j['support'];n=np.array(j['direction']);ta,tb=m[a],m[b]
 tan=c.unit(np.cross(n,np.eye(3)[np.argmin(abs(n))]));span=float(np.ptp(ta.reshape(-1,3)@tan)+np.ptp(tb.reshape(-1,3)@tan)+1)
 # Affine in-plane contraction of BOTH real triangle sets preserves their planes,
 # and quarters their overlap, while the independent nominal target stays fixed.
 shrink=lambda t:t-.5*(t-np.einsum('...i,i->...',t,n)[...,None]*n)
 cases={'removed_support':{k:t for k,t in m.items() if k!=b},'separated_2mm':{**m,a:ta+n*.002},'buried_2mm':{**m,a:ta-n*.002},'lateral_contact_loss':{**m,a:ta+tan*span},'partial_fixed_area_loss':{**m,a:shrink(ta),b:shrink(tb)}}
 # Delete one support contact triangle selected by measured lost coverage.
 normals=np.cross(tb[:,1]-tb[:,0],tb[:,2]-tb[:,0]);normals/=np.linalg.norm(normals,axis=1)[:,None]
 candidates=[]
 for i in np.where(normals@n>1-1e-6)[0]:
  damaged={**m,b:np.delete(tb,int(i),axis=0)};candidates.append((contact(damaged,j).get('covered_area_m2',0),damaged))
 if candidates:cases['support_contact_triangle_removed']=min(candidates,key=lambda v:v[0])[1]
 normals_a=np.cross(ta[:,1]-ta[:,0],ta[:,2]-ta[:,0]);normals_a/=np.linalg.norm(normals_a,axis=1)[:,None]
 candidates=[]
 for i in np.where(normals_a@(-n)>1-1e-6)[0]:
  damaged={**m,a:np.delete(ta,int(i),axis=0)};candidates.append((contact(damaged,j).get('covered_area_m2',0),damaged))
 if candidates:cases['part_contact_triangle_removed']=min(candidates,key=lambda v:v[0])[1]
 results={}
 for k,mm in cases.items():
  r=contact(mm,j);ok=not r['passed']
  if k=='partial_fixed_area_loss':ok &= 0<r.get('covered_area_m2',0)<j['target_area_m2']-j['area_budget_m2']
  results[k]=dict(rejected=bool(ok),measurement=r)
 return dict(kind=j['kind'],part=a,support=b,cases=results,passed=len(results)==7 and all(r['rejected'] for r in results.values()))
def ground(m):
 if 'slab' not in m:return dict(passed=False)
 f,h=c.face(m['slab'],-Z);area=sum(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2 for t in f)
 return dict(passed=bool(abs(h)<=T and abs(area-1.8*1.2)<2*(1.8+1.2)*T),bottom_z_m=-h,area_m2=float(area))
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
 def add(kind,component,x,y,z,expected_z,direction):
  specs.append(dict(kind=kind,expected_component=component,origin=[x,y,z],direction=direction.tolist(),max_distance_m=1.1 if direction[2]<0 else .6,expected_first_z_m=expected_z,expected_distance_m=abs(z-expected_z)))
 for i in range(6):
  for x in (-.55,-.275,0.,.275,.55):add('gap','slab',x,-.25+i*.1,1.,.12,-Z)
 for i in range(7):
  for x in (-.70,0.,.70):add('bar','bar_%02d'%i,x,-.30+i*.1,1.,.8,-Z)
 for tag,sign in (('L',-1),('R',1)):
  for y in (-.25,.25):
   add('frame','frame_'+tag,sign*.7,y,1.,.76,-Z)
   add('ledge_underside','ledge_'+tag,sign*.7,y,.4,.65,Z)
 for tag,sign in (('B',-1),('F',1)):
  for x in (-.3,.3):
   add('frame','frame_'+tag,x,sign*.4,1.,.76,-Z)
   add('ledge_underside','ledge_'+tag,x,sign*.4,.4,.65,Z)
 return specs
def ray_measure(m,s):
 h=first_hit(m,s['origin'],s['direction'],s['max_distance_m'])
 ok=h is not None and h['component']==s['expected_component'] and h['coincident_first_components']==[s['expected_component']] and abs(h['distance_m']-s['expected_distance_m'])<=T and abs(h['point_m'][2]-s['expected_first_z_m'])<=T
 return {**s,'first_hit':h,'passed':bool(ok)}
def rays(m):return [ray_measure(m,s) for s in ray_specs()]
def ray_controls(m):
 specs=ray_specs();gaps=[s for s in specs if s['kind']=='gap'];out=[]
 def check(label,mm,selected):
  samples=[ray_measure(mm,s) for s in selected]
  out.append(dict(kind=label,rejected=bool(samples and all(not r['passed'] for r in samples)),sample_count=len(samples),samples=samples))
 roof=np.array([[[-.6,-.29,.75],[.6,-.29,.75],[.6,.29,.75]],[[-.6,-.29,.75],[.6,.29,.75],[-.6,.29,.75]]])
 check('whole_assembly_roof_closure_z075',{**m,'synthetic_roof_closure':roof},gaps)
 check('raised_false_bottom_z032',{**m,'slab':m['slab']+Z*.2},gaps)
 check('floor_removed',{k:t for k,t in m.items() if k!='slab'},gaps)
 check('wrong_first_component_identity',{('not_slab' if k=='slab' else k):t for k,t in m.items()},gaps)
 for kind in ('bar','frame','ledge_underside'):
  names=sorted({s['expected_component'] for s in specs if s['kind']==kind})
  for name in names:
   selected=[s for s in specs if s['kind']==kind and s['expected_component']==name]
   check(name+'_removed',{k:t for k,t in m.items() if k!=name},selected)
   check(name+'_depth_shift_2mm',{**m,name:m[name]+Z*.002},selected)
 return out
def audit(m):
 errors=[];inv=inventory(m)
 if not inv['passed']:errors.append('semantic inventory mismatch')
 shapes={};invalid={}
 for name,t in m.items():
  try:shapes[name]=c.shape(t)
  except Exception as e:invalid[name]=str(e)
 if invalid:errors.append('invalid/nonclosed/nonconvex meshes')
 overlaps=[];coplanars=[];opposed=[];tested=0;broadphase=0;names=sorted(shapes)
 for i,a in enumerate(names):
  for b in names[i+1:]:
   tested+=1;pa,pb=shapes[a][0],shapes[b][0]
   if np.any(np.minimum(pa.max(0),pb.max(0))-np.maximum(pa.min(0),pb.min(0)) < -T):broadphase+=1;continue
   hit,depth=c.overlap(shapes[a],shapes[b])
   if hit:overlaps.append(dict(a=a,b=b,minimum_sat_depth_m=depth))
   cp=c.coplanar(m[a],m[b])
   if cp:coplanars.append(dict(a=a,b=b,overlap_areas_m2=cp))
   # Reverse B's winding solely for detecting opposed coplanar contact patches.
   oc=c.coplanar(m[a],m[b][:,[0,2,1]])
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
 if len(gc)!=4 or not all(gc.values()):errors.append('ground controls')
 observers=[]
 t=m['slab'];sat=c.overlap(shapes['slab'],shapes['slab'])[0];cp=bool(c.coplanar(t,t));face,_=c.face(t,Z)
 observers.append(dict(kind='duplicate_real_box',passed=bool(sat and cp and c.coplanar(t,face[:1]))))
 if not all(o['passed'] for o in observers):errors.append('observer controls')
 samples=rays(m);rc=ray_controls(m)
 if not all(r['passed'] for r in samples):errors.append('finite rays/blockers')
 if not rc or not all(r['rejected'] for r in rc):errors.append('first-impact identity/depth negative controls')
 points=np.concatenate(list(m.values())).reshape(-1,3)
 return dict(passed=not errors,errors=errors,inventory=inv,mesh_count=len(m),triangle_count=sum(len(t) for t in m.values()),world_bounds_m=dict(min=points.min(0).tolist(),max=points.max(0).tolist(),size=np.ptp(points,axis=0).tolist()),convex_count=len(shapes),invalid_shapes=invalid,distinct_component_pairs_reconciled=tested,aabb_separated_pairs=broadphase,positive_volume_intersections=overlaps,same_facing_exterior_coplanars=coplanars,opposed_contacts=opposed,contact_graph=dict(expected_pair_count=len(expectedpairs),actual_pair_count=len(actualpairs),missing=missing,unexpected=unexpected,ground_reachable_components=len(reached),disconnected=disconnected),interfaces=contacts,interface_negative_controls=controls,ground_datum=g,ground_negative_controls=gc,observer_controls=observers,finite_ray_samples=samples,first_impact_negative_controls=rc)

def recipe_hashes():
 paths=[ROOT/'ferramentas/concrete_storm_drain_catch_basin'/n for n in ('build.py','exported_checks.py','geometry_complete.py','ownership.json')]+[ROOT/p for p in ('ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/fuel_station/validate.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/ground_solar_panel_array/qa_convex_coverage.py','ferramentas/industrial_pipe_rack/geometry.py')]
 return {str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in paths}
def main():
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path,default=safe_file('drain_a.glb'));parser.add_argument('--report',type=Path,default=safe_file('geometry-report.json'));args=parser.parse_args()
 path=args.model.resolve();report=args.report.resolve();assert path.parent==OUT.resolve() and report.parent==OUT.resolve() and path.suffix=='.glb' and report.suffix=='.json'
 h=sha(path);deps=recipe_hashes();result=audit(meshes(path))
 assert sha(path)==h and recipe_hashes()==deps
 result.update(sha256=h,model_sha256=h,model=str(path),recipe_hashes=deps,tolerance_m=T,convex_sat_tolerance_m=c.TOL,coplanar_tolerance_m=c.TOL,axes='Actual GLB world triangles rotated from glTF (x,y,z) to source (x,-z,y); source Z-up',limitations=['Independent nominal rectangular interface areas; actual opposed face triangles clipped for slab, walls, ledges, frames and both ends of every bar.','All component pairs reconciled for proven-convex SAT and concordant exterior coplanarity; no family exemptions.','Finite whole-assembly first impacts at 30 gap, 21 bar, 8 frame and 8 ledge-underside samples; nominal identity and height fixed independently. Not exhaustive clearance or hydraulic function.','Normal attributes, winding, closure and signed volume audited separately on reimport.','No structural, load, safety, historical, physics, collision, Godot, gameplay or aesthetic certification.'])
 report.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
 print(json.dumps(dict(passed=result['passed'],sha256=h,meshes=result['mesh_count'],triangles=result['triangle_count'],interfaces=len(JOBS),rays=len(result['finite_ray_samples']),errors=result['errors']),indent=2))
 return 0 if result['passed'] else 1