"""Explicit exported six-box park bocce lane QA: MODEL --report REPORT.
Finite artistic static resource acceptance, not sport safety or gameplay.
"""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,itertools,json,sys
import numpy as np
R=Path(__file__).resolve().parents[2];TOL=1e-5;ATTR_TOL=1e-4
DEPS=['ferramentas/campground_fire_pit/test_geometry.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
s=importlib.util.spec_from_file_location('bocce_planar_helpers',R/DEPS[0]);F=importlib.util.module_from_spec(s);s.loader.exec_module(F);pods=F.pods;clip=F.clip
def world(p):return np.array([p[0],p[2],-p[1]],float)
BOXES={'Slab':([ -1.6,0,-6],[1.6,.08,6]),'Surface':([-1.4,.08,-5.7],[1.4,.16,5.7]),'SideWest':([-1.6,.08,-6],[-1.4,.35,6]),'SideEast':([1.4,.08,-6],[1.6,.35,6]),'EndSouth':([-1.4,.08,5.7],[1.4,.35,6]),'EndNorth':([-1.4,.08,-6],[1.4,.35,-5.7])}
EXPECTED={name:np.array(list(itertools.product(*zip(lo,hi))),float) for name,(lo,hi) in BOXES.items()}
FOOT={'Slab':[-1.6,1.6,-6,6]}
JOINTS=[]
def rectangle(axis,plane,lo,hi):
 axes=[i for i in range(3) if i!=axis];p=np.zeros((4,3));p[:,axis]=plane
 for idx,uv in enumerate([(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])]):p[idx,axes]=uv
 return p
for name,(lo,hi) in BOXES.items():
 if name!='Slab':JOINTS.append(('Slab',name,np.array([0,1.,0]),rectangle(1,.08,[lo[0],lo[2]],[hi[0],hi[2]])))
for side,plane,sign in [('SideWest',-1.4,1),('SideEast',1.4,-1)]:
 for end,z0,z1 in [('EndSouth',5.7,6),('EndNorth',-6,-5.7)]:JOINTS.append((side,end,np.array([sign,0.,0]),rectangle(0,plane,[.08,z0],[.35,z1])))
for name,axis,plane,sign,lo,hi in [('SideWest',0,-1.4,-1,[.08,-5.7],[.16,5.7]),('SideEast',0,1.4,1,[.08,-5.7],[.16,5.7]),('EndSouth',2,5.7,1,[-1.4,.08],[1.4,.16]),('EndNorth',2,-5.7,-1,[-1.4,.08],[1.4,.16])]:
 n=np.zeros(3);n[axis]=sign;JOINTS.append(('Surface',name,n,rectangle(axis,plane,lo,hi)))
def shapes(parts):
 assert set(parts)==set(EXPECTED),('exact semantic inventory',sorted(parts));out={}
 for name,t in parts.items():
  v=np.unique(np.round(t.reshape(-1,3),7),axis=0);nominal=EXPECTED[name];D=np.linalg.norm(v[:,None,:]-nominal[None,:,:],axis=2)
  assert len(v)==len(nominal) and len(t)==12 and D.min(0).max()<=TOL and D.min(1).max()<=TOL,(name,'independent nominal vertices')
  F.shower.box_proof(t)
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
 factors={'mineral':([.34,.32,.28,1],0.,.95),'ochre':([.42,.31,.17,1],0.,.96)}
 assert len(doc['materials'])==2 and not doc.get('images') and not doc.get('textures');result={}
 for node in doc['nodes']:
  if 'mesh' not in node:continue
  name=node['name'];want='ochre' if name=='Surface' else 'mineral';ps=doc['meshes'][node['mesh']]['primitives'];assert len(ps)==1
  mat=doc['materials'][ps[0]['material']];assert mat['name']==want
  p=mat['pbrMetallicRoughness'];c,m,r=factors[want]
  assert np.allclose(p['baseColorFactor'],c,atol=1e-5,rtol=0) and abs(p['metallicFactor']-m)<1e-5 and abs(p['roughnessFactor']-r)<1e-5
  assert not any('Texture' in k for k in p);result[name]=want
 assert set(result)==set(EXPECTED);return result
