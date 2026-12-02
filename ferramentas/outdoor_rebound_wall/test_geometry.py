"""Finite static rebound-wall resource acceptance. Explicit MODEL --report REPORT."""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,itertools,json,sys
import numpy as np
R=Path(__file__).resolve().parents[2];TOL=1e-5;ATTR_TOL=1e-4
DEPS=['ferramentas/campground_fire_pit/test_geometry.py','ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
s=importlib.util.spec_from_file_location('reboundwall_planar',R/DEPS[0]);F=importlib.util.module_from_spec(s);s.loader.exec_module(F);pods=F.pods;clip=F.clip
BOXES={'Slab':np.array([[-2.2,0,-.95],[2.2,.10,.45]]),'WallLower':np.array([[-2,.10,-.12],[2,1.,.12]]),'WallStripe':np.array([[-2,1.,-.12],[2,1.10,.12]]),'WallUpper':np.array([[-2,1.10,-.12],[2,2.70,.12]])}
EXPECTED={name:np.array(list(itertools.product(*zip(lo,hi)))) for name,(lo,hi) in BOXES.items()}
for name,a,b in [('ButtressLeft',-1.44,-1.26),('ButtressRight',1.26,1.44)]:EXPECTED[name]=np.array([[x,z,-y] for x in [a,b] for y,z in [[.12,.10],[.85,.10],[.12,1.80]]])
def rect_horizontal(x0,x1,z0,z1,y):return np.array([[x0,y,z0],[x1,y,z0],[x1,y,z1],[x0,y,z1]])
def rect_vertical(x0,x1,y0,y1,z):return np.array([[x0,y0,z],[x1,y0,z],[x1,y1,z],[x0,y1,z]])
JOINTS=[('Slab','WallLower',np.array([0.,1.,0.]),rect_horizontal(-2,2,-.12,.12,.10)),('WallLower','WallStripe',np.array([0.,1.,0.]),rect_horizontal(-2,2,-.12,.12,1.)),('WallStripe','WallUpper',np.array([0.,1.,0.]),rect_horizontal(-2,2,-.12,.12,1.10))]
for name,a,b in [('ButtressLeft',-1.44,-1.26),('ButtressRight',1.26,1.44)]:
 JOINTS.append(('Slab',name,np.array([0.,1.,0.]),rect_horizontal(a,b,-.85,-.12,.10)))
 for wall,y0,y1 in [('WallLower',.10,1.),('WallStripe',1.,1.10),('WallUpper',1.10,1.80)]:JOINTS.append((wall,name,np.array([0.,0.,-1.]),rect_vertical(a,b,y0,y1,-.12)))
def shapes(parts):
 assert set(parts)==set(EXPECTED),('semantic inventory',sorted(parts));out={}
 for name,t in parts.items():
  v=np.unique(np.round(t.reshape(-1,3),7),axis=0);nominal=EXPECTED[name];D=np.linalg.norm(v[:,None,:]-nominal[None,:,:],axis=2)
  assert len(v)==len(nominal) and len(t)==(12 if name in BOXES else 8) and D.min(0).max()<=TOL and D.min(1).max()<=TOL,(name,'fixed nominal vertices')
  if name in BOXES:F.shower.box_proof(t)
  edges={}
  for tri in t:
   pts=[tuple(np.round(x,7)) for x in tri]
   for a,b in zip(pts,pts[1:]+pts[:1]):edges.setdefault(tuple(sorted((a,b))),[]).append((a,b))
  assert all(len(v)==2 and v[0]==v[1][::-1] for v in edges.values()),(name,'closed oriented edges')
  out[name]=pods.shape(t)
 return out
def materials(doc):
 factors={'slab':([.16,.18,.16,1],0.,.94),'wall':([.32,.37,.33,1],0.,.9),'stripe':([.70,.68,.53,1],0.,.9)}
 assert len(doc['materials'])==3 and not doc.get('images') and not doc.get('textures');result={}
 for node in doc['nodes']:
  if 'mesh' not in node:continue
  name=node['name'];want='slab' if name=='Slab' else 'stripe' if name=='WallStripe' else 'wall';ps=doc['meshes'][node['mesh']]['primitives'];assert len(ps)==1
  mat=doc['materials'][ps[0]['material']];assert mat['name']==want
  p=mat['pbrMetallicRoughness'];c,m,r=factors[want]
  assert np.allclose(p['baseColorFactor'],c,atol=1e-5,rtol=0) and abs(p['metallicFactor']-m)<1e-5 and abs(p['roughnessFactor']-r)<1e-5
  assert not any('Texture' in k for k in p);result[name]=want
 assert set(result)==set(EXPECTED);return result
def datum(parts):
 if 'Slab' not in parts:return False
 t=parts['Slab'];ids=t[(np.max(abs(t[:,:,1]),axis=1)<=TOL)&(pods.normals(t)[:,1]<-1+1e-7)];coverage=sum(clip.area3(tri) for tri in ids)
 return abs(pods.bounds(t)[0][1])<=TOL and abs(coverage-4.4*1.4)<=2*(4.4+1.4)*TOL

def verify(parts):
 ss=shapes(parts);pairs=[];pc=[]
 for a,b in itertools.combinations(sorted(parts),2):
  depth=pods.sat(ss[a],ss[b]);assert depth<=TOL,(a,b,'overlap',depth)
  assert not F.coplanar(parts[a],parts[b]),(a,b,'same-facing coplanarity')
  pairs.append({'a':a,'b':b,'sat_min_overlap_m':depth,'coplanarity_checked':True})
 for name in ['Slab','WallStripe','ButtressLeft']:
  t=parts[name];assert pods.sat(ss[name],ss[name])>TOL and F.coplanar(t,t)
  shifted=t+[.003,0,0];assert pods.sat(ss[name],pods.shape(shifted))>TOL and F.coplanar(t,shifted)
  assert not F.coplanar(t,t+[10,0,0]);pc.extend([[name,'duplicate'],[name,'partial_overlap'],[name,'separated']])
 contacts=[];jc=[];tc=[]
 for joint in JOINTS:
  a,b,n,poly=joint;c=F.joint_observer(parts,joint);assert c['passed'],(a,b,c);contacts.append(c)
  for removed in [a,b]:
   assert not F.joint_observer({k:t for k,t in parts.items() if k!=removed},joint)['passed'];jc.append([a,b,'removed',removed])
  for d in [-.002,.002]:
   assert not F.joint_observer({**parts,b:parts[b]+n*d},joint)['passed'];jc.append([a,b,'normal_offset',d])
  # Tangent shift keeps positive but incomplete NOMINAL assembly footprint;
  # it does not necessarily remove all physical support on a larger slab.
  shift=.08 if b.startswith('Buttress') else .30;trial=F.joint_observer({**parts,b:parts[b]+[shift,0,0]},joint)
  assert not trial['passed'] and 0<trial.get('mutual_nominal_area_m2',0)<c['required_area_m2']-c['area_tolerance_m2'],(a,b,'positive nominal partial',trial)
  jc.append([a,b,'positive_insufficient_nominal_footprint',trial['mutual_nominal_area_m2']])
  for side,name in enumerate([a,b]):
   for idx in c['contributing_triangle_indices'][side]:
    assert not F.joint_observer({**parts,name:np.delete(parts[name],idx,axis=0)},joint)['passed'];tc.append([a,b,name,idx])
 # Each buttress requires all three wall patches, not just slab connectivity.
 assert len(contacts)==11
 reached={'Slab'}
 while True:
  update=reached|{n for a,b,*_ in JOINTS for n in [a,b] if a in reached or b in reached}
  if update==reached:break
  reached=update
 assert reached==set(parts) and datum(parts)
 dc=[]
 assert not datum({n:t for n,t in parts.items() if n!='Slab'});dc.append(['Slab','removed'])
 for d in [-.002,.002]:
  assert not datum({**parts,'Slab':parts['Slab']+[0,d,0]});assert not datum({n:t+[0,d,0] for n,t in parts.items()});dc.extend([['Slab','offset',d],['assembly','offset',d]])
 t=parts['Slab'];indices=np.where((np.max(abs(t[:,:,1]),axis=1)<=TOL)&(pods.normals(t)[:,1]<-1+1e-7))[0]
 for idx in indices:assert not datum({**parts,'Slab':np.delete(t,idx,axis=0)});dc.append(['Slab','bottom_triangle_removed',int(idx)])
 sc=[]
 for name,t in parts.items():
  center=t.reshape(-1,3).mean(0)
  for label,bad in [('offset',t+[.003,0,0]),('height',(t-center)*[1,1.02,1]+center),('depth',(t-center)*[1,1,1.02]+center)]:
   try:shapes({**parts,name:bad})
   except AssertionError:sc.append([name,label])
   else:raise AssertionError('incorrect shape accepted')
 # Complete frontal panel sampled through all three regions, front is +Z.
 panel=[]
 for x,y in itertools.product(np.linspace(-1.98,1.98,13),[.12,.35,.70,.98,1.02,1.05,1.08,1.12,1.50,2.,2.68]):
  want='WallLower' if y<1 else 'WallStripe' if y<1.10 else 'WallUpper';o=[float(x),y,.50];h=F.hit(parts,o,[0,0,-1],.80)
  assert h and h[1]==want and abs(h[0]-.38)<=TOL,(o,want,h)
  removed=F.hit({n:t for n,t in parts.items() if n!=want},o,[0,0,-1],.38+TOL);assert removed is None
  block=np.array([[[x-.01,y-.01,.25],[x+.01,y-.01,.25],[x,y+.02,.25]]]);assert F.hit({**parts,'synthetic_front_obstruction':block},o,[0,0,-1],.8)[1]=='synthetic_front_obstruction'
  panel.append({'origin':o,'piece':want,'front_z_m':.12,'removed_and_obstruction_controls':True})
 # Sloped rear support surfaces at center of each buttress.
 slopes=[]
 for name,cx in [('ButtressLeft',-1.35),('ButtressRight',1.35)]:
  for source_y in [.20,.40,.60,.78]:
   expected=1.80-(source_y-.12)*1.70/.73;o=[cx,2.1,-source_y];h=F.hit(parts,o,[0,-1,0],2.1)
   assert h and h[1]==name and abs(o[1]-h[0]-expected)<=TOL,(name,source_y,h)
   assert F.hit({n:t for n,t in parts.items() if n!=name},o,[0,-1,0],2.1)[1]=='Slab';slopes.append({'buttress':name,'origin':o,'expected_slope_y_m':expected})
 # Finite front approach and rear-between-buttress segments, all assembly.
 free=[]
 for x,y in itertools.product([-1.8,-.8,0,.8,1.8],[.25,1.05,2.2]):free.append(([x,y,1.],[0,0,-1],.75))
 for x,y in itertools.product([-.5,0,.5],[.3,.8,1.4]):free.append(([x,y,-.90],[0,0,1],.65))
 for o,d,L in free:
  assert F.hit(parts,o,d,L) is None,(o,'clear segment blocked')
  p=np.array(o)+np.array(d)*L/2;block=np.array([[p+[-.02,-.02,0],p+[.02,-.02,0],p+[0,.04,0]]]);assert F.hit({**parts,'synthetic_blocker':block},o,d,L)[1]=='synthetic_blocker'
 return {'pairs':pairs,'pair_controls':pc,'interfaces':contacts,'interface_controls':jc,'contact_triangle_removals':tc,'datum_controls':dc,'shape_controls':sc,'all_parts_connected_to_slab':sorted(reached),'front_first_hit_removed_obstruction_rays':panel,'buttress_slope_first_hit_removed_rays':slopes,'finite_clear_segments':[{'origin':o,'direction':d,'length_m':L,'blocker_detected':True} for o,d,L in free]}
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args();report=a.report.resolve()
 if not report.is_relative_to(R/'output/outdoor-rebound-wall') or report==a.model.resolve() or report.exists():raise ValueError('new owned report required')
 result={'passed':False,'model':str(a.model),'script_sha256':sha(__file__),'dependency_hashes':{n:sha(R/n) for n in DEPS},'limitations':['Static original artistic geometry, not sport/structural/collision/safety/engine or human appearance certification.','Partial-footprint mutations measure nominal assembly-region loss separately from physical support on larger slab.','Finite frontal/slope rays and free segments not a swept-body or physical ball-rebound test.','Three scalar analytical materials, no mineral maps/scans.']}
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
  parts,dots=pods.extract(audit);assert min(dots.values())>1-1e-6;result.update(verify(parts));result['normal_min_dot']=dots;result['normal_winding_corners']=sum(len(t)*3 for t in parts.values());result['original_attributes']=attr;result['material_assignments']=materials(audit.doc);mc=[]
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
   else:raise AssertionError('wrong material slot accepted')
  result['material_controls']=mc;assert sha(a.model)==digest;result['passed']=True
 except Exception as e:result['error']=repr(e)
 report.parent.mkdir(parents=True,exist_ok=True)
 with report.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
 print('PASS' if result['passed'] else 'FAIL',str(report),result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
