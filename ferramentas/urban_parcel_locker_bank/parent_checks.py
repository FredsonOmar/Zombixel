"""Independent completion checks on exact exported locker triangles, no model writes."""
from pathlib import Path
import hashlib,json,sys,itertools
import numpy as np
import geometry as g
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/urban-parcel-locker-bank'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 model=Path(sys.argv[1]);report=Path(sys.argv[2]);meshes=g.court.load_triangles(model);base=g.validate(meshes);assert base['passed'],base['errors']
 info={n:g.court.box_info(t,g.TOL)[:2] for n,t in meshes.items()};checks={};controls={};interfaces=[]
 for name,t in meshes.items():
  lo,hi=info[name];p=t.reshape(-1,3)
  checks['eight_corners_'+name]=len(set(map(tuple,np.round((p-lo)/(hi-lo)).astype(int))))==8 and bool(np.all(np.minimum(abs(p-lo),abs(p-hi))<=g.TOL))
 # Mandatory frame relations independent of discovering an arbitrary connected graph.
 jobs=[('left','plinth',1,1),('right','plinth',1,1),('bottom','plinth',1,1),('back','bottom',1,1),('back','top',1,-1),('bottom','left',0,1),('bottom','right',0,-1),('top','left',0,1),('top','right',0,-1),('back','left',0,1),('back','right',0,-1)]
 for d in g.DOORS:
  jobs.extend([(d,'back',2,1),('pull_'+d[5:],d,2,1),('pad_'+d[5:],d,2,1)])
 for a,b,axis,sign in jobs:
  key=a+'__'+b
  ok=g.court.contact(meshes[a],meshes[b],axis,sign,g.TOL);checks['contact_'+key]=ok
  interfaces.append({'part':a,'support':b,'axis':axis,'sign':sign,'full_footprint':True,'passed':ok})
  for label,delta in [('raised',.002),('buried',-.002)]:
   t=meshes[a].copy();t[:,:,axis]+=sign*delta
   controls[key+'_'+label+'_2mm']=not g.court.contact(t,meshes[b],axis,sign,g.TOL)
  remaining={k:v for k,v in meshes.items() if k!=b};controls[key+'_support_removed']=not(b in remaining and g.court.contact(remaining[a],remaining[b],axis,sign,g.TOL))
 alltri=np.concatenate(list(meshes.values()));doorhits=[]
 for d in g.DOORS:
  lo,hi=info[d];p=(lo+hi)/2
  # Sample front-face hits from inside the door to outside its front face;
  # exclude the backing contact plane, which must remain hit after door removal.
  hit=g.court.finite_hit(alltri,2,p,lo[2]+.001,hi[2]+.002,g.TOL)
  own=g.court.finite_hit(meshes[d],2,p,lo[2]+.001,hi[2]+.002,g.TOL)
  checks['positive_door_center_'+d]=hit and own
  doorhits.append({'door':d,'point':p.tolist(),'whole_assembly_hit':hit,'door_only_hit':own})
  removed=np.concatenate([v for n,v in meshes.items() if n!=d])
  controls['missing_door_hit_'+d]=not g.court.finite_hit(removed,2,p,lo[2]+.001,hi[2]+.002,g.TOL)
 # Exercise the SAME complete validator with actual candidate mutations too.
 def mutation(name,fn):
  m={n:t.copy() for n,t in meshes.items()};fn(m);r=g.validate(m);controls[name]=not r['passed']
 for side in ('left','right'):
  mutation('missing_'+side,lambda m,side=side:m.pop(side))
 for label,delta in [('raised',.002),('buried',-.002)]:
  mutation('whole_assembly_'+label,lambda m,delta=delta:[t.__iadd__(np.array([0,delta,0])) for t in m.values()])
  mutation('door_with_hardware_'+label,lambda m,delta=delta:[m[n].__iadd__(np.array([0,0,delta])) for n in ('door_0_0','pull_0_0','pad_0_0')])
 mutation('pad_duplicated',lambda m:m.__setitem__('pad_0_1',m['pad_0_0'].copy()))
 mutation('pull_detached',lambda m:m['pull_0_0'].__iadd__(np.array([0,0,.002])))
 mutation('door_missing',lambda m:m.pop('door_0_0'))
 for name in ('pad_0_0','door_0_0'):
  try:g.court.box_info(np.concatenate((meshes[name],meshes[name][:1])),g.TOL)
  except ValueError:controls['duplicate_face_'+name]=True
  else:controls['duplicate_face_'+name]=False
 r={'passed':all(checks.values()) and all(controls.values()) and base['passed'],'sha256':sha(model),'model':str(model),'base_audit':base,'checks':checks,'negative_controls':controls,'mandatory_interfaces':interfaces,'door_center_hits':doorhits,'dependencies':{p:sha(ROOT/p) for p in ['ferramentas/urban_parcel_locker_bank/parent_checks.py','ferramentas/urban_parcel_locker_bank/geometry.py','ferramentas/outdoor_volleyball_court/geometry.py','ferramentas/rural_livestock_loading_ramp/geometry.py']},'limitations':['Proved axis-aligned boxes and full-footprint contacts, no engineering or load certification.','Backing is solid; seams are relief gaps, not through-openings or compartment interiors.','Ferragens são blocos cosméticos, não alças vazadas em U.']}
 report.write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf8');print(json.dumps({'passed':r['passed'],'checks':len(checks),'controls':len(controls),'interfaces':len(interfaces),'failed_checks':[k for k,v in checks.items() if not v],'failed_controls':[k for k,v in controls.items() if not v]},indent=2));return 0 if r['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
