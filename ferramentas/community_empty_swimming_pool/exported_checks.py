"""Actual transformed pool triangles, fixed contact rectangles and finite cavity probes."""
from pathlib import Path
import hashlib,importlib.util,itertools,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];TOL=2e-5
s=importlib.util.spec_from_file_location('pool_box_reader',ROOT/'ferramentas/outdoor_volleyball_court/geometry.py');reader=importlib.util.module_from_spec(s);s.loader.exec_module(reader)
# Immutable acceptance dimensions, not inferred from a defective candidate.
DIMS={
 'floor':((-4.5,-2.5,0),(4.5,2.5,.2)),
 'wall_south':((-4.5,-2.5,.2),(4.5,-2.2,1.2)),
 'wall_north':((-4.5,2.2,.2),(4.5,2.5,1.2)),
 'wall_west':((-4.5,-2.2,.2),(-4.0,2.2,1.2)),
 'wall_east':((4.2,-2.2,.2),(4.5,2.2,1.2)),
 'coping_south':((-4.5,-2.5,1.2),(4.5,-2.,1.4)),
 'coping_north':((-4.5,2.,1.2),(4.5,2.5,1.4)),
 'coping_west':((-4.5,-2.,1.2),(-4.,2.,1.4)),
 'coping_east':((4.,-2.,1.2),(4.5,2.,1.4)),
 'step_high':((-4.0,-1.6,.2),(-3.4,1.6,1.05)),
 'step_middle':((-3.4,-1.6,.2),(-2.6,1.6,.77)),
 'step_low':((-2.6,-1.6,.2),(-1.8,1.6,.49)),
}
JOINTS=[(f'wall_{s}','floor',2,1) for s in ('south','north','west','east')]
JOINTS += [(f'coping_{s}',f'wall_{s}',2,1) for s in ('south','north','west','east')]
JOINTS += [(f'wall_{end}',f'wall_{side}',1,1 if side=='south' else -1) for end in ('west','east') for side in ('south','north')]
JOINTS += [(f'coping_{end}',f'coping_{side}',1,1 if side=='south' else -1) for end in ('west','east') for side in ('south','north')]
JOINTS += [(f'coping_{side}',f'wall_{end}',2,1) for side in ('south','north') for end in ('west','east')]
JOINTS += [(f'step_{h}','floor',2,1) for h in ('high','middle','low')]
JOINTS += [('step_high','wall_west',0,1),('step_middle','step_high',0,1),('step_low','step_middle',0,1)]
ALLOWED={frozenset((a,b)) for a,b,axis,sign in JOINTS}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(path):return {n:np.stack((t[:,:,0],-t[:,:,2],t[:,:,1]),axis=-1) for n,t in reader.load_triangles(path).items()}
def prove(t):
 lo,hi,v=reader.box_info(t,TOL);p=t.reshape(-1,3)
 if len(set(map(tuple,np.round((p-lo)/(hi-lo)).astype(int))))!=8 or not np.all(np.minimum(abs(p-lo),abs(p-hi))<=TOL):raise ValueError('Incomplete box corners')
 return lo,hi,v

def contact(a,b,axis,sign,ra,rb):
 if a is None or b is None:return False
 al,ah,_=prove(a);bl,bh,_=prove(b)
 ap=al[axis] if sign==1 else ah[axis];bp=bh[axis] if sign==1 else bl[axis]
 if abs(ap-bp)>TOL:return False
 other=[k for k in range(3) if k!=axis];lo=np.maximum(ra[0],rb[0]);hi=np.minimum(ra[1],rb[1])
 if any(hi[k]-lo[k]<=TOL or max(al[k],bl[k])>lo[k]+TOL or min(ah[k],bh[k])<hi[k]-TOL for k in other):return False
 for u,v in itertools.product((.1,.5,.9),repeat=2):
  point=[lo[k]+f*(hi[k]-lo[k]) for k,f in zip(other,(u,v))]
  aa=reader.line_hits(a,*point,axis=axis);bb=reader.line_hits(b,*point,axis=axis)
  if not any(abs(h-ap)<=TOL for h in aa) or not any(abs(h-bp)<=TOL for h in bb):return False
 return True

