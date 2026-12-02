"""Explicit exported seven-solid static equestrian jump QA: MODEL --report REPORT.
Finite artistic static resource acceptance, not sport safety or gameplay.
"""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,itertools,json,sys
import numpy as np
R=Path(__file__).resolve().parents[2];TOL=1e-5;ATTR_TOL=1e-4
DEPS=['ferramentas/campground_fire_pit/test_geometry.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
s=importlib.util.spec_from_file_location('equestrian_planar_helpers',R/DEPS[0]);F=importlib.util.module_from_spec(s);s.loader.exec_module(F);pods=F.pods;clip=F.clip
def world(p):return np.array([p[0],p[2],-p[1]],float)
BOXES={};FOOT={};JOINTS=[]
def rectangle(axis,plane,lo,hi):
 axes=[i for i in range(3) if i!=axis];p=np.zeros((4,3));p[:,axis]=plane
 for idx,uv in enumerate([(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])]):p[idx,axes]=uv
 return p
for side,x in [('Left',-1.45),('Right',1.45)]:
 fl,fh=round(x-.20,2),round(x+.20,2);pl,ph=round(x-.08,2),round(x+.08,2)
 foot='Foot'+side;post='Post'+side
 BOXES[foot]=([fl,0,-.60],[fh,.12,.60]);BOXES[post]=([pl,.12,-.08],[ph,1.50,.08]);FOOT[foot]=[fl,fh,-.60,.60]
 JOINTS.append((foot,post,np.array([0.,1,0]),rectangle(1,.12,[pl,-.08],[ph,.08])))
EXPECTED={n:np.array(list(itertools.product(*zip(lo,hi))),float) for n,(lo,hi) in BOXES.items()}
CYLINDERS={}
for i,height in enumerate([.50,.85,1.20],1):
 name='Rail_'+str(i);CYLINDERS[name]=height;EXPECTED[name]=np.array([world([x,.05*np.cos(t),height+.05*np.sin(t)]) for x in [-1.37,1.37] for t in np.arange(20)*2*np.pi/20])
 for a,b,x in [('PostLeft',name,-1.37),(name,'PostRight',1.37)]:
  poly=np.array([world([x,.05*np.cos(t),height+.05*np.sin(t)]) for t in np.arange(20)*2*np.pi/20]);JOINTS.append((a,b,np.array([1.,0,0]),poly))
assert len(EXPECTED)==7 and len(JOINTS)==8
def shapes(parts):
 assert set(parts)==set(EXPECTED),('exact semantic inventory',sorted(parts));out={}
 for name,t in parts.items():
  v=np.unique(np.round(t.reshape(-1,3),7),axis=0);nominal=EXPECTED[name];D=np.linalg.norm(v[:,None,:]-nominal[None,:,:],axis=2)
  assert len(v)==len(nominal) and len(t)==(12 if name in BOXES else 76) and D.min(0).max()<=TOL and D.min(1).max()<=TOL,(name,'independent nominal vertices')
  if name in BOXES:F.shower.box_proof(t)
  edges={}
  for tri in t:
   pts=[tuple(np.round(x,7)) for x in tri]
   for a,b in zip(pts,pts[1:]+pts[:1]):edges.setdefault(tuple(sorted((a,b))),[]).append((a,b))
  assert all(len(v)==2 and v[0]==v[1][::-1] for v in edges.values()),(name,'closed oriented shell')
  out[name]=pods.shape(t)
 return out
def grounding(parts):
 result=[]
 for name,(x0,x1,z0,z1) in FOOT.items():
  if name not in parts:return None
  t=parts[name];ids=np.where((np.max(abs(t[:,:,1]),axis=1)<=TOL)&(pods.normals(t)[:,1]<-1+1e-7))[0]
  poly=np.array([[x0,z0],[x1,z0],[x1,z1],[x0,z1]]);required=(x1-x0)*(z1-z0);allowance=2*((x1-x0)+(z1-z0))*TOL
  coverage=sum(clip.projected_overlap(tri[:,[0,2]],poly) for tri in t[ids])
  if abs(pods.bounds(t)[0][1])>TOL or abs(coverage-required)>allowance:return None
  result.append({'piece':name,'required_bottom_area_m2':required,'covered_area_m2':coverage,'area_tolerance_m2':allowance,'plane_y_m':0,'bottom_triangle_indices':ids.tolist()})
 return result
