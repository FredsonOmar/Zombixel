"""Supplement on unchanged GLB: head orientation/material, normals, finite space."""
from pathlib import Path
import argparse,hashlib,importlib.util,json
import numpy as np
T=Path(__file__).resolve().parent;R=T.parents[1]
HELPERS=['ferramentas/public_outdoor_shower/test_geometry.py','ferramentas/playground_stepping_pods/test_geometry.py','ferramentas/park_drinking_fountain/validate_supports.py','ferramentas/plaza_clock_tower/roof_check.py','ferramentas/roadside_return_point/audit.py','ferramentas/hospital_laboratory/audit.py']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
 s=importlib.util.spec_from_file_location('shower_supp',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
G=load(T/'test_geometry.py')
def heads_and_knobs(parts):
 for name in ['Head_L','Head_R','Knob_L','Knob_R']:
  lo,hi=G.pods.bounds(parts[name]);assert np.max(np.abs(np.array([lo,hi])-G.BOUNDS[name]))<G.TOL,(name,'recipe location')
  G.cylinder_proof(parts[name],name)
 for name in ['Head_L','Head_R']:
  t=parts[name];height=G.BOUNDS[name][0][1];n=G.pods.normals(t)
  bottom=t[(np.max(np.abs(t[:,:,1]-height),axis=1)<G.TOL)&(n[:,1]<-.99999)]
  expected=32*.105**2*np.sin(2*np.pi/32)/2
  assert abs(sum(G.clip.area3(x) for x in bottom)-expected)<1e-6,(name,'downward face')
 return True

def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 result={'passed':False,'sha256':sha(a.model),'verification_script_sha256':sha(Path(__file__)),'dependency_hashes':{n:sha(R/n) for n in HELPERS}}
 try:
  audit=G.pods.road.RoadAudit(a.model);resource=audit.run();assert not resource['errors'] and not resource['warnings']
  parts,dots=G.pods.extract(audit);assert min(dots.values())>.99999;heads_and_knobs(parts)
  controls=[]
  for name in ['Head_L','Head_R','Knob_L','Knob_R']:
   for axis in range(3):
    delta=np.zeros(3);delta[axis]=.02;m=dict(parts);m[name]=parts[name]+delta
    try:heads_and_knobs(m)
    except AssertionError:controls.append([name,'moved',axis])
    else:raise AssertionError('wrong location accepted')
   c=np.mean(G.pods.bounds(parts[name]),axis=0);rotation=np.array([[1,0,0],[0,0,-1],[0,1,0]])
   m=dict(parts);m[name]=(parts[name]-c)@rotation.T+c
   try:heads_and_knobs(m)
   except AssertionError:controls.append([name,'rotated90'])
   else:raise AssertionError('wrong orientation accepted')
  # Exterior knobs are closed cylinders, not direction-bearing controls.
  # Head underside material must be the actual downward cap consumer.
  material_faces=[];doc=audit.doc
  for node in doc['nodes']:
   if node.get('name') not in ['Head_L','Head_R']:continue
   mesh=doc['meshes'][node['mesh']];found=0
   for prim in mesh['primitives']:
    mat=doc['materials'][prim['material']]
    if mat.get('name')!='Head underside':continue
    normals=np.asarray(audit.accessor(prim['attributes']['NORMAL'])[1],float)
    assert np.allclose(normals,[0,-1,0],atol=1e-5),('underside normal',node['name'])
    found+=1;material_faces.append({'head':node['name'],'material':mat['name'],'color':mat['pbrMetallicRoughness']['baseColorFactor']})
   assert found==1
  rays=[]
  for side in [-1,1]:
   for dx in [-.04,0,.04]:
    for z in [-.04,0,.04]:rays.append(([side*.48+dx,2.09,z],[0,-1,0],1.98))
   for y in [.5,1.2,1.9]:rays.append(([side*.1,y,0],[side,0,0],.25))
  for origin,direction,length in rays:
   assert G.clear_segment(parts,origin,direction,length),(origin,'blocked')
   mid=np.array(origin)+np.array(direction)*length/2
   u=np.array([.01,0,0]) if direction[1] else np.array([0,.01,0]);v=np.array([0,0,.01])
   blocker=np.array([[mid-u-v,mid+u-v,mid+2*v]])
   assert not G.clear_segment({**parts,'synthetic_blocker':blocker},origin,direction,length)
  result.update(passed=True,head_knob_location_orientation_controls=controls,downward_head_materials=material_faces,normal_min_dot=dots,normal_winding_corner_samples=sum(len(t)*3 for t in parts.values()),finite_clearance_rays=[{'origin':o,'direction':d,'length_m':l} for o,d,l in rays],blockers_rejected=len(rays),limitations=['24 finite segments are not full clearance volumes, human swept paths, collision or hydraulic/structural certification.','Heads are closed cosmetic downward disks; no flow/perforations or working controls.'])
 except Exception as e:result['error']=repr(e)
 a.report.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8');print('PASS' if result['passed'] else 'FAIL',result.get('error',result['sha256']));return 0 if result['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
