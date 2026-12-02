"""Staging-only geometric observer; no Godot or engineering certification."""
import argparse, hashlib, importlib.util, itertools, json, math
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('geometry', ROOT/'ferramentas/workshop_interior/test_assets.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
EPS=2e-5

def basis_errors(n,t,normal,td,bd):
 proj=td-n*np.dot(n,td);proj/=np.linalg.norm(proj)
 bad_n=abs(np.linalg.norm(n)-1)>.001 or np.dot(normal,n)<.999
 bad_t=abs(np.linalg.norm(t[:3])-1)>.001 or abs(np.dot(n,t[:3]))>.001 or abs(abs(t[3])-1)>.001 or np.dot(t[:3],proj)<.999 or np.dot(np.cross(n,t[:3]),bd)*t[3]<=0
 return bool(bad_n),bool(bad_t)

def coplanar_significant(a,b):
 perimeter=lambda tri: sum(np.linalg.norm(np.array(tri[i])-tri[(i+1)%3]) for i in range(3))
 return g.coplanar_overlap(a,b)>EPS*min(perimeter(a),perimeter(b))

def bounds(t):
 p=np.array(t).reshape(-1,3); return p.min(axis=0),p.max(axis=0)

def overlap(a,b):
 # Exact SAT for these convex extruded prisms: face normals and all edge cross products.
 a=np.asarray(a);b=np.asarray(b)
 def axes(t):
  ed=np.concatenate((t[:,1]-t[:,0],t[:,2]-t[:,1],t[:,0]-t[:,2])); nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);return ed,nn
 ea,na=axes(a);eb,nb=axes(b);axes=np.concatenate((na,nb,np.cross(ea[:,None,:],eb[None,:,:]).reshape(-1,3)))
 lengths=np.linalg.norm(axes,axis=1);axes=axes[lengths>1e-10];axes=axes/np.linalg.norm(axes,axis=1)[:,None]
 pa=a.reshape(-1,3)@axes.T;pb=b.reshape(-1,3)@axes.T
 return bool(np.all(np.minimum(pa.max(axis=0),pb.max(axis=0))-np.maximum(pa.min(axis=0),pb.min(axis=0))>EPS))

def check(obj):
 errors=[]; heights=[]
 def need(v,msg):
  if not v: errors.append(msg)
 expected=[.18,.36,.54,.72,.90]
 for i,name in enumerate([*(f'Degrau_{i}' for i in range(1,5)),'Patamar']):
  if name not in obj: errors.append('missing '+name);heights.append(None);continue
  heights.append(float(bounds(obj[name])[1][1]));need(abs(heights[-1]-expected[i])<EPS,'height '+name)
 if all(v is not None for v in heights):
  rises=np.diff([0]+heights);need(all(abs(v-.18)<EPS for v in rises),'ground-to-landing rises')
 for i in range(1,5):
  for j in range(2):
   s=f'Apoio_degrau_{i}_{j}';d=f'Degrau_{i}'
   if s not in obj or d not in obj:errors.append('missing support '+s);continue
   sl,sh=bounds(obj[s]);dl,dh=bounds(obj[d]);need(abs(sl[1])<EPS and abs(sh[1]-dl[1])<EPS and all(sl[k]>=dl[k]-EPS and sh[k]<=dh[k]+EPS for k in (0,2)),'support '+s)
 for i,j in itertools.product(range(2),repeat=2):
  s=f'Pe_{i}_{j}'
  if s not in obj:errors.append('missing foot '+s);continue
  sl,sh=bounds(obj[s]);dl,dh=bounds(obj['Patamar']);need(abs(sl[1])<EPS and abs(sh[1]-dl[1])<EPS and all(sl[k]>=dl[k]-EPS and sh[k]<=dh[k]+EPS for k in (0,2)),'foot '+s)
 for side in range(2):
  for i in (0,3):
   p=f'Poste_escada_{side}_{i}';r=f'Corrimao_{side}';d=f'Degrau_{i+1}'
   if p not in obj or r not in obj:errors.append('missing handrail interface '+p);continue
   pl,ph=bounds(obj[p]);dl,dh=bounds(obj[d]);need(abs(pl[1]-dh[1])<EPS and all(pl[k]>=dl[k]-EPS and ph[k]<=dh[k]+EPS for k in (0,2)),'stair post foot '+p)
   # Check each exported top endpoint against independently declared rail bottom plane.
   points=np.array(obj[p]).reshape(-1,3); top=points[points[:,1]>dh[1]+EPS];need(len(top)>0 and all(abs(y-(1.08+.6*(x+1.15)))<EPS for x,y,z in top),'sloped post connection '+p)
  r=f'Corrimao_{side}';p=f'Poste_patamar_{side}_0'
  if r in obj and p in obj:
   rl,rh=bounds(obj[r]);pl,ph=bounds(obj[p]);need(abs(rh[0]-pl[0])<EPS and abs(rh[1]-ph[1])<EPS and abs(rl[2]-pl[2])<EPS and abs(rh[2]-ph[2])<EPS,'landing rail connection '+r)
 # Width of the declared unobstructed access band, from entry through landing transition.
 for n,t in obj.items():
  if n.startswith(('Corrimao_','Guarda_','Poste_')):
   lo,hi=bounds(t);need(not (min(hi[0],.10)-max(lo[0],-1.20)>EPS and min(hi[2],.35)-max(lo[2],-.35)>EPS),'access obstruction '+n)
 return errors,heights

