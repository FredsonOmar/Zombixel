"""Indexed, world-transformed GLB audit; convex SAT, contact clipping and finite rays.
Source Z-up coordinates are recovered by the proper rotation (x,-z,y) from glTF.
No boxes substituted for actual exported triangles; no model writes.
"""
from pathlib import Path
import hashlib, importlib.util, json
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/rural-slatted-granary';T=2e-5
X,Y,Z=np.eye(3);SLOPE=.5/1.12

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
reader=load('granary_reader',ROOT/'ferramentas/rural_livestock_loading_ramp/geometry.py')
c=load('granary_convex',ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')
def guard():
 p=ROOT/'ferramentas/rural_slatted_granary/ownership.json';d=json.loads(p.read_text(encoding='utf8'))
 if d.get('id')!='rural_slatted_granary' or d.get('owner')!='fountain-follow-on-slatted-granary':raise ValueError('Claim mismatch')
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
 for sx in ('L','R'):
  for sy in ('B','F'):
   tag=sx+'_'+sy
   add('pier_base','pier_'+tag,'base_'+tag,Z,.2,.2)
   add('beam_pier','beam_'+sy,'pier_'+tag,Z,.2,.2)
   add('post_floor','post_'+tag,'floor',Z,.2,.2)
   add('eave_post','eave_'+sy,'post_'+tag,Z,.2,.2)
 for sy in ('B','F'):
  add('floor_beam','floor','beam_'+sy,Z,2.9,.2)
  add('wedge_eave','eave_wedge_'+sy,'eave_'+sy,Z,2.9,.2)
  s=-1 if sy=='B' else 1;n=np.array([0,s*SLOPE,1.]);incline=np.sqrt(1+SLOPE**2)
  add('roof_eave_incline','roof_'+sy,'eave_wedge_'+sy,n,2.9,.2*incline)
  add('roof_ridge_incline','roof_'+sy,'ridge_beam',n,2.9,.08*incline)
  for i in range(17):
   if sy=='F' and abs(-1.18+i*2.36/16)<.46:continue
   slat='wall_slat_'+sy+'_%02d'%i
   add('wall_slat_floor',slat,'floor',Z,.09,.06)
   add('wall_slat_eave',slat,'eave_'+sy,-Z,.09,.06)
 for sx in ('L','R'):
  for sy,s in (('B',-1),('F',1)):add('side_rail_eave','side_rail_'+sx,'eave_'+sy,-s*Y,.2,.12)
  add('ridge_post_rail','ridge_post_'+sx,'side_rail_'+sx,Z,.16,.16)
  add('ridge_beam_post','ridge_beam','ridge_post_'+sx,Z,.16,.16)
  for i in range(11):
   slat='side_slat_'+sx+'_%02d'%i
   add('side_slat_floor',slat,'floor',Z,.06,.09)
   add('side_slat_rail',slat,'side_rail_'+sx,-Z,.06,.09)
  add('door_jamb_floor','door_jamb_'+sx,'floor',Z,.12,.11)
  add('door_jamb_eave','door_jamb_'+sx,'eave_F',-Z,.12,.11)
  add('door_header_jamb','door_header','door_jamb_'+sx,X if sx=='L' else -X,.06,.28)
  for i in range(2):add('door_rail_jamb','door_rail_'+str(i),'door_jamb_'+sx,X if sx=='L' else -X,.05,.10)
 add('door_lower_rail_floor','door_rail_0','floor',Z,.84,.05)
 add('door_header_eave','door_header','eave_F',-Z,.84,.06)
 for i in range(7):
  slat='door_slat_%02d'%i
  add('door_slat_floor',slat,'floor',Z,.09,.06)
  add('door_slat_header',slat,'door_header',-Z,.09,.06)
  for k in range(2):add('door_slat_rail',slat,'door_rail_'+str(k),Y,.09,.10)
 add('roof_ridge_seam','roof_F','roof_B',Y,3.2,.08)
 return j
JOBS=jobs();BASES={'base_'+x+'_'+y for x in ('L','R') for y in ('B','F')}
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
 results={}
 for k,mm in cases.items():
  r=contact(mm,j);ok=not r['passed']
  if k=='partial_fixed_area_loss':ok &= 0<r.get('covered_area_m2',0)<j['target_area_m2']-j['area_budget_m2']
  results[k]=dict(rejected=bool(ok),measurement=r)
 return dict(kind=j['kind'],part=a,support=b,cases=results,passed=len(results)==6 and all(r['rejected'] for r in results.values()))
def ground(m):
 rows=[]
 for name in sorted(BASES):
  if name not in m:return dict(passed=False,reason='missing '+name)
  try:
   f,h=c.face(m[name],-Z);area=sum(np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))/2 for t in f)
   rows.append(dict(part=name,bottom_z_m=-h,area_m2=float(area),passed=bool(abs(h)<=T and abs(area-.36*.36)<=4*.36*T)))
  except ValueError as e:rows.append(dict(part=name,passed=False,reason=str(e)))
 return dict(passed=len(rows)==4 and all(r['passed'] for r in rows),feet=rows)
