"""Explicit offline five-box balance-beam acceptance: MODEL --report REPORT.
Artistic dimensions, finite static tests; never a safety or runtime certificate.
"""
from pathlib import Path
import argparse,copy,hashlib,importlib.util,itertools,json,sys
import numpy as np
R=Path(__file__).resolve().parents[2];TOL=1e-5;ATTRIBUTE_TOL=1e-4
DEPS=['ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/roadside_return_point/audit.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/hospital_laboratory/audit.py']
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):
 s=importlib.util.spec_from_file_location('balancebeam_qa_'+Path(p).stem,R/p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
shower=load(DEPS[0]);pods=shower.pods;clip=pods.clipper
# Independent glTF world Y-up contract, not read from candidate inventory.
BOUNDS={'Beam':np.array([[-1.6,.33,-.10],[1.6,.45,.10]]),'LeftLeg':np.array([[-1.13,.07,-.08],[-.97,.33,.08]]),'RightLeg':np.array([[.97,.07,-.08],[1.13,.33,.08]]),'LeftPad':np.array([[-1.26,0,-.25],[-.84,.07,.25]]),'RightPad':np.array([[.84,0,-.25],[1.26,.07,.25]])}
JOINTS=[('LeftPad','LeftLeg','LeftLeg',.07),('LeftLeg','Beam','LeftLeg',.33),('RightPad','RightLeg','RightLeg',.07),('RightLeg','Beam','RightLeg',.33)]
def shape_contract(parts):
 assert set(parts)==set(BOUNDS),('exact semantic inventory',sorted(parts))
 for name,tri in parts.items():
  shower.box_proof(tri);actual=np.array(pods.bounds(tri));assert np.max(abs(actual-BOUNDS[name]))<=TOL,(name,'nominal artistic bounds',actual.tolist())
  edges={}
  for t in tri:
   verts=[tuple(np.round(v,7)) for v in t]
   for a,b in zip(verts,verts[1:]+verts[:1]):edges.setdefault(tuple(sorted((a,b))),[]).append((a,b))
  assert all(len(v)==2 and v[0]==v[1][::-1] for v in edges.values()),(name,'closed oriented edges')
  pods.shape(tri)
 return {n:{'min':pods.bounds(t)[0].tolist(),'max':pods.bounds(t)[1].tolist(),'triangles':len(t)} for n,t in parts.items()}
def face(t,y,sign):
 return t[(np.max(abs(t[:,:,1]-y),axis=1)<=TOL)&(pods.normals(t)[:,1]*sign>1-1e-7)]
def joint_observer(parts,joint):
 a,b,foot,y=joint
 if a not in parts or b not in parts:return {'passed':False,'reason':'missing piece'}
 # Both planes must remain at their nominal world location as well as each
 # other, so coordinated displacement cannot masquerade as correct support.
 A=face(parts[a],y,1);B=face(parts[b],y,-1)
 if not len(A) or not len(B):return {'passed':False,'reason':'missing nominal opposing face'}
 lo,hi=BOUNDS[foot][:,[0,2]];poly=np.array([[lo[0],lo[1]],[hi[0],lo[1]],[hi[0],hi[1]],[lo[0],hi[1]]]);required=float(np.prod(hi-lo));allowance=float(2*np.sum(hi-lo)*TOL)
 regions=[[float(clip.projected_overlap(t[:,[0,2]],poly)) for t in F] for F in [A,B]]
 coverage=[sum(x) for x in regions]
 # Pairwise mutual coverage also required, in addition to independent nominal
 # containment on both faces. Shape proof separately excludes duplicated faces.
 mutual=sum(clip.projected_overlap(u[:,[0,2]],v[:,[0,2]]) for u in A for v in B)
 gap=float(B[:,:,1].mean()-A[:,:,1].mean())
 ok=all(abs(v-required)<=allowance for v in coverage) and abs(mutual-required)<=allowance and abs(gap)<=TOL
 return {'passed':bool(ok),'a':a,'b':b,'plane_y_m':y,'required_area_m2':required,'covered_m2':coverage,'mutual_area_m2':mutual,'signed_gap_m':gap,'area_tolerance_m2':allowance,'fixed_nominal_footprint':poly.tolist()}
def coplanar(A,B):
 alo,ahi=pods.bounds(A);blo,bhi=pods.bounds(B);bad=[]
 for axis in range(3):
  keep=[i for i in range(3) if i!=axis];widths=np.minimum(ahi[keep],bhi[keep])-np.maximum(alo[keep],blo[keep])
  for side in [0,1]:
   if abs([alo,ahi][side][axis]-[blo,bhi][side][axis])<=TOL and np.all(widths>TOL):bad.append({'axis':axis,'side':side,'projected_widths_m':widths.tolist()})
 return bad
MATERIALS={'wood_colour':([.29,.19,.115,1],0.,.78),'metal':([.09,.10,.105,1],.65,.6),'mineral':([.30,.31,.29,1],0.,.9)}
def material_observer(doc):
 assert len(doc['materials'])==3 and not doc.get('images') and not doc.get('textures')
 result={}
 for node in doc['nodes']:
  if 'mesh' not in node:continue
  name=node['name'];want='wood_colour' if name=='Beam' else 'metal' if name.endswith('Leg') else 'mineral'
  ps=doc['meshes'][node['mesh']]['primitives'];assert len(ps)==1
  mat=doc['materials'][ps[0]['material']];assert mat['name']==want
  p=mat['pbrMetallicRoughness'];c,m,r=MATERIALS[want]
  assert np.allclose(p['baseColorFactor'],c,rtol=0,atol=1e-5) and abs(p['metallicFactor']-m)<1e-5 and abs(p['roughnessFactor']-r)<1e-5
  assert not any('Texture' in k for k in p)
  result[name]=want
 assert set(result)==set(BOUNDS)
 return result
def datum(parts):return all(n in parts and abs(pods.bounds(parts[n])[0][1])<=TOL for n in ['LeftPad','RightPad'])
def hit(parts,origin,direction,length):
 o=np.array(origin,float);d=np.array(direction,float)
 hits=[(float(v),name) for name,t in parts.items() for v in pods.roof.ray_hits(t,o,d) if 1e-8<v<=length]
 return min(hits) if hits else None
def verify(parts):
 dimensions=shape_contract(parts);shapes={n:pods.shape(t) for n,t in parts.items()};pairs=[];controls=[]
 for a,b in itertools.combinations(sorted(parts),2):
  depth=pods.sat(shapes[a],shapes[b]);assert depth<=TOL,(a,b,'volume penetration',depth)
  assert not coplanar(parts[a],parts[b]),(a,b,'exterior coplanarity')
  pairs.append({'a':a,'b':b,'minimum_sat_overlap_m':depth,'same_facing_projected_edge_check':True})
 for name,t in parts.items():
  assert coplanar(t,t) and coplanar(t,t+[.005,0,0]);assert pods.sat(shapes[name],shapes[name])>TOL
  assert pods.sat(shapes[name],pods.shape(t+[.005,0,0]))>TOL
  assert not coplanar(t,t+[10,0,0]);controls.extend([[name,'duplicate'],[name,'partial_overlap'],[name,'separated']])
 joints=[];joint_controls=[];removed_triangles=[]
 for j in JOINTS:
  a,b,foot,y=j;c=joint_observer(parts,j);assert c['passed'],c;joints.append(c)
  for removed in [a,b]:
   changed={n:t for n,t in parts.items() if n!=removed};assert not joint_observer(changed,j)['passed'];joint_controls.append([a,b,'removed',removed])
  for d in [-.002,.002]:
   changed={**parts,b:parts[b]+[0,d,0]};assert not joint_observer(changed,j)['passed'];joint_controls.append([a,b,'normal_gap_or_penetration',d])
  # Move the upper piece so exactly a fraction of the original leg footprint
  # remains supported, including when the upper piece is the long beam.
  ax=0;alo,ahi=BOUNDS[a];blo,bhi=BOUNDS[b];shift=ahi[ax]-blo[ax]-.04
  changed={**parts,b:parts[b]+[shift,0,0]};trial=joint_observer(changed,j)
  assert not trial['passed'] and 0<trial.get('mutual_area_m2',0)<c['required_area_m2']-c['area_tolerance_m2'],(j,'partial must retain positive but insufficient coverage',trial)
  joint_controls.append([a,b,'positive_insufficient',trial['mutual_area_m2']])
  poly=np.array(c['fixed_nominal_footprint'])
  for name,sign in [(a,1),(b,-1)]:
   t=parts[name];ns=pods.normals(t);indices=np.where((np.max(abs(t[:,:,1]-y),axis=1)<=TOL)&(ns[:,1]*sign>1-1e-7))[0]
   for idx in indices:
    contribution=clip.projected_overlap(t[idx][:,[0,2]],poly)
    if contribution<=c['area_tolerance_m2']:continue
    changed={**parts,name:np.delete(t,idx,axis=0)};assert not joint_observer(changed,j)['passed'],(a,b,name,int(idx),'missing contact triangle accepted')
    removed_triangles.append({'a':a,'b':b,'piece':name,'triangle':int(idx),'contributing_area_m2':contribution})
 assert datum(parts)
 for n in ['LeftPad','RightPad']:
  assert not datum({k:t for k,t in parts.items() if k!=n});controls.append([n,'datum_removed'])
  for d in [-.002,.002]:assert not datum({**parts,n:parts[n]+[0,d,0]});controls.append([n,'datum_offset',d])
 for d in [-.002,.002]:assert not datum({n:t+[0,d,0] for n,t in parts.items()});controls.append(['assembly','datum_offset',d])
 reached={'LeftPad','RightPad'}
 while True:
  update=reached|{n for a,b,*_ in JOINTS for n in [a,b] if a in reached or b in reached}
  if update==reached:break
  reached=update
 assert reached==set(parts)
 # Shape mutations go through the same complete shape observer.
 shape_controls=[]
 for name,t in parts.items():
  center=t.reshape(-1,3).mean(0)
  for label,new in [('offset',t+[.003,0,0]),('height',(t-center)*[1,1.02,1]+center),('width',(t-center)*[1.02,1,1]+center)]:
   try:shape_contract({**parts,name:new})
   except AssertionError:shape_controls.append([name,label])
   else:raise AssertionError('incorrect shape accepted')
 # Verify first hit along the entire upper walking surface, including both
 # ends and overhangs; missing beam and raised beam are separate controls.
 walking=[]
 for x,z in itertools.product(np.linspace(-1.59,1.59,13),[-.09,0,.09]):
  o=[float(x),.65,float(z)];h=hit(parts,o,[0,-1,0],.3);assert h and h[1]=='Beam' and abs(h[0]-.20)<=TOL
  assert (lambda m:m is None or m[1]!='Beam')(hit({n:t for n,t in parts.items() if n!='Beam'},o,[0,-1,0],.3))
  raised=hit({**parts,'Beam':parts['Beam']+[0,.002,0]},o,[0,-1,0],.3);assert raised and abs(raised[0]-.20)>TOL
  walking.append(o)
 # Between the legs and below overhangs, horizontal segments cover full
 # object depth and include blocker controls without excluding any assembly.
 free=[]
 for x,y in itertools.product([-.70,-.35,0,.35,.70],[.12,.22,.30]):free.append(([x,y,.40],[0,0,-1],.80))
 for x,y in itertools.product([-1.45,1.45],[.12,.22,.30]):free.append(([x,y,.40],[0,0,-1],.80))
 for o,d,L in free:
  assert hit(parts,o,d,L) is None,('obstructed finite segment',o)
  p=np.array(o)+np.array(d)*(L/2);blocker=np.array([[p+[-.02,-.02,0],p+[.02,-.02,0],p+[0,.04,0]]]);assert hit({**parts,'synthetic_blocker':blocker},o,d,L)[1]=='synthetic_blocker'
 return {'artistic_bounds_m':dimensions,'pairs':pairs,'pair_and_datum_controls':controls,'interfaces':joints,'interface_controls':joint_controls,'contact_triangle_removals':removed_triangles,'shape_controls':shape_controls,'all_parts_connected_to_grounded_pads':sorted(reached),'walking_top_first_hit_rays':walking,'free_segments':[{'origin':o,'direction':d,'length_m':L,'blocker_detected':True} for o,d,L in free]}
def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 report=a.report.resolve();out=(R/'output/playground-balance-beam').resolve()
 if not report.is_relative_to(out) or report==a.model.resolve() or report.exists():raise ValueError('report must be new owned output distinct from model')
 result={'passed':False,'model':str(a.model),'script_sha256':sha(__file__),'dependency_hashes':{n:sha(R/n) for n in DEPS},'limitations':['Artistic five-box static resource; not child safety, load, sport, navigation, collision, engine, photorealism or aesthetic acceptance.','Finite walking-surface rays and free segments only, not swept-body testing.','Wood-coloured analytical material is not wood image texture.']}
 try:
  digest=sha(a.model);result['sha256']=digest;audit=pods.road.RoadAudit(a.model);resource=audit.run();assert not resource['errors'] and not resource['warnings'],resource
  attributes=[]
  def attr_ok(v):return np.all(np.isfinite(v)) and np.all(abs(np.linalg.norm(v[:,:3],axis=1)-1)<=ATTRIBUTE_TOL)
  for mesh in audit.doc['meshes']:
   for primitive in mesh['primitives']:
    for name in ['NORMAL','TANGENT']:
     v=np.asarray(audit.accessor(primitive['attributes'][name])[1],float);assert attr_ok(v)
     changed=v.copy();changed[:,:3]*=2;assert not attr_ok(changed)
     attributes.append({'mesh':mesh.get('name'),'attribute':name,'max_length_error':float(np.max(abs(np.linalg.norm(v[:,:3],axis=1)-1))),'dimensionless_tolerance':ATTRIBUTE_TOL})
  parts,dots=pods.extract(audit);assert min(dots.values())>1-1e-6;result.update(verify(parts));result['original_attributes']=attributes;result['normal_winding_min_dot']=dots;result['normal_winding_corners']=sum(len(t)*3 for t in parts.values());result['material_assignments']=material_observer(audit.doc)
  mc=[]
  for i,m in enumerate(audit.doc['materials']):
   for field in ['baseColorFactor','roughnessFactor','metallicFactor']:
    doc=copy.deepcopy(audit.doc);pbr=doc['materials'][i]['pbrMetallicRoughness'];pbr[field]=[.99,.99,.99,1] if field=='baseColorFactor' else .99
    try:material_observer(doc)
    except AssertionError:mc.append([m['name'],field])
    else:raise AssertionError('bad material accepted')
  for node in audit.doc['nodes']:
   if 'mesh' not in node:continue
   doc=copy.deepcopy(audit.doc);prim=doc['meshes'][node['mesh']]['primitives'][0];prim['material']=(prim['material']+1)%3
   try:material_observer(doc)
   except AssertionError:mc.append([node['name'],'consumed_slot'])
   else:raise AssertionError('wrong consumed material accepted')
  result['material_controls']=mc;assert sha(a.model)==digest;result['passed']=True
 except Exception as e:result['error']=repr(e)
 report.parent.mkdir(parents=True,exist_ok=True)
 with report.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
 print('PASS' if result['passed'] else 'FAIL',str(report),result.get('error',''));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