def main():
 p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('report',type=Path);args=p.parse_args();out=args.report.resolve();root=(ROOT/'output/industrial-maintenance-platform').resolve()
 if not out.is_relative_to(root) or out.exists():raise ValueError('unsafe report destination')
 model=args.model.resolve();reader=g.GLB(model);objects={};attribute_errors=[];corners=0
 for name,idx,m in reader.instances():
  if any(abs(m[i][j]-float(i==j))>1e-8 for i in range(4) for j in range(4)):raise ValueError('non-identity transform unsupported')
  ts=[]
  for prim in reader.doc['meshes'][idx]['primitives']:
   a=prim['attributes'];pos=np.array(reader.accessor(a['POSITION']));n=np.array(reader.accessor(a['NORMAL']));uv=np.array(reader.accessor(a['TEXCOORD_0']));tan=np.array(reader.accessor(a['TANGENT']));ids=reader.accessor(prim['indices'])
   if not all(np.isfinite(x).all() for x in (pos,n,uv,tan)):attribute_errors.append('nonfinite '+name)
   for q in range(0,len(ids),3):
    ix=ids[q:q+3];tri=pos[ix];ts.append(tri.tolist());e1=tri[1]-tri[0];e2=tri[2]-tri[0];cross=np.cross(e1,e2);length=np.linalg.norm(cross);du=uv[ix[1]]-uv[ix[0]];dv=uv[ix[2]]-uv[ix[0]];det=du[0]*dv[1]-dv[0]*du[1]
    if length<1e-10 or abs(det)<1e-12:attribute_errors.append('degenerate '+name);continue
    normal=cross/length;td=(e1*dv[1]-e2*du[1])/det;bd=(e2*du[0]-e1*dv[0])/det
    for k in ix:
     corners+=1;bn,bt=basis_errors(n[k],tan[k],normal,td,bd)
     if bn:attribute_errors.append('normal '+name)
     if bt:attribute_errors.append('tangent '+name)
     if corners==1:
      flipped=tan[k].copy();flipped[3]*=-1
      long=tan[k].copy();long[:3]*=1.5
      wrong=tan[k].copy();wrong[:3]*=-1
      basis_controls={'inverted_normal':basis_errors(-n[k],tan[k],normal,td,bd)[0], 'inverted_w':basis_errors(n[k],flipped,normal,td,bd)[1], 'tangent_length':basis_errors(n[k],long,normal,td,bd)[1], 'tangent_direction':basis_errors(n[k],wrong,normal,td,bd)[1]}
  objects[name]=ts
 errors,hs=check(objects);errors+=attribute_errors;pairs=0;coplanar=[]
 for a,b in itertools.combinations(objects,2):
  al,ah=bounds(objects[a]);bl,bh=bounds(objects[b]);
  if np.any(ah<bl-EPS) or np.any(bh<al-EPS):continue
  pairs+=1
  if overlap(objects[a],objects[b]):errors.append('SAT overlap '+a+' / '+b)
  for ta in objects[a]:
   for tb in objects[b]:
    if coplanar_significant(ta,tb):coplanar.append(a+' / '+b)
 errors+=['coplanar '+x for x in sorted(set(coplanar))]
 controls={}
 for label,key,axis,delta in [('step_height','Degrau_4',1,.03),('foot_removed','Pe_0_0',None,0),('stair_post_displaced','Poste_escada_0_0',2,.15),('rail_separated','Corrimao_0',0,-.10),('whole_elevated','ALL',1,.03)]:
  altered={n:[[list(v) for v in t] for t in ts] for n,ts in objects.items()}
  if axis is None:del altered[key]
  else:
   for n in (list(altered) if key=='ALL' else [key]):
    for t in altered[n]:
     for v in t:v[axis]+=delta
  controls[label]=bool(check(altered)[0])
 controls['sat_duplicate']=overlap(objects['Patamar'],objects['Patamar'])
 controls.update(basis_controls)
 controls['coplanar_duplicate']=any(coplanar_significant(t,t) for t in objects['Patamar'])
 errors+=['control failed '+k for k,v in controls.items() if not v]
 report={'sha256':hashlib.sha256(model.read_bytes()).hexdigest(),'passed':not errors,'errors':sorted(set(errors)),'declared_heights_ground_steps_landing':[0,.18,.36,.54,.72,.90],'exported_heights_steps_landing':hs,'controls':controls,'pairs_checked':pairs,'attribute_corners':corners,'limitations':['Convex solids and identity transforms only; bounds-based supports; not physics or structural safety','Partial coplanar overlap and missing surface controls not yet exercised; rail and platform connections incomplete','This check is incomplete and passed does not mean asset acceptance']}
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False));raise SystemExit(0 if report['passed'] else 1)
if __name__=='__main__':main()