def top(parts,x,z,wanted,expected):
 h=F.hit(parts,[x,.75,z],[0,-1,0],.8)
 return h is not None and h[1]==wanted and abs(.75-h[0]-expected)<=TOL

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
 reached={'Slab'}
 for a,b,*_ in JOINTS:
  assert a in reached;reached.add(b)
 assert reached==set(parts);sc=[]
 for name,t in parts.items():
  center=t.reshape(-1,3).mean(0)
  for label,bad in [('offset',t+[.003,0,0]),('height',(t-center)*[1,1.02,1]+center),('width',(t-center)*[1.02,1,1]+center),('depth',(t-center)*[1,1,1.02]+center)]:
   try:shapes({**parts,name:bad})
   except AssertionError:sc.append([name,label])
   else:raise AssertionError('incorrect nominal shape accepted')
 rays=[]
 def query(name,x,z,y):
  assert top(parts,x,z,name,y),(name,x,z,y,'surface mismatch')
  assert not top({n:t for n,t in parts.items() if n!=name},x,z,name,y)
  assert not top({**parts,name:parts[name]+[0,.002,0]},x,z,name,y)
  rays.append({'piece':name,'x_m':float(x),'z_m':float(z),'expected_y_m':float(y),'removed_and_raised_controls':True})
 for x,z in itertools.product(np.linspace(-1.38,1.38,7),np.linspace(-5.68,5.68,31)):query('Surface',x,z,.16)
 for name in ['SideWest','SideEast','EndSouth','EndNorth']:
  lo,hi=BOXES[name]
  for x,z in itertools.product(np.linspace(lo[0]+.02,hi[0]-.02,3),np.linspace(lo[2]+.02,hi[2]-.02,11)):query(name,x,z,.35)
 # False raised floor must be rejected by the same first-hit surface observer.
 cover=parts['Surface']+[0,.02,0];assert not top({**parts,'synthetic_raised_floor':cover},0,0,'Surface',.16)
 underside=[]
 for x,z in itertools.product(np.linspace(-1.58,1.58,5),np.linspace(-5.98,5.98,7)):
  o=[float(x),-.1,float(z)];h=F.hit(parts,o,[0,1,0],.25);assert h and h[1]=='Slab' and abs(h[0]-.1)<=TOL
  for trial in [{k:t for k,t in parts.items() if k!='Slab'},{**parts,'Slab':parts['Slab']+[0,.002,0]}]:
   bad=F.hit(trial,o,[0,1,0],.25);assert bad is None or bad[1]!='Slab' or abs(bad[0]-.1)>TOL
  underside.append({'origin':o,'expected_hit_y_m':0.,'removed_raised_controls':True})
 inner=[]
 for name in ['SideWest','SideEast','EndSouth','EndNorth']:
  axis=0 if name.startswith('Side') else 2;sign=-1 if name in ['SideWest','EndNorth'] else 1;distance=1.4 if axis==0 else 5.7
  for transverse,y in itertools.product(np.linspace(-5.5,5.5,13) if axis==0 else np.linspace(-1.3,1.3,7),[.21,.28,.33]):
   o=np.array([0.,y,transverse]) if axis==0 else np.array([transverse,y,0.]);d=np.zeros(3);d[axis]=sign
   h=F.hit(parts,o,d,distance+.1);assert h and h[1]==name and abs(h[0]-distance)<=TOL
   bad=F.hit({k:t for k,t in parts.items() if k!=name},o,d,distance+.1);assert bad is None or bad[1]!=name
   inner.append({'board':name,'origin':o.tolist(),'direction':d.tolist(),'expected_distance_m':distance,'removed_control':True})
 clear=[]
 for x,y,sign in itertools.product([-1.3,0.,1.3],[.20,.28],[-1,1]):
  o=np.array([x,y,-5.65*sign]);d=np.array([0.,0.,float(sign)]);length=11.3
  assert F.hit(parts,o,d,length) is None
  p=o+d*5.;block=np.array([[p+[-.02,-.02,0],p+[.02,-.02,0],p+[0,.04,0]]]);assert F.hit({**parts,'synthetic_obstruction':block},o,d,length)[1]=='synthetic_obstruction'
  clear.append({'origin':o.tolist(),'direction':d.tolist(),'length_m':length,'blocker_detected':True})
 return {'pairs':pairs,'pair_controls':pc,'interfaces':contacts,'interface_controls':jc,'contact_triangle_removals':tc,'grounded_full_footprints':ground,'ground_controls':gc,'all_parts_connected':sorted(reached),'shape_controls':sc,'surface_and_board_first_hit_rays':rays,'underside_first_hit_rays':underside,'recess_inner_face_rays':inner,'above_surface_clear_segments':clear,'synthetic_raised_floor_rejected':True,'footprint_loss_semantics':'Nominal assembly-footprint loss is measured; a moved component may still physically rest on a larger slab. This is not structural support certification.'}
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();report=a.report.resolve()
 if not report.is_relative_to(R/'output/park-bocce-lane') or report==a.model.resolve() or report.exists():raise ValueError('fresh owned JSON report required')
 result={'passed':False,'model':str(a.model),'script_sha256':sha(__file__),'dependency_hashes':{n:sha(R/n) for n in DEPS},'limitations':['Static artistic geometry only, not official sporting dimensions, safety, structural load, collision, engine or human aesthetic acceptance.','Shallow recessed solid surface and four mineral boards on a full slab, not a deep pool.','Finite surface/inner-face rays and above-floor segments, not ball dynamics, drainage, rolling resistance or swept player testing.','Two scalar analytical mineral materials, no scans or texture maps.']}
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
   doc=copy.deepcopy(audit.doc);pbr=doc['meshes'][node['mesh']]['primitives'][0];pbr['material']=1-pbr['material']
   try:materials(doc)
   except AssertionError:mc.append([node['name'],'consumed_slot'])
   else:raise AssertionError('wrong consumed material accepted')
  result['material_controls']=mc;assert sha(a.model)==digest;result['passed']=True
 except Exception as e:result['error']=repr(e)
 report.parent.mkdir(parents=True,exist_ok=True)
 with report.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
 print('PASS' if result['passed'] else 'FAIL',str(report),result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
