"""Indexed, world-transformed GLB audit; convex SAT, contact clipping and finite rays.
Source Z-up coordinates are recovered by the proper rotation (x,-z,y) from glTF.
No boxes substituted for actual exported triangles; no model writes.
"""
from pathlib import Path
import hashlib, importlib.util, json
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/elevated-irrigation-flume';T=2e-5
X,Y,Z=np.eye(3)

def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
reader=load('shelter_reader',ROOT/'ferramentas/rural_livestock_loading_ramp/geometry.py')
c=load('shelter_convex',ROOT/'ferramentas/ground_solar_panel_array/qa_convex_coverage.py')
def guard():
 p=ROOT/'ferramentas/elevated_irrigation_flume/ownership.json';d=json.loads(p.read_text(encoding='utf8'))
 if d.get('id')!='elevated_irrigation_flume' or d.get('owner')!='fountain-follow-on-irrigation-flume':raise ValueError('Claim mismatch')
 if OUT.is_symlink() or OUT.resolve().parent!=(ROOT/'output').resolve():raise ValueError('Unsafe staging')
 return p
def safe_file(name):
 guard();p=OUT/name
 if p.is_symlink() or p.resolve().parent!=OUT.resolve():raise ValueError('Unsafe staging file')
 return p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def meshes(path):return {n:t[:,:,[0,2,1]]*np.array([1,-1,1]) for n,t in reader.load_triangles(path).items()}
from ownhelpers import nominal_meshes
NOMINAL=nominal_meshes();EXPECTED=set(NOMINAL);BASES={f'foundation_{i}' for i in range(3)}
def projected(t,n):
 axis=np.eye(3)[np.argmin(abs(n))];x=c.unit(np.cross(n,axis));y=np.cross(n,x)
 return np.stack((t@x,t@y),axis=-1)

def jobs():
 # Independently prescribed nominal source solids, never candidate-derived targets.
 rows=[];names=sorted(NOMINAL)
 for i,a in enumerate(names):
  for b in names[i+1:]:
   for n in (X,-X,Y,-Y,Z,-Z):
    try:u,uh=c.face(NOMINAL[a],-n);v,vh=c.face(NOMINAL[b],n)
    except ValueError:continue
    if abs(-uh-vh)>1e-10:continue
    patches=[c.clip(f,g) for f in projected(u,n) for g in projected(v,n)]
    patches=[p for p in patches if c.area(p)>1e-12];area=sum(c.area(p) for p in patches)
    if area<1e-8:continue
    perimeter=sum(sum(np.linalg.norm(x-y) for x,y in zip(p,np.roll(p,-1,axis=0))) for p in patches)
    rows.append(dict(kind='mandatory_nominal_mating_patch',part=a,support=b,direction=n.tolist(),target_area_m2=area,area_budget_m2=perimeter*T,nominal_patch_polygons_2d=[p.tolist() for p in patches],nominal_plane_m=-uh))
 return rows
JOBS=jobs()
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
  rows.append(dict(component=name,passed=bool(abs(h)<=T and abs(area-.825)<=4.1*T),bottom_z_m=-h,area_m2=float(area)))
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
 def add(kind,component,o,d,length,distance):specs.append(dict(kind=kind,expected_component=component,origin=list(o),direction=list(d),max_distance_m=length,expected_distance_m=distance))
 for x in (-2.4,-1.9,-.95,0.,.95,1.9,2.4):
  for y in (-.4,0.,.4):add('open_top_first_floor','channel_floor',(x,y,2.5),(0,0,-1),3.,.8)
 for sign in (-1,1):
  for y in (-.4,0.,.4):
   for z in (1.8,2.,2.15):add('open_longitudinal_end',None,(sign*2.7,y,z),(-sign,0,0),5.4,None)
 for x in (-.95,.95):
  for y in (-.3,0.,.3):add('understructure_open',None,(x,y,1.4),(0,0,-1),1.35,None)
  for z in (.5,1.1):add('understructure_open',None,(x,-.8,z),(0,1,0),1.6,None)
 for x in (-1.9,0.,1.9):
  for y in (-.57,.57):add('wall_top','wall_left' if y<0 else 'wall_right',(x,y,2.5),(0,0,-1),1.,.3)
  add('crosshead_underside',f'crosshead_{(-1.9,0.,1.9).index(x)}',(x,0.,1.1),(0,0,1),.5,.18)
 for x in (-.95,.95):add('floor_underside','channel_floor',(x,0.,1.4),(0,0,1),.5,.1)
 return specs
