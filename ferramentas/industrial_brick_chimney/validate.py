"""Offline strict transformed-geometry audit; returns nonzero on failure."""
from pathlib import Path
import importlib.util,sys,json,hashlib,io
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('base',ROOT/'ferramentas/plaza_dry_fountain/validate.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def check(path):
 doc,blob,raw=base.load_glb(path);tris=[];nodes=[];issues=[];tally=0
 for ni,node,m in base.instances(doc):
  for prim in doc['meshes'][node['mesh']]['primitives']:
   attr=prim['attributes']; assert all(k in attr for k in ('POSITION','NORMAL','TANGENT','TEXCOORD_0'))
   p=base.accessor(doc,blob,attr['POSITION']).astype(float);n=base.accessor(doc,blob,attr['NORMAL']).astype(float);t=base.accessor(doc,blob,attr['TANGENT']).astype(float);uv=base.accessor(doc,blob,attr['TEXCOORD_0']).astype(float)
   ind=base.accessor(doc,blob,prim['indices']).ravel().astype(int);assert len(ind)%3==0 and ind.min()>=0 and ind.max()<len(p);idx=ind.reshape(-1,3)
   assert all(np.isfinite(v).all() for v in (p,n,t,uv,m));world=(np.c_[p,np.ones(len(p))]@m.T)[:,:3];tri=world[idx];assert (np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-10).all()
   st=base.tangent_stats(p,n,t,uv,idx);assert st['checked_corners']==st['corners']; assert not any(st[k] for k in ('uv_degenerate_triangles','normal_nonunit','tangent_nonunit','nonorthogonal','invalid_w','opposed_tangent','wrong_handedness')), (node.get('name'),st)
   tris.append(tri);tally+=len(idx);nodes.append({'name':node.get('name'),'bounds':[world.min(axis=0).tolist(),world.max(axis=0).tolist()],'triangles':len(idx),'tangents':st})
 triangles=np.concatenate(tris); pts=triangles.reshape(-1,3); assert nodes
 door=next(e for e in nodes if e['name']=='Closed inspection door');foundation=next(e for e in nodes if e['name']=='Concrete foundation');assert abs(door['bounds'][0][1]-foundation['bounds'][1][1])<1e-5, 'inspection door not seated on foundation'
 def cavity(arr):
  hits=[]
  for radius in (0,.15,.35,.5):
   for i in range(12):
    a=i*np.pi/6;h=base.vertical_hits(arr,radius*np.cos(a),radius*np.sin(a),8.31);hits.append(float(h[0]) if len(h) else None)
  return all(h is not None and 7.15<h<7.25 for h in hits),hits
 ok,hits=cavity(triangles); assert ok, hits
 cap=np.array([[[-.55,8.3,-.55],[.55,8.3,-.55],[.55,8.3,.55]],[[-.55,8.3,-.55],[.55,8.3,.55],[-.55,8.3,.55]]]); assert not cavity(np.concatenate([triangles,cap]))[0], 'negative control failed'
 images=[]
 for im in doc.get('images',[]):
  bv=doc['bufferViews'][im['bufferView']];data=blob[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
  with Image.open(io.BytesIO(data)) as pic:pic.load();images.append({'sha256':hashlib.sha256(data).hexdigest(),'size':pic.size})
 for s in json.loads((ROOT/'output/industrial-brick-chimney/sources.json').read_text(encoding='utf8')):assert hashlib.sha256((ROOT/s['path']).read_bytes()).hexdigest()==s['sha256']
 return {'sha256':hashlib.sha256(raw).hexdigest(),'triangles':tally,'meshes':len(nodes),'bounds':[pts.min(axis=0).tolist(),pts.max(axis=0).tolist()],'nodes':nodes,'images':images,'cavity_samples':len(hits),'negative_control':'synthetic cover rejected','status':'pass'}
if __name__=='__main__':
 try:
  path=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'output/industrial-brick-chimney/candidate.glb';result=check(path);(ROOT/'output/industrial-brick-chimney/validation.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps({k:v for k,v in result.items() if k not in ('nodes','images')}))
 except Exception as exc:print('VALIDATION FAILED:',repr(exc),file=sys.stderr);raise SystemExit(1)