def pair_check(meshes):
 info={n:prove(t) for n,t in meshes.items()};bad={'positive_volume':[],'same_facing':[],'unexpected_opposed':[]}
 for a,b in itertools.combinations(info,2):
  al,ah,_=info[a];bl,bh,_=info[b];overlap=np.minimum(ah,bh)-np.maximum(al,bl)
  if np.all(overlap>TOL):bad['positive_volume'].append([a,b])
  for axis in range(3):
   if all(overlap[k]>TOL for k in range(3) if k!=axis):
    if abs(al[axis]-bl[axis])<=TOL or abs(ah[axis]-bh[axis])<=TOL:bad['same_facing'].append([a,b,axis])
    if abs(al[axis]-bh[axis])<=TOL or abs(bl[axis]-ah[axis])<=TOL:
     if frozenset((a,b)) not in ALLOWED:bad['unexpected_opposed'].append([a,b,axis])
 return bad

def ray_suite(meshes):
 tri=np.concatenate(list(meshes.values()));records=[]
 def sample(role,x,y,start,end,expected):
  p=[x,y,(start+end)/2];records.append({'role':role,'point':p,'start':start,'end':end,'expected':expected,'hit':reader.finite_hit(tri,2,p,start,end,TOL)})
 # Empty main basin excludes the deliberately occupied entry-stair footprint.
 for x,y in itertools.product(np.linspace(-1.5,3.8,9),np.linspace(-1.8,1.8,7)):
  sample('basin_open',x,y,.205,1.60,False);sample('basin_floor',x,y,.10,.30,True)
 for name,height in [('step_low',.49),('step_middle',.77),('step_high',1.05)]:
  lo,hi=DIMS[name]
  for x,y in itertools.product(np.linspace(lo[0]+.1,hi[0]-.1,3),np.linspace(-1.4,1.4,5)):
   sample(name+'_tread',x,y,height-.04,height+.04,True);sample(name+'_clear_above',x,y,height+.005,1.60,False)
 for side in ('south','north','west','east'):
  lo,hi=DIMS['coping_'+side]
  for f in (.15,.5,.85):
   x=lo[0]+(hi[0]-lo[0])*f;y=(lo[1]+hi[1])/2
   if side in ('west','east'):x=(lo[0]+hi[0])/2;y=lo[1]+(hi[1]-lo[1])*f
   sample('coping_'+side,x,y,1.30,1.50,True)
 return records

def validate(meshes):
 if set(meshes)!=set(DIMS):return {'passed':False,'errors':['Inventory mismatch']}
 try:
  info={n:prove(t) for n,t in meshes.items()};errors=[]
  dimensions={n:bool(np.all(abs(info[n][0]-DIMS[n][0])<=TOL) and np.all(abs(info[n][1]-DIMS[n][1])<=TOL)) for n in DIMS}
  if not all(dimensions.values()):errors.append('Nominal dimensions/position mismatch')
  if abs(info['floor'][0][2])>TOL:errors.append('Ground datum')
  pairs=pair_check(meshes)
  if any(pairs.values()):errors.append('Overlap or unexpected contact')
  contacts=[{'part':a,'support':b,'axis':axis,'sign':sign,'passed':contact(meshes[a],meshes[b],axis,sign,DIMS[a],DIMS[b])} for a,b,axis,sign in JOINTS]
  if not all(j['passed'] for j in contacts):errors.append('Missing fixed contact patch')
  rays=ray_suite(meshes)
  if any(p['hit']!=p['expected'] for p in rays):errors.append('Cavity, floor, step or coping ray failure')
  return {'passed':not errors,'errors':errors,'boxes':{n:{'min':v[0].tolist(),'max':v[1].tolist(),'volume':v[2]} for n,v in info.items()},'dimensions':dimensions,'pairs':pairs,'contacts':contacts,'rays':rays}
 except (ValueError,KeyError,TypeError) as e:return {'passed':False,'errors':[str(e)]}

