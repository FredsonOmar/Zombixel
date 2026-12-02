"""Validate actual exported stand triangles, not regenerated source meshes.
All geometry is measured after transforms, converted back to authored Z-up.
Proved complete axis boxes permit exact face rectangles; finite rays supplement.
"""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
import geometry as design
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/public-bicycle-repair-stand';TOL=2e-5
s=importlib.util.spec_from_file_location('repair_world_reader',ROOT/'ferramentas/outdoor_volleyball_court/geometry.py');reader=importlib.util.module_from_spec(s);s.loader.exec_module(reader)
REFERENCE={p['name']:p for p in design.pieces()}
ALLOWED={frozenset((a,b)) for a,b,axis in design.JOINTS}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(path):
 world=reader.load_triangles(path)
 return {name:np.stack((t[:,:,0],-t[:,:,2],t[:,:,1]),axis=-1) for name,t in world.items()}
def prove(t):
 lo,hi,volume=reader.box_info(t,TOL);p=t.reshape(-1,3)
 if len(set(map(tuple,np.round((p-lo)/(hi-lo)).astype(int))))!=8 or not np.all(np.minimum(abs(p-lo),abs(p-hi))<=TOL):raise ValueError('Not exactly eight box corners')
 return lo,hi,volume

def joint(a,b,axis,refa,refb):
 if a is None or b is None:return False
 alo,ahi,_=prove(a);blo,bhi,_=prove(b)
 sign=1 if abs(refa['min'][axis]-refb['max'][axis])<TOL else -1
 gap=alo[axis]-bhi[axis] if sign==1 else blo[axis]-ahi[axis]
 if abs(gap)>TOL:return False
 other=[k for k in range(3) if k!=axis]
 lo=np.maximum(refa['min'],refb['min']);hi=np.minimum(refa['max'],refb['max'])
 for k in other:
  if hi[k]-lo[k]<=TOL or max(alo[k],blo[k])>lo[k]+TOL or min(ahi[k],bhi[k])<hi[k]-TOL:return False
 # Independent surface intersections distributed over the fixed nominal interface.
 plane_a=alo[axis] if sign==1 else ahi[axis];plane_b=bhi[axis] if sign==1 else blo[axis]
 for u,v in itertools.product((.1,.5,.9),repeat=2):
  point=[lo[k]+f*(hi[k]-lo[k]) for k,f in zip(other,(u,v))]
  aa=reader.line_hits(a,*point,axis=axis);bb=reader.line_hits(b,*point,axis=axis)
  if not any(abs(h-plane_a)<=TOL for h in aa) or not any(abs(h-plane_b)<=TOL for h in bb):return False
 return True

def pairs(meshes):
 info={n:prove(t) for n,t in meshes.items()};volume=[];same=[];unexpected=[]
 for a,b in itertools.combinations(info,2):
  al,ah,_=info[a];bl,bh,_=info[b];overlap=np.minimum(ah,bh)-np.maximum(al,bl)
  if np.all(overlap>TOL):volume.append([a,b])
  for axis in range(3):
   if all(overlap[k]>TOL for k in range(3) if k!=axis):
    if abs(al[axis]-bl[axis])<=TOL or abs(ah[axis]-bh[axis])<=TOL:same.append([a,b,axis])
    if abs(al[axis]-bh[axis])<=TOL or abs(bl[axis]-ah[axis])<=TOL:
     if frozenset((a,b)) not in ALLOWED:unexpected.append([a,b,axis])
 return {'positive_volume':volume,'same_direction_coplanar':same,'unexpected_opposed_contacts':unexpected}

def ray(t,axis,p,start,end):return reader.finite_hit(t,axis,p,start,end,TOL)
def rays(meshes):
 alltri=np.concatenate(list(meshes.values()));records=[]
 # Usable tray cavity, rays start inside below rim top and terminate above it.
 for x,y in itertools.product(np.linspace(.335,.545,5),np.linspace(-.165,.165,5)):
  p=np.array([x,y,.79]);records.append({'role':'tray_open','point':p.tolist(),'axis':2,'start':.765,'end':.90,'expected_hit':False,'hit':ray(alltri,2,p,.765,.90)})
  records.append({'role':'tray_bottom','point':p.tolist(),'axis':2,'start':.735,'end':.765,'expected_hit':True,'hit':ray(alltri,2,p,.735,.765)})
 for name in ('rim_left','rim_right','rim_front','rim_back'):
  lo,hi,_=prove(meshes[name]);p=(lo+hi)/2
  records.append({'role':name,'point':p.tolist(),'axis':2,'start':.765,'end':.85,'expected_hit':True,'hit':ray(alltri,2,p,.765,.85)})
 # Between both upper arms/caps, excluding the rear crosshead.
 for x,y in itertools.product(np.linspace(-.15,.15,5),np.linspace(.12,.56,5)):
  p=np.array([x,y,1.35]);records.append({'role':'arms_gap','point':p.tolist(),'axis':2,'start':1.27,'end':1.43,'expected_hit':False,'hit':ray(alltri,2,p,1.27,1.43)})
 for name in ('arm_left','arm_right','cap_left','cap_right'):
  lo,hi,_=prove(meshes[name]);p=(lo+hi)/2;records.append({'role':name,'point':p.tolist(),'axis':2,'start':1.27,'end':1.43,'expected_hit':True,'hit':ray(alltri,2,p,1.27,1.43)})
 return records