def inventory(m):return dict(passed=set(m)==EXPECTED,missing=sorted(EXPECTED-set(m)),extra=sorted(set(m)-EXPECTED))
def rays(m):
 all_tri=np.concatenate(list(m.values()));out=[];samples=[]
 # Independent nominal windows, short segments crossing an individual exterior wall
 # but tested against the entire assembly, not slat fixtures or filled AABBs.
 for sy,s in (('B',-1),('F',1)):
  indices=list(range(16)) if sy=='B' else [0,1,2,3,12,13,14,15]
  for i in indices:
   x=-1.18+(i+.5)*2.36/16
   for z in (1.1,1.9):samples.append(('wall_gap_'+sy,np.array([x,s*1.08,z]),-s*Y,.30,False))
 for sx,s in (('L',-1),('R',1)):
  for i in range(10):
   y=-.70+(i+.5)*.14
   for z in (1.1,1.9):samples.append(('side_gap_'+sx,np.array([s*1.55,y,z]),-s*X,.30,False))
 for i in range(6):samples.append(('door_gap',np.array([-.36+(i+.5)*.12,1.08,1.5]),-Y,.3,False))
 for x in (-.7,0,.7):
  for y in (-.4,.4):samples.append(('underfloor_open',np.array([x,y,.45]),-Z,.3,False))
 for sy,s in (('B',-1),('F',1)):
  for x in (-1.,0.,1.):samples.append(('positive_roof_'+sy,np.array([x,s*.55,3.5]),-Z,.7,True))
 for i in range(7):samples.append(('positive_door',np.array([-.36+i*.12,1.08,1.5]),-Y,.30,True))
 for kind,o,n,length,positive in samples:
  hits=c.ray_hits(all_tri,o,n,length);row=dict(kind=kind,origin_m=o.tolist(),direction=n.tolist(),length_m=length,assembly_hits=hits)
  if positive:ok=hits>0
  else:
   axis=c.unit(np.cross(n,np.eye(3)[np.argmin(abs(n))]));other=np.cross(n,axis);mid=o+n*length/2;r=.005
   blocker=np.array([[mid+axis*r+other*r,mid-axis*r+other*r,mid-other*r]])
   detected=c.ray_hits(np.concatenate((all_tri,blocker)),o,n,length)>0;row['synthetic_blocker_detected']=detected;ok=hits==0 and detected
  row['passed']=bool(ok);out.append(row)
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
 if not g['passed']:errors.append('absolute four-foot datum')
 for name in sorted(BASES&set(m)):
  for label,d in (('raised_2mm',.002),('buried_2mm',-.002)):gc[name+'_'+label]=not ground({**m,name:m[name]+Z*d})['passed']
 for label,d in (('whole_assembly_raised_2mm',.002),('whole_assembly_buried_2mm',-.002)):gc[label]=not ground({k:t+Z*d for k,t in m.items()})['passed']
 if len(gc)!=10 or not all(gc.values()):errors.append('ground controls')
 observers=[]
 for name in ('base_L_B','eave_wedge_F','ridge_beam'):
  if name in shapes:
   t=m[name];sat=c.overlap(shapes[name],shapes[name])[0];cp=bool(c.coplanar(t,t));sep=not c.overlap(shapes[name],c.shape(t+X*10))[0]
   observers.append(dict(kind='duplicate_convex',part=name,sat_detected=sat,coplanar_detected=cp,separated_rejected=sep,passed=bool(sat and cp and sep)))
 if 'floor' in m:
  t=m['floor'];f,_=c.face(t,Z);duplicate=bool(c.coplanar(t,f[:1]));partial=bool(c.coplanar(t,t+X*.25))
  observers.append(dict(kind='duplicate_partial_face',passed=bool(duplicate and partial),duplicate_detected=duplicate,partial_detected=partial))
 for name in ('roof_B','roof_F','side_rail_L','side_rail_R','ridge_post_L','ridge_post_R'):
  damaged={k:t for k,t in m.items() if k!=name};targets=[j for j in JOBS if name in (j['part'],j['support'])]
  rejected=not inventory(damaged)['passed'] and all(not contact(damaged,j)['passed'] for j in targets)
  observers.append(dict(kind='component_removed',part=name,dependent_interfaces=len(targets),passed=bool(rejected)))
 if 'roof_F' in m:
  t=m['roof_F'];removed=np.delete(t,0,axis=0)
  try:c.shape(removed);broken=False
  except ValueError:broken=True
  observers.append(dict(kind='broken_roof_rim',passed=broken))
 if len(observers)!=11 or not all(o['passed'] for o in observers):errors.append('observer controls')
 samples=rays(m)
 if not all(r['passed'] for r in samples):errors.append('finite rays/blockers')
 points=np.concatenate(list(m.values())).reshape(-1,3)
 return dict(passed=not errors,errors=errors,inventory=inv,mesh_count=len(m),triangle_count=sum(len(t) for t in m.values()),world_bounds_m=dict(min=points.min(0).tolist(),max=points.max(0).tolist(),size=np.ptp(points,axis=0).tolist()),convex_count=len(shapes),invalid_shapes=invalid,distinct_component_pairs_reconciled=tested,aabb_separated_pairs=broadphase,positive_volume_intersections=overlaps,same_facing_exterior_coplanars=coplanars,opposed_contacts=opposed,contact_graph=dict(expected_pair_count=len(expectedpairs),actual_pair_count=len(actualpairs),missing=missing,unexpected=unexpected,ground_reachable_components=len(reached),disconnected=disconnected),interfaces=contacts,interface_negative_controls=controls,ground_datum=g,ground_negative_controls=gc,observer_controls=observers,finite_ray_samples=samples)

