"""Independent offline trapezoidal speed-hump resource QA: MODEL --report REPORT."""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,itertools,json,sys
import numpy as np
R=Path(__file__).resolve().parents[2];TOL=1e-5;ATTR_TOL=1e-4
DEPS=['ferramentas/campground_fire_pit/test_geometry.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
s=importlib.util.spec_from_file_location('speedhump_planar_helpers',R/DEPS[0]);F=importlib.util.module_from_spec(s);s.loader.exec_module(F);pods=F.pods;clip=F.clip
XS=[-1.8,-1.2,-.6,0,.6,1.2,1.8];PROFILE=np.array([[0,.30],[0,-.30],[.08,-.10],[.08,.10]])
EXPECTED={f'Module{i+1:02d}':np.array([[x,y,z] for x in XS[i:i+2] for y,z in PROFILE]) for i in range(6)}
JOINTS=[(f'Module{i+1:02d}',f'Module{i+2:02d}',np.array([1.,0.,0.]),np.array([[XS[i+1],y,z] for y,z in PROFILE])) for i in range(5)]
def shapes(parts):
 assert set(parts)==set(EXPECTED),('semantic inventory',sorted(parts))
 out={}
 for name,t in parts.items():
  v=np.unique(np.round(t.reshape(-1,3),7),axis=0);D=np.linalg.norm(v[:,None,:]-EXPECTED[name][None,:,:],axis=2)
  assert len(v)==8 and len(t)==12 and D.min(0).max()<=TOL and D.min(1).max()<=TOL,(name,'fixed nominal trapezoid')
  edges={}
  for tri in t:
   pts=[tuple(np.round(x,7)) for x in tri]
   for a,b in zip(pts,pts[1:]+pts[:1]):edges.setdefault(tuple(sorted((a,b))),[]).append((a,b))
  assert all(len(v)==2 and v[0]==v[1][::-1] for v in edges.values()),(name,'closed oriented edges')
  out[name]=pods.shape(t)
 return out
def grounded(parts):
 records=[]
 for i,name in enumerate(EXPECTED):
  if name not in parts:return None
  tri=parts[name];ids=tri[(np.max(abs(tri[:,:,1]),axis=1)<=TOL)&(pods.normals(tri)[:,1]<-1+1e-7)]
  lo,hi=XS[i:i+2];poly=np.array([[lo,-.3],[hi,-.3],[hi,.3],[lo,.3]])
  expected=(hi-lo)*.6;coverage=sum(clip.projected_overlap(t[:,[0,2]],poly) for t in ids);budget=2*((hi-lo)+.6)*TOL
  if abs(pods.bounds(tri)[0][1])>TOL or abs(coverage-expected)>budget:return None
  records.append({'module':name,'plane_y_m':0,'required_ground_area_m2':expected,'covered_m2':coverage,'area_tolerance_m2':budget})
 return records
def material_check(doc):
 factors={'dark_rubber_colour':([.045,.048,.047,1],0.,.95),'muted_yellow':([.58,.44,.075,1],0.,.9)}
 assert len(doc['materials'])==2 and not doc.get('images') and not doc.get('textures');result={}
 for node in doc['nodes']:
  if 'mesh' not in node:continue
  name=node['name'];index=int(name[-2:]);want='dark_rubber_colour' if index%2 else 'muted_yellow'
  ps=doc['meshes'][node['mesh']]['primitives'];assert len(ps)==1
  mat=doc['materials'][ps[0]['material']];assert mat['name']==want
  p=mat['pbrMetallicRoughness'];c,m,r=factors[want]
  assert np.allclose(p['baseColorFactor'],c,atol=1e-5,rtol=0) and abs(p['metallicFactor']-m)<1e-5 and abs(p['roughnessFactor']-r)<1e-5
  assert not any('Texture' in k for k in p);result[name]=want
 assert set(result)==set(EXPECTED);return result
def expected_top(z):
 if abs(z)<=.1:return .08
 return (.30-abs(z))*.4
def surface(parts,x,z,name):
 o=[x,.30,z];h=F.hit(parts,o,[0,-1,0],.4);height=expected_top(z)
 return h is not None and h[1]==name and abs(o[1]-h[0]-height)<=TOL

def verify(parts):
 ss=shapes(parts);pairs=[];pair_controls=[]
 for a,b in itertools.combinations(sorted(parts),2):
  depth=pods.sat(ss[a],ss[b]);assert depth<=TOL,(a,b,'volume overlap',depth)
  assert not F.coplanar(parts[a],parts[b]),(a,b,'same facing coplanar')
  pairs.append({'a':a,'b':b,'minimum_sat_overlap_m':depth,'coplanarity_checked':True})
 for name in EXPECTED:
  t=parts[name];assert pods.sat(ss[name],ss[name])>TOL and F.coplanar(t,t)
  shifted=t+[.003,0,0];assert pods.sat(ss[name],pods.shape(shifted))>TOL and F.coplanar(t,shifted)
  assert not F.coplanar(t,t+[5,0,0]);pair_controls.extend([[name,'duplicate'],[name,'partial_overlap'],[name,'separated']])
 contacts=[];joint_controls=[];triangle_controls=[]
 for joint in JOINTS:
  a,b,n,poly=joint;c=F.joint_observer(parts,joint);assert c['passed'],(a,b,c);contacts.append(c)
  for removed in [a,b]:
   assert not F.joint_observer({k:t for k,t in parts.items() if k!=removed},joint)['passed'];joint_controls.append([a,b,'removed',removed])
  for d in [-.002,.002]:
   assert not F.joint_observer({**parts,b:parts[b]+n*d},joint)['passed'];joint_controls.append([a,b,'normal_offset',d])
  changed={**parts,b:parts[b]+[0,0,.15]};c2=F.joint_observer(changed,joint)
  assert not c2['passed'] and 0<c2.get('mutual_nominal_area_m2',0)<c['required_area_m2']-c['area_tolerance_m2'],('positive partial',a,b,c2)
  joint_controls.append([a,b,'positive_insufficient_nominal_coverage',c2['mutual_nominal_area_m2']])
  for side,name in enumerate([a,b]):
   for idx in c['contributing_triangle_indices'][side]:
    assert not F.joint_observer({**parts,name:np.delete(parts[name],idx,axis=0)},joint)['passed'];triangle_controls.append([a,b,name,idx])
 ground=grounded(parts);assert ground;ground_controls=[]
 for name in EXPECTED:
  assert grounded({k:t for k,t in parts.items() if k!=name}) is None;ground_controls.append([name,'removed'])
  for d in [-.002,.002]:assert grounded({**parts,name:parts[name]+[0,d,0]}) is None;ground_controls.append([name,'raised_or_buried',d])
  t=parts[name];ids=np.where((np.max(abs(t[:,:,1]),axis=1)<=TOL)&(pods.normals(t)[:,1]<-1+1e-7))[0]
  for idx in ids:assert grounded({**parts,name:np.delete(t,idx,axis=0)}) is None;ground_controls.append([name,'bottom_triangle_removed',int(idx)])
 for d in [-.002,.002]:assert grounded({name:t+[0,d,0] for name,t in parts.items()}) is None;ground_controls.append(['assembly','raised_or_buried',d])
 reached={'Module01'}
 while True:
  update=reached|{n for a,b,*_ in JOINTS for n in [a,b] if a in reached or b in reached}
  if update==reached:break
  reached=update
 assert reached==set(parts)
 shape_controls=[]
 for name,t in parts.items():
  center=t.reshape(-1,3).mean(0)
  for label,bad in [('offset',t+[.003,0,0]),('height',(t-center)*[1,1.05,1]+center),('width',(t-center)*[1.02,1,1]+center),('travel_depth',(t-center)*[1,1,1.02]+center)]:
   try:shapes({**parts,name:bad})
   except AssertionError:shape_controls.append([name,label])
   else:raise AssertionError('wrong shape accepted')
 # Three lateral rays per module, across both slopes and flat crest; targets
 # are independent nominal section heights, not the measured maximum.
 rays=[];segments=[]
 for i,name in enumerate(EXPECTED):
  a,b=XS[i:i+2]
  for x,z in itertools.product([a+.02,(a+b)/2,b-.02],[-.29,-.20,-.11,-.09,0,.09,.11,.20,.29]):
   assert surface(parts,x,z,name),(name,x,z,'profile first hit')
   assert not surface({k:t for k,t in parts.items() if k!=name},x,z,name)
   assert not surface({**parts,name:parts[name]+[0,.002,0]},x,z,name)
   rays.append({'module':name,'x_m':x,'z_m':z,'expected_top_y_m':expected_top(z)})
  # Finite horizontal clear segment over each slope, near its low tip.
  for z in [-.27,.27]:
   o=[a+.01,.06,z];d=[1,0,0];L=b-a-.02
   assert F.hit(parts,o,d,L) is None
   p=np.array(o)+np.array(d)*L/2;block=np.array([[p+[0,-.02,-.02],p+[0,.02,-.02],p+[0,0,.04]]]);assert F.hit({**parts,'synthetic_blocker':block},o,d,L)[1]=='synthetic_blocker'
   segments.append({'origin':o,'direction':d,'length_m':L,'blocker_detected':True})
 return {'pairs':pairs,'pair_controls':pair_controls,'interfaces':contacts,'interface_controls':joint_controls,'contact_triangle_removals':triangle_controls,'grounded_full_bottom_footprints':ground,'ground_controls':ground_controls,'all_modules_connected':sorted(reached),'shape_controls':shape_controls,'profile_first_hit_rays_removed_raised_controls':rays,'finite_clear_segments':segments}
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();report=a.report.resolve()
 if not report.is_relative_to(R/'output/modular-speed-hump') or report==a.model.resolve() or report.exists():raise ValueError('new owned report required')
 result={'passed':False,'model':str(a.model),'script_sha256':sha(__file__),'dependency_hashes':{n:sha(R/n) for n in DEPS},'limitations':['Artistic static resource, not road legislation, safety, traction, dynamic vehicle load, physics, engine or human aesthetic acceptance.','Scalar analytical dark/yellow factors, no rubber scan or texture maps.','First-hit ray grid and finite free segments are not swept-vehicle testing.']}
 try:
  digest=sha(a.model);result['sha256']=digest;audit=pods.road.RoadAudit(a.model);resource=audit.run();assert not resource['errors'] and not resource['warnings'],resource
  attr=[]
  def valid(v):return np.all(np.isfinite(v)) and np.all(abs(np.linalg.norm(v[:,:3],axis=1)-1)<=ATTR_TOL)
  for mesh in audit.doc['meshes']:
   for prim in mesh['primitives']:
    for name in ['NORMAL','TANGENT']:
     v=np.asarray(audit.accessor(prim['attributes'][name])[1],float);assert valid(v)
     bad=v.copy();bad[:,:3]*=2;assert not valid(bad)
     attr.append({'mesh':mesh.get('name'),'attribute':name,'max_length_error':float(np.max(abs(np.linalg.norm(v[:,:3],axis=1)-1))),'dimensionless_tolerance':ATTR_TOL})
  parts,dots=pods.extract(audit);assert min(dots.values())>1-1e-6
  result.update(verify(parts));result['normal_min_dot']=dots;result['normal_winding_corners']=sum(len(t)*3 for t in parts.values());result['original_attributes']=attr;result['material_assignments']=material_check(audit.doc);mc=[]
  for i,mat in enumerate(audit.doc['materials']):
   for field in ['baseColorFactor','metallicFactor','roughnessFactor']:
    doc=copy.deepcopy(audit.doc);pbr=doc['materials'][i]['pbrMetallicRoughness'];pbr[field]=[.99,.99,.99,1] if field=='baseColorFactor' else .99
    try:material_check(doc)
    except AssertionError:mc.append([mat['name'],field])
    else:raise AssertionError('bad material accepted')
  for node in audit.doc['nodes']:
   if 'mesh' not in node:continue
   doc=copy.deepcopy(audit.doc);prim=doc['meshes'][node['mesh']]['primitives'][0];prim['material']=1-prim['material']
   try:material_check(doc)
   except AssertionError:mc.append([node['name'],'consumed_slot'])
   else:raise AssertionError('wrong consumed slot accepted')
  result['material_controls']=mc;assert sha(a.model)==digest;result['passed']=True
 except Exception as e:result['error']=repr(e)
 report.parent.mkdir(parents=True,exist_ok=True)
 with report.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
 print('PASS' if result['passed'] else 'FAIL',str(report),result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
