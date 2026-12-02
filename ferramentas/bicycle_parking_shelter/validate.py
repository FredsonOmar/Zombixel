"""Strict offline resource, geometry and provenance audit of the staged GLB."""
import hashlib, importlib.util, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
import geometry
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'output/bicycle-parking-shelter'; MODEL=OUT/'candidate.glb'
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
base=load('plaza_validation',ROOT/'ferramentas/plaza_dry_fountain/validate.py')
ramp=load('ramp_validation',ROOT/'ferramentas/rural_livestock_loading_ramp/validate.py')
def check(path=MODEL):
 path=Path(path); doc,blob,raw=base.load_glb(path); groups={}; triangles=0; corners=0
 for ni,node,m in base.instances(doc):
  name=node.get('name',f'node {ni}'); assert np.isfinite(m).all() and abs(np.linalg.det(m[:3,:3]))>1e-12,name
  for prim in doc['meshes'][node['mesh']]['primitives']:
   assert prim.get('mode',4)==4; a=prim['attributes']; assert all(k in a for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')),name
   p,n,t,uv=[base.accessor(doc,blob,a[k]).astype(float) for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0')]
   assert len(p)>0 and n.shape==(len(p),3) and t.shape==(len(p),4) and uv.shape==(len(p),2) and all(np.isfinite(v).all() for v in (p,n,t,uv)),name
   ind=base.accessor(doc,blob,prim['indices']).ravel().astype(int) if 'indices' in prim else np.arange(len(p)); assert len(ind)>0 and len(ind)%3==0 and ind.min()>=0 and ind.max()<len(p),name
   ix=ind.reshape(-1,3); world=(np.c_[p,np.ones(len(p))]@m.T)[:,:3]; tri=world[ix]; assert (np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-10).all(),name
   stats=base.tangent_stats(p,n,t,uv,ix); assert stats['checked_corners']==stats['corners'] and not any(stats[k] for k in ('uv_degenerate_triangles','normal_nonunit','tangent_nonunit','nonorthogonal','invalid_w','opposed_tangent','wrong_handedness')),(name,stats)
   groups.setdefault(name,[]).append(tri); triangles+=len(ix); corners+=stats['corners']
 assert groups; groups={k:np.concatenate(v) for k,v in groups.items()}; geo=geometry.validate(groups,json.loads((OUT/'geometry-config.json').read_text(encoding='utf8'))); assert geo['ok'],geo['errors']
 images=[]
 for im in doc.get('images',[]):
  payload=ramp.image_payload(doc,blob,im,path)
  with Image.open(io.BytesIO(payload)) as pic: pic.load(); images.append({'size':list(pic.size),'format':pic.format,'sha256':hashlib.sha256(payload).hexdigest()})
 assert images,'expected embedded concrete images'; sources=ramp.check_provenance(OUT/'sources.json'); allpoints=np.concatenate(list(groups.values())).reshape(-1,3)
 return {'status':'pass','sha256':hashlib.sha256(raw).hexdigest(),'meshes':len(groups),'triangles':triangles,'tangent_corners':corners,'bounds_gltf':[allpoints.min(axis=0).tolist(),allpoints.max(axis=0).tolist()],'images':images,'sources':sources,'geometry':geo,'limitations':['Finite triangle samples do not certify collision or structural integrity.','No Godot import or human visual approval.']}
if __name__=='__main__':
 try: print(json.dumps(check(Path(sys.argv[1]) if len(sys.argv)>1 else MODEL),indent=2))
 except Exception as exc: print('VALIDATION FAILED:',repr(exc),file=sys.stderr); raise SystemExit(1)
