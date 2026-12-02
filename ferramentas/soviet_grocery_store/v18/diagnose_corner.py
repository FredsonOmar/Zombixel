"""Read-only world-space first-hit identity/UV probe of the visible corner stripe."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
ROOT=Path(__file__).resolve().parents[3];BASE=ROOT/'output/soviet-grocery-store/v18-corner';MODEL=ROOT/'output/soviet-grocery-store/v17-concrete/candidate-c/soviet_grocery_store_v17.glb'
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'));from validate import Audit

def scene_data(model):
 a=Audit(model);a.run();tri=[];records=[]
 for node in a.doc['nodes']:
  for pi,p in enumerate(a.doc['meshes'][node['mesh']]['primitives']):
   vertices=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);world=vertices[:,[0,2,1]]*np.array([1,-1,1]);tri.extend(world[ids]);records.extend([(node['name'],node['mesh'],pi,j,p['material'],p,ii) for j,ii in enumerate(ids)])
 return a,np.array(tri),records

def ray(tri,o,d):
 o=np.array(o);d=np.array(d);d/=np.linalg.norm(d);e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];p=np.cross(d,e2);det=np.einsum('ij,ij->i',e1,p);valid=np.abs(det)>1e-10;iv=np.zeros(len(det));iv[valid]=1/det[valid];t=o-tri[:,0];u=np.einsum('ij,ij->i',t,p)*iv;q=np.cross(t,e1);v=(q@d)*iv;dist=np.einsum('ij,ij->i',e2,q)*iv;ix=np.where(valid&(u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(dist>1e-6))[0]
 if not len(ix):return None
 j=ix[np.argmin(dist[ix])];return int(j),o+d*dist[j],np.array([1-u[j]-v[j],u[j],v[j]]),d

if __name__=='__main__':
 a,tris,records=scene_data(MODEL);out=[]
 for height in (.8,2.,3.9):
  for y in np.linspace(-3.56,-3.28,29):
   target=np.array([-6.5,y,height]);origin=np.array([-9.,y-3.,height]);hit=ray(tris,origin,target-origin)
   if hit is None:out.append({'target':target.tolist(),'hit':None});continue
   j,point,w,d=hit;node,mi,pi,ti,mat,p,indices=records[j];normal=np.cross(tris[j,1]-tris[j,0],tris[j,2]-tris[j,0]);normal/=np.linalg.norm(normal);attrs={k:(w@np.array(a.accessor(i)[1])[indices]).tolist() for k,i in p['attributes'].items()};out.append({'target':target.tolist(),'point':point.tolist(),'node':node,'mesh':mi,'primitive':pi,'triangle':ti,'material':a.doc['materials'][mat]['name'],'normal':normal.tolist(),'facing_dot':float(normal@d),'interpolated':attrs})
 BASE.mkdir(parents=True,exist_ok=True);dest=BASE/'corner-first-hits.json'
 if dest.exists():raise FileExistsError(dest)
 dest.write_text(json.dumps({'model_sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'samples':out},indent=2)+'\n');print(json.dumps([{'target_y':v['target'][1],'point':v.get('point'),'material':v.get('material'),'normal':v.get('normal'),'facing_dot':v.get('facing_dot')} for v in out if v['target'][2]==2.]))