def recipe_hashes():
 paths=[ROOT/'ferramentas/rural_slatted_granary'/n for n in ('build.py','exported_checks.py','geometry_complete.py','ownership.json')]+[ROOT/p for p in ('ferramentas/rural_livestock_loading_ramp/geometry.py','ferramentas/fuel_station/validate.py','ferramentas/neighborhood_garage_row/audit_export.py','ferramentas/ground_solar_panel_array/qa_convex_coverage.py','ferramentas/industrial_pipe_rack/geometry.py')]
 return {str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in paths}
def main():
 path=safe_file('granary_a.glb');h=sha(path);deps=recipe_hashes();result=audit(meshes(path))
 assert sha(path)==h and recipe_hashes()==deps
 result.update(sha256=h,model_sha256=h,model=str(path),recipe_hashes=deps,tolerance_m=T,convex_sat_tolerance_m=c.TOL,coplanar_tolerance_m=c.TOL,axes='Actual GLB world triangles rotated from glTF (x,y,z) to source (x,-z,y); source Z-up',limitations=['Independent nominal interface areas; opposed face triangles clipped, including actual inclined roof planes.','All component pairs reconciled for proven-convex SAT and concordant exterior coplanarity; no family exemptions.','Finite short rays are sampled windows, not exhaustive cavity/clearance, weatherproofing or ventilation certification.','Normal attributes, winding, closure and signed volume audited separately on reimport.','No structural, load, safety, historical, physics, collision, Godot, gameplay or aesthetic certification.'])
 safe_file('geometry-report.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
 print(json.dumps(dict(passed=result['passed'],sha256=h,meshes=result['mesh_count'],triangles=result['triangle_count'],interfaces=len(JOBS),rays=len(result['finite_ray_samples']),errors=result['errors']),indent=2))
 return 0 if result['passed'] else 1