def materials(doc):
 factors={'mineral':([.22,.22,.20,1],0.,.95),'posts':([.12,.23,.27,1],0.,.85),'rails':([.70,.66,.51,1],0.,.88)}
 assert len(doc['materials'])==3 and not doc.get('images') and not doc.get('textures');result={}
 for node in doc['nodes']:
  if 'mesh' not in node:continue
  name=node['name'];want='mineral' if name.startswith('Foot') else ('posts' if name.startswith('Post') else 'rails');ps=doc['meshes'][node['mesh']]['primitives'];assert len(ps)==1
  mat=doc['materials'][ps[0]['material']];assert mat['name']==want
  p=mat['pbrMetallicRoughness'];c,m,r=factors[want]
  assert np.allclose(p['baseColorFactor'],c,atol=1e-5,rtol=0) and abs(p['metallicFactor']-m)<1e-5 and abs(p['roughnessFactor']-r)<1e-5
  assert not any('Texture' in k for k in p);result[name]=want
 assert set(result)==set(EXPECTED);return result
def top(parts,x,z,wanted,expected):
 h=F.hit(parts,[x,2.7,z],[0,-1,0],2.8)
 return h is not None and h[1]==wanted and abs(2.7-h[0]-expected)<=TOL

def verify(parts):
 ss=shapes(parts);pairs=[];pc=[]
 for a,b in itertools.combinations(sorted(parts),2):
  depth=pods.sat(ss[a],ss[b]);assert depth<=TOL,(a,b,'interpenetration',depth)
  assert not F.coplanar(parts[a],parts[b]),(a,b,'same-facing coplanarity')
  pairs.append({'a':a,'b':b,'sat_min_overlap_m':depth,'coplanarity_checked':True})
 for name in EXPECTED:
  t=parts[name];assert pods.sat(ss[name],ss[name])>TOL and F.coplanar(t,t)
  shifted=t+[.003,0,0];assert pods.sat(ss[name],pods.shape(shifted))>TOL and F.coplanar(t,shifted)
  assert not F.coplanar(t,t+[10,0,0]);pc.extend([[name,'duplicate'],[name,'partial_overlap'],[name,'separated']])
 contacts=[];jc=[];tc=[]
 for joint in JOINTS:
  a,b,n,poly=joint;c=F.joint_observer(parts,joint);assert c['passed'],(a,b,c);contacts.append(c)
  for removed in [a,b]:
   assert not F.joint_observer({k:t for k,t in parts.items() if k!=removed},joint)['passed'];jc.append([a,b,'removed',removed])
  for d in [-.002,.002]:
   assert not F.joint_observer({**parts,b:parts[b]+n*d},joint)['passed'];jc.append([a,b,'normal_gap_penetration',d])
  spans=np.ptp(poly,axis=0);axis=int(np.argmax(spans));tangent=np.zeros(3);tangent[axis]=poly[:,axis].min()-pods.bounds(parts[b])[0][axis]+spans[axis]*.10;trial=F.joint_observer({**parts,b:parts[b]+tangent},joint)
  assert not trial['passed'] and 0<trial.get('mutual_nominal_area_m2',0)<c['required_area_m2']-c['area_tolerance_m2'],(b,'positive partial contact',trial)
  jc.append([a,b,'positive_insufficient_nominal_coverage',trial['mutual_nominal_area_m2']])
  for side,name in enumerate([a,b]):
   for idx in c['contributing_triangle_indices'][side]:
    assert not F.joint_observer({**parts,name:np.delete(parts[name],idx,axis=0)},joint)['passed'];tc.append([a,b,name,idx])
 ground=grounding(parts);assert ground;gc=[]
 for row in ground:
  name=row['piece'];assert grounding({k:t for k,t in parts.items() if k!=name}) is None;gc.append([name,'removed'])
  for d in [-.002,.002]:assert grounding({**parts,name:parts[name]+[0,d,0]}) is None;gc.append([name,'raised_buried',d])
  for idx in row['bottom_triangle_indices']:assert grounding({**parts,name:np.delete(parts[name],idx,axis=0)}) is None;gc.append([name,'bottom_triangle_removed',idx])
 for d in [-.002,.002]:assert grounding({n:t+[0,d,0] for n,t in parts.items()}) is None;gc.append(['assembly','raised_buried',d])
 reached={'FootLeft'}
 while True:
  prior=set(reached)
  for a,b,*_ in JOINTS:
   if a in reached or b in reached:reached.update([a,b])
  if reached==prior:break
 assert reached==set(parts);sc=[]
 for name,t in parts.items():
  center=t.reshape(-1,3).mean(0)
  for label,bad in [('offset',t+[.003,0,0]),('height',(t-center)*[1,1.02,1]+center),('width',(t-center)*[1.02,1,1]+center),('depth',(t-center)*[1,1,1.02]+center)]:
   try:shapes({**parts,name:bad})
   except AssertionError:sc.append([name,label])
   else:raise AssertionError('incorrect nominal shape accepted')
 rays=[]
 def surface(name,o,d,length,expected):
  o=np.array(o,float);d=np.array(d,float);h=F.hit(parts,o,d,length)
  assert h and h[1]==name and abs(h[0]-expected)<=TOL,(name,o.tolist(),h,expected)
  for trial in [{n:t for n,t in parts.items() if n!=name},{**parts,name:parts[name]-d*.002}]:
   bad=F.hit(trial,o,d,length);assert bad is None or bad[1]!=name or abs(bad[0]-expected)>TOL
  rays.append({'piece':name,'origin':o.tolist(),'direction':d.tolist(),'expected_distance_m':float(expected),'removed_and_offset_controls':True})
 for name,height in CYLINDERS.items():
  for x,theta in itertools.product([-1.30,0.,1.30],(np.arange(20)+.5)*2*np.pi/20):
   o=[x,height+.08*np.sin(theta),-.08*np.cos(theta)];d=[0.,-np.sin(theta),np.cos(theta)]
   surface(name,o,d,.12,.08-.05*np.cos(np.pi/20))
 for side,x in [('Left',-1.45),('Right',1.45)]:
  name='Post'+side
  for dx,z in itertools.product([-.06,0.,.06],[-.06,0.,.06]):surface(name,[x+dx,1.70,z],[0,-1,0],.30,.20)
  for y,z in itertools.product([.20,.65,1.0,1.4],[-.06,0.,.06]):
   sign=-1 if side=='Left' else 1;surface(name,[x+sign*.25,y,z],[-sign,0,0],.30,.17)
  name='Foot'+side
  for dx,z in itertools.product([-.17,.17],[-.55,0.,.55]):surface(name,[x+dx,.20,z],[0,-1,0],.30,.08)
  for dx,z in itertools.product([-.17,0.,.17],[-.55,0.,.55]):surface(name,[x+dx,-.10,z],[0,1,0],.30,.10)
 clear=[]
 def empty(label,o,d,length):
  o=np.array(o,float);d=np.array(d,float);assert F.hit(parts,o,d,length) is None,(label,o.tolist(),'obstruction')
  p=o+d*length*.5;axes=[i for i in range(3) if abs(d[i])<.5];a=np.zeros(3);b=np.zeros(3);a[axes[0]]=.015;b[axes[1]]=.015
  block=np.array([[p-a-b,p+a-b,p+2*b]]);assert F.hit({**parts,'synthetic_obstruction':block},o,d,length)[1]=='synthetic_obstruction'
  clear.append({'region':label,'origin':o.tolist(),'direction':d.tolist(),'length_m':float(length),'blocker_detected':True})
 for x,y in itertools.product(np.linspace(-1.30,1.30,7),[.18,.30,.40,.60,.70,.75,.95,1.05,1.10,1.30,1.40]):empty('between_posts_rail_gaps',[x,y,.15],[0,0,-1],.30)
 # Every rail has two separately required caps, not connectivity through a common foot.
 terminals=[(a,b) for a,b,*_ in JOINTS if a.startswith('Rail_') or b.startswith('Rail_')];assert len(terminals)==6
 return {'pairs':pairs,'pair_controls':pc,'interfaces':contacts,'interface_controls':jc,'contact_triangle_removals':tc,'grounded_full_footprints':ground,'ground_controls':gc,'all_parts_connected':sorted(reached),'shape_controls':sc,'rail_post_foot_first_hit_rays':rays,'rail_gap_clearance_segments':clear,'required_rail_terminal_interfaces':terminals,'cylinder_contract':{n:{'source_axis':'X','radius_m':.05,'center_height_m':h,'facets':20,'x_interval_m':[-1.37,1.37]} for n,h in CYLINDERS.items()},'footprint_loss_semantics':'Fixed nominal assembly patch coverage, not strength/safety. Each rail has two full polygon cap attachments to the post inner faces; bars fixed, not detachable/cup-mounted or mechanically releasable.'}
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();report=a.report.resolve()
 if not report.is_relative_to(R/'output/rural-equestrian-jump') or report==a.model.resolve() or report.exists():raise ValueError('fresh owned JSON report required')
 result={'passed':False,'model':str(a.model),'script_sha256':sha(__file__),'dependency_hashes':{n:sha(R/n) for n in DEPS},'limitations':['Static artistic geometry only, not official sporting dimensions, safety, structural load, collision, engine or human aesthetic acceptance.','Two foot-supported posts with three fixed20gon horizontal rails at independent heights, no release mechanism or jumping simulation.','Finite cylindrical surface rays and rail-gap segments, not swept horse/rider, safety, official sporting dimensions, structural or gameplay testing.','Three scalar analytical mineral/paint materials, no scans or texture maps.']}
 try:
  digest=sha(a.model);result['sha256']=digest;audit=pods.road.RoadAudit(a.model);resource=audit.run();assert not resource['errors'] and not resource['warnings'],resource
  attributes=[]
  def valid(v):return np.all(np.isfinite(v)) and np.all(abs(np.linalg.norm(v[:,:3],axis=1)-1)<=ATTR_TOL)
  for mesh in audit.doc['meshes']:
   for prim in mesh['primitives']:
    for name in ['NORMAL','TANGENT']:
     v=np.asarray(audit.accessor(prim['attributes'][name])[1],float);assert valid(v)
     bad=v.copy();bad[:,:3]*=2;assert not valid(bad)
     attributes.append({'mesh':mesh.get('name'),'attribute':name,'max_length_error':float(np.max(abs(np.linalg.norm(v[:,:3],axis=1)-1))),'dimensionless_tolerance':ATTR_TOL})
  parts,dots=pods.extract(audit);assert min(dots.values())>1-1e-6;result.update(verify(parts));result['normal_min_dot']=dots;result['normal_winding_corners']=sum(len(t)*3 for t in parts.values());result['original_attributes']=attributes;result['material_assignments']=materials(audit.doc);mc=[]
  for i,mat in enumerate(audit.doc['materials']):
   for field in ['baseColorFactor','metallicFactor','roughnessFactor']:
    doc=copy.deepcopy(audit.doc);pbr=doc['materials'][i]['pbrMetallicRoughness'];pbr[field]=[.99,.99,.99,1] if field=='baseColorFactor' else .99
    try:materials(doc)
    except AssertionError:mc.append([mat['name'],field])
    else:raise AssertionError('material mutation accepted')
  for node in audit.doc['nodes']:
   if 'mesh' not in node:continue
   doc=copy.deepcopy(audit.doc);pbr=doc['meshes'][node['mesh']]['primitives'][0];pbr['material']=(pbr['material']+1)%3
   try:materials(doc)
   except AssertionError:mc.append([node['name'],'consumed_slot'])
   else:raise AssertionError('wrong consumed material accepted')
  result['material_controls']=mc;assert sha(a.model)==digest;result['passed']=True
 except Exception as e:result['error']=repr(e)
 report.parent.mkdir(parents=True,exist_ok=True)
 with report.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
 print('PASS' if result['passed'] else 'FAIL',str(report),result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