def validate(meshes):
 errors=[];contacts=[]
 if set(meshes)!=set(REFERENCE):return {'passed':False,'errors':['Inventory mismatch']}
 try:
  boxes={n:prove(t) for n,t in meshes.items()};pair=pairs(meshes)
  if any(pair.values()):errors.append('Pair overlap or unlisted contact')
  if abs(boxes['foundation'][0][2])>TOL:errors.append('Foundation datum')
  for a,b,axis in design.JOINTS:
   ok=joint(meshes.get(a),meshes.get(b),axis,REFERENCE[a],REFERENCE[b]);contacts.append({'part':a,'support':b,'axis':axis,'passed':ok})
   if not ok:errors.append('Joint '+a+'/'+b)
  probes=rays(meshes)
  if any(p['hit']!=p['expected_hit'] for p in probes):errors.append('Cavity/arm ray result')
  return {'passed':not errors,'errors':errors,'boxes':{n:{'min':v[0].tolist(),'max':v[1].tolist(),'volume':v[2]} for n,v in boxes.items()},'pairs':pair,'contacts':contacts,'rays':probes}
 except (ValueError,KeyError,TypeError) as e:return {'passed':False,'errors':[str(e)]}

def main():
 model=Path(sys.argv[1]);report=Path(sys.argv[2]);m=read(model);base=validate(m);assert base['passed'],base['errors'];controls={}
 for a,b,axis in design.JOINTS:
  ra,rb=REFERENCE[a],REFERENCE[b];sign=1 if abs(ra['min'][axis]-rb['max'][axis])<TOL else -1;key=a+'/'+b
  for label,delta in [('raised',.002),('buried',-.002)]:
   moved=m[a].copy();moved[:,:,axis]+=sign*delta
   controls[key+' '+label]=not joint(moved,m[b],axis,ra,rb)
  controls[key+' removed support']=not joint(m[a],None,axis,ra,rb)
  # Loss of part of the fixed target rectangle must fail, not shrink the target.
  tangent=next(k for k in range(3) if k!=axis);cut=m[a].copy();lo=cut[:,:,tangent].min();hi=cut[:,:,tangent].max()
  target_lo=max(ra['min'][tangent],rb['min'][tangent]);target_hi=min(ra['max'][tangent],rb['max'][tangent])
  midpoint=(target_lo+target_hi)/2;cut[:,:,tangent]=lo+(cut[:,:,tangent]-lo)*(midpoint-lo)/(hi-lo)
  controls[key+' partial target loss']=not joint(cut,m[b],axis,ra,rb)
 for name in ('column','arm_left','cap_left','tray_floor','bracket_front'):
  changed={n:t.copy() for n,t in m.items()};changed.pop(name);controls['missing '+name]=not validate(changed)['passed']
 for label,delta in [('raised',.002),('buried',-.002)]:controls['whole assembly '+label]=not validate({n:t+np.array([0,0,delta]) for n,t in m.items()})['passed']
 for name in ('column','rim_left'):
  changed={**m,'duplicate':m[name]};p=pairs(changed);controls['duplicate solid '+name]=bool(p['positive_volume'] and p['same_direction_coplanar'])
  try:prove(np.concatenate((m[name],m[name][:1])))
  except ValueError:controls['duplicate face '+name]=True
  else:controls['duplicate face '+name]=False
 # Same all-assembly ray observer, with an actual convex box inserted into each open region.
 for label,lo,hi,role in [('tray cap',(.325,-.175,.80),(.555,.175,.81),'tray_open'),('arm blocker',(-.17,.11,1.33),(.17,.58,1.37),'arms_gap')]:
  verts,faces=design.box_mesh({'min':lo,'max':hi});block=np.array(verts)[np.array(faces)];probes=rays({**m,'blocker':block});controls[label]=any(p['role']==role and p['hit'] for p in probes)
 r={'passed':base['passed'] and all(controls.values()),'sha256':sha(model),'model':str(model),'tolerance_m':TOL,'exported_audit':base,'negative_controls':controls,'dependencies':{p:sha(ROOT/p) for p in ['ferramentas/public_bicycle_repair_stand/exported_checks.py','ferramentas/public_bicycle_repair_stand/geometry.py','ferramentas/outdoor_volleyball_court/geometry.py','ferramentas/rural_livestock_loading_ramp/geometry.py']},'scope':'Proved actual closed outward axis-aligned boxes, fixed interface rectangle coverage with 9 surface rays each, 83 cavity/arm rays and mutation controls. Finite rays, not engineering, bike compatibility, load or gameplay certification.'}
 report.write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf8');print(json.dumps({'passed':r['passed'],'boxes':len(base['boxes']),'contacts':len(base['contacts']),'rays':len(base['rays']),'controls':len(controls),'failed_controls':[k for k,v in controls.items() if not v]},indent=2));return 0 if r['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