RAY_SPECS=ray_specs()
def ray_measure(m,s):
 h=first_hit(m,s['origin'],s['direction'],s['max_distance_m'])
 if s['expected_component'] is None:ok=h is None
 else:ok=h is not None and h['component']==s['expected_component'] and h['coincident_first_components']==[s['expected_component']] and abs(h['distance_m']-s['expected_distance_m'])<=T
 return {**s,'first_hit':h,'passed':bool(ok)}
def rays(m):return [ray_measure(m,s) for s in RAY_SPECS]
def ray_controls(m):
 from ownhelpers import box_triangles
 out=[]
 def check(label,mm,selected):
  samples=[ray_measure(mm,s) for s in selected];out.append(dict(kind=label,rejected=bool(samples and all(not r['passed'] for r in samples)),sample_count=len(samples),samples=samples))
 for component in sorted({s['expected_component'] for s in RAY_SPECS if s['expected_component'] is not None}):
  selected=[s for s in RAY_SPECS if s['expected_component']==component]
  check(component+'_removed',{k:t for k,t in m.items() if k!=component},selected)
  check(component+'_wrong_identity',{('wrong_component' if k==component else k):t for k,t in m.items()},selected)
 check('wrong_floor_depth_2mm',{**m,'channel_floor':m['channel_floor']-Z*.002},[s for s in RAY_SPECS if s['kind']=='open_top_first_floor'])
 check('synthetic_top_lid',{**m,'invalid_lid':box_triangles((-2.5,2.5,-.49,.49,2.19,2.2))},[s for s in RAY_SPECS if s['kind']=='open_top_first_floor'])
 for sign in (-1,1):
  bounds=tuple(sorted((sign*2.49,sign*2.5)))+(-.49,.49,1.7,2.2)
  check('synthetic_sealed_end_'+str(sign),{**m,'invalid_end':box_triangles(bounds)},[s for s in RAY_SPECS if s['kind']=='open_longitudinal_end'])
 check('synthetic_understructure_fill',{**m,'invalid_solid':box_triangles((-1.4,1.4,-.7,.7,.1,1.3))},[s for s in RAY_SPECS if s['kind']=='understructure_open'])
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
def box_proof(t,nominal):
 p=np.unique(t.reshape(-1,3),axis=0);q=np.unique(nominal.reshape(-1,3),axis=0)
 delta=float(max(np.min(np.linalg.norm(p[:,None,:]-q[None,:,:],axis=2),axis=1).max(),np.min(np.linalg.norm(q[:,None,:]-p[None,:,:],axis=2),axis=1).max())) if len(p) and len(q) else 1e9
 try:closed=c.shape(t);shell=True
 except Exception:shell=False
 bounds=np.array([q.min(0),q.max(0)]);normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);length=np.linalg.norm(normals,axis=1)
 planar=bool(np.all(length>1e-12))
 if planar:
  normals=normals/length[:,None]
  planar=bool(np.all(np.max(abs(normals),axis=1)>1-1e-8))
  for tri,n in zip(t,normals):
   axis=int(np.argmax(abs(n)));side=1 if n[axis]>0 else 0
   planar &= bool(np.max(abs(tri[:,axis]-bounds[side,axis]))<=T)
 return dict(passed=bool(len(t)==12 and len(p)==8 and len(q)==8 and delta<=T and shell and planar),max_vertex_deviation_m=delta,actual_unique_corners=len(p),triangles=len(t),closed_convex_shell=shell,nominal_axis_faces=planar)
