"""Independent finite static hydrant QA. Explicit MODEL --report REPORT."""
import argparse, hashlib, importlib.util, itertools, json, math, sys
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[2]; TOL=2e-5
DEPS=['ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/hospital_laboratory/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/street_fire_hydrant/geometry_acceptance.py']
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):
 s=importlib.util.spec_from_file_location('hydrant_'+Path(p).stem, R/p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
pods=load(DEPS[0]); clip=load(DEPS[4])
def world(p): return np.array([p[0],p[2],-p[1]])
def unit(v): return v/np.linalg.norm(v)
def ring(center,axis,radius,count,angle=0):
 axis=unit(np.array(axis,float)); ref=np.array([0.,0.,1.]) if abs(axis[2])<.9 else np.array([1.,0.,0.]); u=unit(np.cross(ref,axis)); v=np.cross(axis,u)
 return np.array([world(np.array(center)+radius*(u*math.cos(angle+2*math.pi*i/count)+v*math.sin(angle+2*math.pi*i/count))) for i in range(count)])
def recipe():
 shapes={'Pad':np.array([world((x,y,z)) for x in (-.45,.45) for y in (-.30,.30) for z in (0,.07)])}
 def prism(name,c,axis,r,length,n,angle=0):
  c=np.array(c,float); axis=np.array(axis,float); shapes[name]=np.concatenate([ring(c-axis*length/2,axis,r,n,angle),ring(c+axis*length/2,axis,r,n,angle)])
 prism('FootStem',(0,0,.13),(0,0,1),.13,.12,16)
 prism('HexBarrel',(0,0,.54),(0,0,1),.18,.70,6,-math.pi/2)
 prism('ClosedTopCap',(0,0,.96),(0,0,1),.13,.14,16)
 joints=[('Pad','FootStem',world((0,0,1)),ring((0,0,.07),(0,0,1),.13,16)),('FootStem','HexBarrel',world((0,0,1)),ring((0,0,.19),(0,0,1),.13,16)),('HexBarrel','ClosedTopCap',world((0,0,1)),ring((0,0,.89),(0,0,1),.13,16))]
 for label,theta in [('Front',-math.pi/2),('Right',math.pi/6),('Left',5*math.pi/6)]:
  n=np.array([math.cos(theta),math.sin(theta),0.]); b=n*(.18*math.cos(math.pi/6))+np.array([0.,0.,.65])
  prism(label+'Neck',b+n*.065,n,.065,.13,16); prism(label+'Plug',b+n*.1475,n,.075,.035,16)
  joints.extend([('HexBarrel',label+'Neck',world(n),ring(b,n,.065,16)),(label+'Neck',label+'Plug',world(n),ring(b+n*.13,n,.065,16))])
 return shapes,joints

def contact(parts,joint):
 a,b,n,poly=joint
 if a not in parts or b not in parts:return {'passed':False,'reason':'missing part'}
 axis=int(np.argmax(np.abs(n))); keep=[i for i in range(3) if i!=axis]; proj=poly[:,keep]; point=poly[0]; factor=abs(n[axis])
 expected=clip.projected_overlap(proj,proj)/factor
 perimeter=sum(np.linalg.norm(x-y) for x,y in zip(poly,np.roll(poly,-1,axis=0))); allowance=perimeter*TOL
 faces=[]; coverage=[]; gaps=[]; effective=[]
 for name,sign in ((a,1),(b,-1)):
  t=parts[name]; ns=pods.normals(t); ds=(t-point)@n
  ids=np.where((ns@n*sign>1-1e-7)&(np.max(np.abs(ds),axis=1)<=TOL))[0]
  selected=t[ids]; faces.append(selected); gaps.append(float(np.mean(ds[ids])) if len(ids) else None)
  ar=[clip.projected_overlap(tr[:,keep],proj)/factor for tr in selected]
  coverage.append(sum(ar)); effective.append([int(i) for i,z in zip(ids,ar) if z>1e-12])
 gap=None if None in gaps else gaps[1]-gaps[0]
 ok=all(abs(expected-x)<=allowance for x in coverage) and gap is not None and abs(gap)<=TOL
 return {'passed':bool(ok),'joint':[a,b],'expected_area_m2':expected,'covered_m2':coverage,'area_tolerance_m2':allowance,'signed_gap_m':gap,'effective_triangle_indices':effective,'normal':n.tolist()}

def verify(parts):
 expected,joints=recipe(); assert set(parts)==set(expected),('parts mismatch',sorted(parts),sorted(expected))
 shape_info={}
 for name,t in parts.items():
  actual=np.unique(np.round(t.reshape(-1,3),7),axis=0); nominal=expected[name]
  distances=np.linalg.norm(actual[:,None,:]-nominal[None,:,:],axis=2)
  assert len(actual)==len(nominal) and np.max(np.min(distances,axis=1))<=TOL and np.max(np.min(distances,axis=0))<=TOL,('nominal vertex mismatch',name)
  edges={}
  for tri in t:
   for x,y in zip(tri,np.roll(tri,-1,axis=0)):
    u=tuple(np.round(x,7));v=tuple(np.round(y,7));key=tuple(sorted((u,v)));edges.setdefault(key,[]).append((u,v))
  assert all(len(e)==2 and e[0]==e[1][::-1] for e in edges.values()),('oriented closure',name)
  shape_info[name]=pods.shape(t)
 contacts=[]; controls=[]
 for joint in joints:
  c=contact(parts,joint); assert c['passed'],('contact failed',c); contacts.append(c)
  a,b,n,poly=joint
  for removed in (a,b):
   changed=dict(parts);del changed[removed];assert not contact(changed,joint)['passed'];controls.append([a,b,'removed',removed])
  for distance in (-.002,.002):
   changed=dict(parts);changed[b]=parts[b]+distance*n;assert not contact(changed,joint)['passed'];controls.append([a,b,'normal_shift',distance])
  tangent=unit(poly[0]-poly.mean(axis=0));changed=dict(parts);changed[b]=parts[b]+tangent*.07
  partial=contact(changed,joint); assert not partial['passed'] and min(partial['covered_m2'])>0,('partial control not partial',joint[:2],partial)
  controls.append([a,b,'partial_coverage',partial['covered_m2']])
  for side,name in enumerate((a,b)):
   for idx in c['effective_triangle_indices'][side]:
    changed=dict(parts);changed[name]=np.delete(parts[name],idx,axis=0); trial=contact(changed,joint)
    assert not trial['passed'],('effective triangle removal accepted',a,b,name,idx,trial)
    controls.append([a,b,'effective_triangle_removed',name,idx])
 pairs=[]
 for a,b in itertools.combinations(sorted(parts),2):
  d=pods.sat(shape_info[a],shape_info[b]);assert d<=TOL,('interpenetration',a,b,d);pairs.append([a,b,d])
 assert abs(parts['Pad'][:,:,1].min())<=TOL
 assert abs((parts['Pad']+np.array([0,.002,0]))[:,:,1].min())>TOL
 return {'parts':len(parts),'interfaces':contacts,'interface_controls':controls,'sat_pairs':pairs,'datum_y_m':float(parts['Pad'][:,:,1].min())}

def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 result={'passed':False,'model':str(a.model),'script_sha256':sha(__file__),'dependency_hashes':{x:sha(R/x) for x in DEPS},'limitations':['No safety, engine import, human aesthetic or runtime validation.']}
 try:
  result['sha256']=sha(a.model);audit=pods.road.RoadAudit(a.model);resource=audit.run();result['resource_errors']=resource['errors'];result['resource_warnings']=resource['warnings'];assert not resource['errors'] and not resource['warnings'],resource
  supplemental=load('ferramentas/street_fire_hydrant/geometry_acceptance.py')
  attribute_errors=[]
  for mesh in audit.doc['meshes']:
   for prim in mesh['primitives']:
    for attr in ('NORMAL','TANGENT'):
     value=np.asarray(audit.accessor(prim['attributes'][attr])[1],float); xyz=value[:,:3]; deviation=float(np.max(np.abs(np.linalg.norm(xyz,axis=1)-1)))
     if not np.isfinite(value).all() or deviation>supplemental.ATTRIBUTE_LENGTH_TOLERANCE: attribute_errors.append({'mesh':mesh.get('name'),'attribute':attr,'maximum_length_error':deviation})
  result['raw_attribute_errors']=attribute_errors
  assert not attribute_errors,attribute_errors
  parts,norm=pods.extract(audit);result['normal_min_dot']=norm;result['geometry']=verify(parts)
  import types
  context=types.SimpleNamespace(**globals())
  result['supplement']=supplemental.accept(context,audit,parts,norm)
  assert sha(a.model)==result['sha256'],'model changed during acceptance'
  result['passed']=True
 except Exception as e:result['error']=repr(e)
 a.report.parent.mkdir(parents=True,exist_ok=True)
 with a.report.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
 print('PASS' if result['passed'] else 'FAIL',a.report,result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
