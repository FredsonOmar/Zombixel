"""Trace both real viewing directions and confirm rendered transmission."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-grocery-store/v10-pull-metal'
MODEL=BASE/'candidate/soviet_grocery_store_v10.glb'
sys.path.insert(0,str(ROOT/'ferramentas/soviet_housing'))
from validate import Audit

def trace(a,origin,target):
 origin=np.array(origin,dtype=float);d=np.array(target,dtype=float)-origin;d/=np.linalg.norm(d);hits=[]
 for node in a.doc['nodes']:
  for p in a.doc['meshes'][node['mesh']]['primitives']:
   v=np.array(a.accessor(p['attributes']['POSITION'])[1]);ids=np.array(a.accessor(p['indices'])[1],dtype=int).reshape(-1,3);tri=v[ids];e1=tri[:,1]-tri[:,0];e2=tri[:,2]-tri[:,0];pv=np.cross(np.broadcast_to(d,e2.shape),e2);det=np.einsum('ij,ij->i',e1,pv);ok=np.abs(det)>1e-10;inv=np.zeros(len(det));inv[ok]=1/det[ok];tv=origin-tri[:,0];u=np.einsum('ij,ij->i',tv,pv)*inv;q=np.cross(tv,e1);w=(q@d)*inv;t=np.einsum('ij,ij->i',e2,q)*inv
   for dist in t[ok&(u>=0)&(w>=0)&(u+w<=1)&(t>0)]:hits.append({'distance':float(dist),'node':node['name'],'material':a.doc['materials'][p['material']]['name'],'point':(origin+d*dist).tolist()})
 return sorted(hits,key=lambda p:p['distance'])
if __name__=='__main__':
 dest=BASE/'glass-visibility-check.json'
 if dest.exists():raise FileExistsError(dest)
 a=Audit(MODEL);a.run();outside=trace(a,[-2.32,2.8,3.6],[-2.32,2.8,3.315]);inside=trace(a,[-5.2,3.88,1.315],[-2.4,2.3,3.315])
 checks={'outside_passes_glass_then_hits_existing_rear_wall':outside[0]['material']=='V9 Entrance clear optical glass' and outside[1]['node']=='Grocery - Textured weathered mineral plaster','inside_passes_glass_then_hits_existing_exterior_rail':inside[0]['material']=='V9 Entrance clear optical glass' and inside[1]['node']=='Grocery - Worn steel rails and grille'}
 def load(p):
  with Image.open(p) as image:image.load();return np.array(image.convert('RGB').crop((500,200,700,700)),dtype=np.int16)
 on=load(BASE/'review/qa-transmission-on.png');off=load(BASE/'review/qa-transmission-off.png');red=(on[:,:,0]>on[:,:,2]+80)&(on[:,:,0]>on[:,:,1]+80);blue=(on[:,:,2]>on[:,:,0]+80)&(on[:,:,2]>on[:,:,1]+80)
 checks['rendered_optical_positive_and_negative_control']=bool(red.sum()>1000 and blue.sum()>1000 and ((off.max(2)-off.min(2))>80).sum()<100)
 result={'passed':all(checks.values()),'checks':checks,'model_sha256':hashlib.sha256(MODEL.read_bytes()).hexdigest(),'outside_ray':outside[:3],'inside_ray':inside[:3],'limits':'Selected exact geometric rays and temporary optical display target, not an authored interior or full optical simulation measurement.'}
 dest.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
 if not result['passed']:raise SystemExit(1)
