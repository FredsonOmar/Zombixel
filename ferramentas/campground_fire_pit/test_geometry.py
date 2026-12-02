"""Independent fixed-polygon fire-pit QA; explicit MODEL --report REPORT.
Finite resource geometry, not fire safety, thermal resistance or runtime proof.
"""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,itertools,json,math,sys
import numpy as np
R=Path(__file__).resolve().parents[2];TOL=1e-5;ATTR_TOL=1e-4
DEPS=['ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):
 s=importlib.util.spec_from_file_location('firepit_'+Path(p).stem,R/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
shower=load(DEPS[0]);pods=shower.pods;clip=pods.clipper
def world(p):return np.array([p[0],p[2],-p[1]],float)
def ring(r):return np.array([[r*math.cos(i*math.pi/4),r*math.sin(i*math.pi/4)] for i in range(8)])
def recipe():
 base,outer,inner=ring(.82),ring(.75),ring(.53);polygons={'GroundedBase':base};joints=[]
 for i in range(8):
  j=(i+1)%8;name=f'Wall{i+1:02d}';nxt=f'Wall{j+1:02d}';poly=np.array([inner[i],outer[i],outer[j],inner[j]]);polygons[name]=poly
  footprint=np.array([world([x,y,.08]) for x,y in poly]);joints.append(('GroundedBase',name,np.array([0.,1.,0.]),footprint))
  theta=j*math.pi/4;normal=world([-math.sin(theta),math.cos(theta),0])
  seam=np.array([world([*inner[j],.08]),world([*outer[j],.08]),world([*outer[j],.43]),world([*inner[j],.43])]);joints.append((name,nxt,normal,seam))
 verts={name:np.array([world([x,y,z]) for z in ([0,.08] if name=='GroundedBase' else [.08,.43]) for x,y in poly]) for name,poly in polygons.items()}
 return verts,joints
EXPECTED,JOINTS=recipe()
def shape_contract(parts):
 assert set(parts)==set(EXPECTED),('exact inventory',sorted(parts))
 result={}
 for name,t in parts.items():
  vertices=np.unique(np.round(t.reshape(-1,3),7),axis=0);nominal=EXPECTED[name];D=np.linalg.norm(vertices[:,None,:]-nominal[None,:,:],axis=2)
  assert len(vertices)==len(nominal) and D.min(0).max()<=TOL and D.min(1).max()<=TOL,(name,'nominal vertex mismatch')
  assert len(t)==(28 if name=='GroundedBase' else 12),(name,'triangle count')
  edges={}
  for tri in t:
   points=[tuple(np.round(v,7)) for v in tri]
   for a,b in zip(points,points[1:]+points[:1]):edges.setdefault(tuple(sorted((a,b))),[]).append((a,b))
  assert all(len(v)==2 and v[0]==v[1][::-1] for v in edges.values()),(name,'oriented closed shell')
  pods.shape(t);lo,hi=pods.bounds(t);result[name]={'min':lo.tolist(),'max':hi.tolist(),'vertices':len(vertices),'triangles':len(t)}
 return result
def planar_faces(t,n,point,sign):
 ns=pods.normals(t);distances=(t-point)@n
 indices=np.where((ns@n*sign>1-1e-7)&(np.max(abs(distances),axis=1)<=TOL))[0]
 return indices,t[indices]
def joint_observer(parts,joint):
 a,b,n,poly=joint
 if a not in parts or b not in parts:return {'passed':False,'reason':'missing piece'}
 axis=int(np.argmax(abs(n)));keep=[i for i in range(3) if i!=axis];factor=abs(n[axis]);P=poly[:,keep];area=clip.projected_overlap(P,P)/factor
 allowance=sum(np.linalg.norm(v-u) for u,v in zip(poly,np.roll(poly,-1,axis=0)))*TOL
 selected=[planar_faces(parts[name],n,poly[0],sign) for name,sign in [(a,1),(b,-1)]]
 if any(not len(t) for ids,t in selected):return {'passed':False,'reason':'missing nominal opposing plane'}
 contributions=[[clip.projected_overlap(tri[:,keep],P)/factor for tri in t] for ids,t in selected];coverage=[sum(v) for v in contributions]
 # Require intersection of both surfaces within the nominal polygon as well.
 # Each candidate triangle is convex and fixed exact vertex proof prevents
 # duplicate area; the second projection clips over the nominal region.
 mutual=0.
 for u in selected[0][1]:
  for v in selected[1][1]:
   common=clip_polygon(u[:,keep],v[:,keep]);common=clip_polygon(common,P)
   if len(common)>=3:mutual+=clip.projected_overlap(common,common)/factor
 gaps=[float(np.mean((t-poly[0])@n)) for ids,t in selected];gap=gaps[1]-gaps[0]
 ok=all(abs(v-area)<=allowance for v in [*coverage,mutual]) and abs(gap)<=TOL
 return {'passed':bool(ok),'a':a,'b':b,'normal':n.tolist(),'required_area_m2':float(area),'covered_area_m2':[float(v) for v in coverage],'mutual_nominal_area_m2':float(mutual),'signed_gap_m':gap,'area_tolerance_m2':float(allowance),'contributing_triangle_indices':[[int(i) for i,v in zip(ids,values) if v>allowance] for (ids,t),values in zip(selected,contributions)]}
def clip_polygon(subject,clipper,inset=0.):
 subject=np.asarray(subject,float);clipper=np.asarray(clipper,float)
 signed=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(clipper,np.roll(clipper,-1,axis=0)))
 if signed<0:clipper=clipper[::-1]
 for a,b in zip(clipper,np.roll(clipper,-1,axis=0)):
  if not len(subject):break
  e=b-a;L=np.linalg.norm(e);out=[]
  if L<1e-12:continue
  def distance(p):return (e[0]*(p-a)[1]-e[1]*(p-a)[0])/L-inset
  for p,q in zip(subject,np.roll(subject,-1,axis=0)):
   dp,dq=distance(p),distance(q);ip,iq=dp>=-1e-12,dq>=-1e-12
   if ip:out.append(p)
   if ip!=iq:out.append(p+(q-p)*dp/(dp-dq))
  subject=np.asarray(out)
 return subject
def coplanar(A,B):
 na,nb=pods.normals(A),pods.normals(B);bad=[]
 for i,t in enumerate(A):
  for j in np.where(nb@na[i]>1-1e-8)[0]:
   if np.max(abs((B[j]-t[0])@na[i]))>TOL:continue
   keep=[k for k in range(3) if k!=int(np.argmax(abs(na[i])))];a,b=t[:,keep],B[j][:,keep]
   p=clip_polygon(a,b,TOL);p=clip_polygon(p,a,TOL)
   if len(p)>=3 and clip.projected_overlap(p,p)>1e-14:bad.append([i,int(j)])
 return bad
MATERIALS={'dark_slab':([.17,.145,.12,1],0.,.92),'warm_stone':([.42,.355,.285,1],0.,.88)}
def materials(doc):
 assert len(doc['materials'])==2 and not doc.get('images') and not doc.get('textures')
 result={}
 for node in doc['nodes']:
  if 'mesh' not in node:continue
  name=node['name'];want='dark_slab' if name=='GroundedBase' else 'warm_stone';ps=doc['meshes'][node['mesh']]['primitives'];assert len(ps)==1
  mat=doc['materials'][ps[0]['material']];assert mat['name']==want
  p=mat['pbrMetallicRoughness'];c,m,r=MATERIALS[want]
  assert np.allclose(p['baseColorFactor'],c,atol=1e-5,rtol=0) and abs(p['metallicFactor']-m)<1e-5 and abs(p['roughnessFactor']-r)<1e-5
  assert not any('Texture' in k for k in p);result[name]=want
 assert set(result)==set(EXPECTED);return result
def hit(parts,o,d,L):
 hits=[(float(v),name) for name,t in parts.items() for v in pods.roof.ray_hits(t,np.array(o,float),np.array(d,float)) if 1e-8<v<=L]
 return min(hits) if hits else None
def datum(parts):return 'GroundedBase' in parts and abs(pods.bounds(parts['GroundedBase'])[0][1])<=TOL
def verify(parts):
 dimensions=shape_contract(parts);shapes={n:pods.shape(t) for n,t in parts.items()};pairs=[];controls=[]
 for a,b in itertools.combinations(sorted(parts),2):
  depth=pods.sat(shapes[a],shapes[b]);assert depth<=TOL,(a,b,'SAT',depth)
  assert not coplanar(parts[a],parts[b]),(a,b,'same-facing exterior overlap')
  pairs.append({'a':a,'b':b,'sat_min_overlap_m':depth,'coplanarity_checked':True})
 for name in ['GroundedBase','Wall01','Wall03']:
  t=parts[name];assert pods.sat(shapes[name],shapes[name])>TOL and coplanar(t,t)
  assert coplanar(t,t+[.003,0,0]);assert pods.sat(shapes[name],pods.shape(t+[.003,0,0]))>TOL
  assert not coplanar(t,t+[5,0,0]);controls.extend([[name,'duplicate'],[name,'partial_overlap'],[name,'separated']])
 contacts=[];joint_controls=[];triangle_controls=[]
 for joint in JOINTS:
  a,b,n,poly=joint;c=joint_observer(parts,joint);assert c['passed'],(a,b,c);contacts.append(c)
  for removed in [a,b]:
   assert not joint_observer({name:t for name,t in parts.items() if name!=removed},joint)['passed'];joint_controls.append([a,b,'removed',removed])
  for d in [-.002,.002]:
   assert not joint_observer({**parts,b:parts[b]+n*d},joint)['passed'];joint_controls.append([a,b,'normal_offset',d])
  # A bounded radial shift retains a positive but incomplete fixed nominal
  # footprint; seam pieces moved half height also retain partial coverage.
  if a=='GroundedBase':
   center=poly.mean(0);tangent=np.array([center[0],0,center[2]]);tangent/=np.linalg.norm(tangent);delta=tangent*.08
  else:delta=np.array([0,.175,0])
  trial=joint_observer({**parts,b:parts[b]+delta},joint)
  assert not trial['passed'] and 0<trial.get('mutual_nominal_area_m2',0)<c['required_area_m2']-c['area_tolerance_m2'],(a,b,'partial control',trial)
  joint_controls.append([a,b,'positive_insufficient_coverage',trial['mutual_nominal_area_m2']])
  for side,name in enumerate([a,b]):
   for idx in c['contributing_triangle_indices'][side]:
    trial=joint_observer({**parts,name:np.delete(parts[name],idx,axis=0)},joint);assert not trial['passed'],(a,b,name,idx,'missing triangle accepted')
    triangle_controls.append([a,b,name,idx])
 reached={'GroundedBase'}
 while True:
  update=reached|{x for a,b,*_ in JOINTS for x in [a,b] if a in reached or b in reached}
  if update==reached:break
  reached=update
 assert reached==set(parts) and datum(parts)
 assert not datum({n:t for n,t in parts.items() if n!='GroundedBase'})
 for d in [-.002,.002]:assert not datum({n:t+[0,d,0] for n,t in parts.items()});controls.append(['assembly','datum_offset',d])
 shape_controls=[]
 for name,t in parts.items():
  center=t.reshape(-1,3).mean(0)
  for label,changed in [('offset',t+[.003,0,0]),('height',(t-center)*[1,1.02,1]+center),('radius',(t-center)*[1.02,1,1.02]+center)]:
   try:shape_contract({**parts,name:changed})
   except AssertionError:shape_controls.append([name,label])
   else:raise AssertionError('wrong shape accepted')
 # Cavity against the complete assembly, not the convex hull of the ring.
 cavity=[];rim=[];inner_walls=[]
 points=[[0,.65,0]]
 for radius in [.16,.32,.46]:
  for theta in np.arange(16)*np.pi/8:points.append([radius*np.cos(theta),.65,radius*np.sin(theta)])
 for o in points:
  h=hit(parts,o,[0,-1,0],.7);assert h and h[1]=='GroundedBase' and abs(o[1]-h[0]-.08)<=TOL,('cavity first floor',o,h)
  assert hit({n:t for n,t in parts.items() if n!='GroundedBase'},o,[0,-1,0],.7) is None
  p=np.array(o)+[0,-.30,0];block=np.array([[p+[-.02,0,-.02],p+[.02,0,-.02],p+[0,0,.04]]]);bh=hit({**parts,'synthetic_lid':block},o,[0,-1,0],.7);assert bh and bh[1]=='synthetic_lid'
  cavity.append(o)
 for i in range(8):
  theta=(i+.5)*np.pi/4;name=f'Wall{i+1:02d}'
  for ratio in [.45,.65]:
   # Interior points along middle of each wedge top.
   radius=(.53+(.75-.53)*ratio)*np.cos(np.pi/8);o=[radius*np.cos(theta),.65,-radius*np.sin(theta)];h=hit(parts,o,[0,-1,0],.7)
   assert h and h[1]==name and abs(o[1]-h[0]-.43)<=TOL,(name,'top hit',h);rim.append(o)
  d=np.array([np.cos(theta),0,-np.sin(theta)]);o=np.array([0,.25,0]);h=hit(parts,o,d,1.)
  assert h and h[1]==name and abs(h[0]-.53*np.cos(np.pi/8))<=TOL,(name,'inner wall',h)
  removed=hit({n:t for n,t in parts.items() if n!=name},o,d,1.)
  assert removed is None;inner_walls.append({'wall':name,'origin':o.tolist(),'direction':d.tolist(),'distance_m':h[0]})
 return {'dimensions':dimensions,'pairs':pairs,'pair_and_datum_controls':controls,'interfaces':contacts,'interface_controls':joint_controls,'contact_triangle_removals':triangle_controls,'shape_controls':shape_controls,'all_parts_connected_to_grounded_base':sorted(reached),'cavity_floor_rays_removed_floor_and_lid_controls':cavity,'rim_first_hit_rays':rim,'inner_wall_rays_removed_segment_controls':inner_walls}
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();report=a.report.resolve()
 if not report.is_relative_to(R/'output/campground-fire-pit') or report==a.model.resolve() or report.exists():raise ValueError('new owned JSON report required')
 result={'passed':False,'model':str(a.model),'script_sha256':sha(__file__),'dependency_hashes':{n:sha(R/n) for n in DEPS},'limitations':['Static artistic mineral ring, not heat/fire safety, load, engineering, functioning cooking, engine/runtime or human aesthetic acceptance.','Cavity/inner walls sampled with finite rays against whole assembly. Shape/footprint/pairs checked separately.','Two analytical factor materials, no mineral texture scans or maps.']}
 try:
  digest=sha(a.model);result['sha256']=digest;audit=pods.road.RoadAudit(a.model);resource=audit.run();assert not resource['errors'] and not resource['warnings'],resource
  attr=[]
  def valid(v):return np.all(np.isfinite(v)) and np.all(abs(np.linalg.norm(v[:,:3],axis=1)-1)<=ATTR_TOL)
  for m in audit.doc['meshes']:
   for prim in m['primitives']:
    for name in ['NORMAL','TANGENT']:
     v=np.asarray(audit.accessor(prim['attributes'][name])[1],float);assert valid(v),(m.get('name'),name)
     bad=v.copy();bad[:,:3]*=2;assert not valid(bad)
     attr.append({'mesh':m.get('name'),'attribute':name,'max_length_error':float(np.max(abs(np.linalg.norm(v[:,:3],axis=1)-1))),'dimensionless_tolerance':ATTR_TOL})
  parts,dots=pods.extract(audit);assert min(dots.values())>1-1e-6;result.update(verify(parts));result['normal_min_dot']=dots;result['normal_winding_corners']=sum(len(t)*3 for t in parts.values());result['original_attributes']=attr;result['material_assignments']=materials(audit.doc);mc=[]
  for i,mat in enumerate(audit.doc['materials']):
   for field in ['baseColorFactor','metallicFactor','roughnessFactor']:
    doc=copy.deepcopy(audit.doc);p=doc['materials'][i]['pbrMetallicRoughness'];p[field]=[.99,.99,.99,1] if field=='baseColorFactor' else .99
    try:materials(doc)
    except AssertionError:mc.append([mat['name'],field])
    else:raise AssertionError('material mutation accepted')
  for node in audit.doc['nodes']:
   if 'mesh' not in node:continue
   doc=copy.deepcopy(audit.doc);p=doc['meshes'][node['mesh']]['primitives'][0];p['material']=1-p['material']
   try:materials(doc)
   except AssertionError:mc.append([node['name'],'consumed_slot'])
   else:raise AssertionError('wrong material slot accepted')
  result['material_controls']=mc;assert sha(a.model)==digest;result['passed']=True
 except Exception as e:result['error']=repr(e)
 report.parent.mkdir(parents=True,exist_ok=True)
 with report.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
 print('PASS' if result['passed'] else 'FAIL',str(report),result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