def synthetic_box(lo,hi):
 p=np.array([[x,y,z] for z in (lo[2],hi[2]) for y in (lo[1],hi[1]) for x in (lo[0],hi[0])]);order=[0,1,3,2,4,5,7,6];p=p[order]
 faces=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
 return p[faces]

def main():
 model=Path(sys.argv[1]);report=Path(sys.argv[2]);m=read(model);base=validate(m);assert base['passed'],base['errors'];controls={}
 for a,b,axis,sign in JOINTS:
  for label,delta in [('raised',.002),('buried',-.002)]:
   t=m[a].copy();t[:,:,axis]+=sign*delta;controls[a+'/'+b+' '+label]=not contact(t,m[b],axis,sign,DIMS[a],DIMS[b])
  controls[a+'/'+b+' removed support']=not contact(m[a],None,axis,sign,DIMS[a],DIMS[b])
  tangent=next(k for k in range(3) if k!=axis);t=m[a].copy();lo=t[:,:,tangent].min();hi=t[:,:,tangent].max();patch_lo=max(DIMS[a][0][tangent],DIMS[b][0][tangent]);patch_hi=min(DIMS[a][1][tangent],DIMS[b][1][tangent]);mid=(patch_lo+patch_hi)/2;t[:,:,tangent]=lo+(t[:,:,tangent]-lo)*(mid-lo)/(hi-lo)
  controls[a+'/'+b+' partial coverage loss']=not contact(t,m[b],axis,sign,DIMS[a],DIMS[b])
 for name in ('wall_south','floor','coping_west','step_middle'):
  altered={k:v for k,v in m.items() if k!=name};controls['missing '+name]=not validate(altered)['passed']
 for label,delta in [('raised',.002),('buried',-.002)]:controls['whole assembly '+label]=not validate({k:v+np.array([0,0,delta]) for k,v in m.items()})['passed']
 for name in ('step_middle','coping_north'):
  bad=pair_check({**m,'duplicate':m[name]});controls['duplicate '+name]=bool(bad['positive_volume'] and bad['same_facing'])
  try:prove(np.concatenate((m[name],m[name][:1])))
  except ValueError:controls['duplicate face '+name]=True
  else:controls['duplicate face '+name]=False
 cap=synthetic_box((-1.6,-1.9,1.10),(3.9,1.9,1.12));probes=ray_suite({**m,'cap':cap});controls['basin synthetic cap']=any(p['role']=='basin_open' and p['hit'] for p in probes)
 altered={k:v for k,v in m.items() if k!='step_middle'};tri=np.concatenate(list(altered.values()));controls['missing step loses positive ray']=not reader.finite_hit(tri,2,[-3.,0.,.77],.73,.81,TOL)
 r={'passed':base['passed'] and all(controls.values()),'sha256':sha(model),'model':str(model),'tolerance_m':TOL,'exported_audit':base,'negative_controls':controls,'dependencies':{p:sha(ROOT/p) for p in ['ferramentas/community_empty_swimming_pool/exported_checks.py','ferramentas/outdoor_volleyball_court/geometry.py','ferramentas/rural_livestock_loading_ramp/geometry.py']},'limitations':['Fixed contact patches verified over proved complete boxes; coping overhang is not claimed fully supported across its entire width.','Finite cavity and step rays, not load, swimming safety, accessibility, watertightness, collision or gameplay certification.','External walls remain visible because no terrain was authored.']}
 report.write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf8');print(json.dumps({'passed':r['passed'],'boxes':len(base['boxes']),'interfaces':len(base['contacts']),'rays':len(base['rays']),'controls':len(controls),'failed_controls':[k for k,v in controls.items() if not v]},indent=2));return 0 if r['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