def interval_overlap(a,b):
 pa=a.reshape(-1,3);pb=b.reshape(-1,3);widths=np.minimum(pa.max(0),pb.max(0))-np.maximum(pa.min(0),pb.min(0))
 return bool(np.all(widths>T)),widths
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
  nominal.append(dict(component=name,**box_proof(t,NOMINAL[name]))) if name in NOMINAL else nominal.append(dict(component=name,passed=False,max_vertex_deviation_m=1e9))
 if not all(r['passed'] for r in nominal):errors.append('independent nominal geometry mismatch')
 overlaps=[];coplanars=[];opposed=[];tested=0;broadphase=0;names=sorted(shapes)
 for i,a in enumerate(names):
  for b in names[i+1:]:
   tested+=1;pa,pb=shapes[a][0],shapes[b][0]
   if np.any(np.minimum(pa.max(0),pb.max(0))-np.maximum(pa.min(0),pb.min(0)) < -T):broadphase+=1;continue
   hit,widths=interval_overlap(m[a],m[b]);depth=float(widths.min())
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
 if len(gc)!=8 or not all(gc.values()):errors.append('ground controls')
 observers=[]
 for name in ('foundation_0','channel_floor','wall_left'):
  t=m[name];sat=interval_overlap(t,t)[0];cp=bool(coplanar(t,t));face=t[:1]
  observers.append(dict(kind='duplicate_and_partial_real_'+name,passed=bool(sat and cp and coplanar(t,face))))
 if not all(o['passed'] for o in observers):errors.append('observer controls')
 damaged=m['channel_floor'].copy();damaged[0,0,0]+=.002
 observers.append(dict(kind='wrong_actual_box_vertex_dimension_2mm',passed=not box_proof(damaged,NOMINAL['channel_floor'])['passed']))
 samples=rays(m);rc=ray_controls(m)
 if not all(r['passed'] for r in samples):errors.append('finite rays/blockers')
 if not rc or not all(r['rejected'] for r in rc):errors.append('first-impact identity/depth negative controls')
 points=np.concatenate(list(m.values())).reshape(-1,3)
 return dict(passed=not errors,errors=errors,inventory=inv,nominal_geometry=nominal,mesh_count=len(m),triangle_count=sum(len(t) for t in m.values()),world_bounds_m=dict(min=points.min(0).tolist(),max=points.max(0).tolist(),size=np.ptp(points,axis=0).tolist()),convex_count=len(shapes),invalid_shapes=invalid,distinct_component_pairs_reconciled=tested,aabb_separated_pairs=broadphase,positive_volume_intersections=overlaps,same_facing_exterior_coplanars=coplanars,opposed_contacts=opposed,contact_graph=dict(expected_pair_count=len(expectedpairs),actual_pair_count=len(actualpairs),missing=missing,unexpected=unexpected,ground_reachable_components=len(reached),disconnected=disconnected),interfaces=contacts,interface_negative_controls=controls,ground_datum=g,ground_negative_controls=gc,observer_controls=observers,finite_ray_samples=samples,first_impact_negative_controls=rc)

def recipe_hashes():
 from ownhelpers import SOURCE,LOCAL,HELPERS
 paths=[SOURCE/n for n in ('build.py','exported_checks.py','geometry_complete.py','ownhelpers.py','ownership.json')]+[ROOT/p for p in HELPERS]
 return {str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in paths}
def main():
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--model',type=Path,default=safe_file('flume_a.glb'));parser.add_argument('--report',type=Path,default=safe_file('geometry-report.json'));args=parser.parse_args()
 path=args.model.resolve();report=args.report.resolve();assert path.parent==OUT.resolve() and report.parent==OUT.resolve() and path.suffix=='.glb' and report.suffix=='.json'
 h=sha(path);deps=recipe_hashes();result=audit(meshes(path));assert sha(path)==h and recipe_hashes()==deps
 result.update(sha256=h,model_sha256=h,model=str(path),recipe_hashes=deps,tolerance_m=T,convex_sat_tolerance_m=c.TOL,axes='Actual world GLB triangles, proper rotation to source Z-up metres',limitations=['Original artistic dry elevated irrigation flume, 5 x 1.5 x 2.2 m, not an engineering design.', 'Three transverse grounded foundations, paired piers, three crossheads, continuous floor and two raised side walls. Open U trough and both ends verified by finite first-impact rays, not hydraulic capacity.', 'All boxes independently prove eight actual nominal corners, 12 triangles, closed convex shells and aligned nominal faces before three-interval AABB solid intersections. Same-facing exterior overlaps checked on actual triangles, no family exemptions.', 'Fixed nominal contact patches and graph to absolute grounded foundations; finite observations, not exhaustive physical certification.', 'No slope/flow/load/span/safety/watertightness, collision, LOD, Godot, gameplay or aesthetic certification.'])
 report.write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf8')
 print(json.dumps(dict(passed=result['passed'],sha256=h,meshes=result['mesh_count'],triangles=result['triangle_count'],interfaces=len(JOBS),rays=len(RAY_SPECS),errors=result['errors']),indent=2));return 0 if result['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
