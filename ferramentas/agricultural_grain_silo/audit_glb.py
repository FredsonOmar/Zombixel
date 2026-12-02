import json,struct,hashlib,math,io
from pathlib import Path
import numpy as np
from PIL import Image
R=Path('C:/Projects/jogo godot 2'); P=R/'assets/environment_3d/agricultural_grain_silo/silo_agricola.glb'; O=R/'output/agricultural-grain-silo/audit'; O.mkdir(parents=True,exist_ok=True)
assert json.loads((R/'ferramentas/agricultural_grain_silo/ownership.json').read_text())['owner']=='walled_gateway_laboratory_sequence'
b=P.read_bytes(); magic,version,length=struct.unpack_from('<4sII',b); assert (magic,version,length)==(b'glTF',2,len(b)); jl,jt=struct.unpack_from('<I4s',b,12); assert jt==b'JSON'; g=json.loads(b[20:20+jl]); offset=20+jl; bl,bt=struct.unpack_from('<I4s',b,offset); assert bt==b'BIN\0' and offset+8+bl==len(b); binary=b[offset+8:]
types={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}; dtypes={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}
def acc(i):
 a=g['accessors'][i]; v=g['bufferViews'][a['bufferView']]; dt=np.dtype(dtypes[a['componentType']]); n=types[a['type']]; stride=v.get('byteStride',dt.itemsize*n); start=v.get('byteOffset',0)+a.get('byteOffset',0); assert start+(a['count']-1)*stride+dt.itemsize*n<=v.get('byteOffset',0)+v['byteLength']<=len(binary); return np.ndarray((a['count'],n),dtype=dt,buffer=binary,offset=start,strides=(stride,dt.itemsize)).copy()
report={'sha256':hashlib.sha256(b).hexdigest(),'meshes':len(g['meshes']),'triangles':0,'vertices':0,'missing_tangents':0,'degenerate_geometry':0,'degenerate_uv':0,'bad_unit':0,'bad_orthogonal':0,'bad_handed':0,'bad_direction':0,'images':[],'materials':[m['name'] for m in g['materials']]}
for m in g['meshes']:
 for prim in m['primitives']:
  a=prim['attributes']; pos=acc(a['POSITION']); normal=acc(a['NORMAL']); uv=acc(a['TEXCOORD_0']); idx=acc(prim['indices']).reshape(-1); assert len(idx)%3==0 and idx.max()<len(pos); assert np.isfinite(pos).all() and np.isfinite(normal).all() and np.isfinite(uv).all(); report['triangles']+=len(idx)//3; report['vertices']+=len(pos)
  if 'TANGENT' not in a: report['missing_tangents']+=1; continue
  tan=acc(a['TANGENT']); assert np.isfinite(tan).all(); report['bad_unit']+=int((np.abs(np.linalg.norm(normal,axis=1)-1)>1e-4).sum()+(np.abs(np.linalg.norm(tan[:,:3],axis=1)-1)>1e-4).sum()); report['bad_orthogonal']+=int((np.abs((normal*tan[:,:3]).sum(axis=1))>1e-4).sum()); assert np.isin(tan[:,3],[-1,1]).all()
  t=idx.reshape(-1,3); e1=pos[t[:,1]]-pos[t[:,0]]; e2=pos[t[:,2]]-pos[t[:,0]]; du=uv[t[:,1]]-uv[t[:,0]]; dv=uv[t[:,2]]-uv[t[:,0]]; det=du[:,0]*dv[:,1]-du[:,1]*dv[:,0]; area=np.linalg.norm(np.cross(e1,e2),axis=1); good=(np.abs(det)>1e-10)&(area>1e-10); report['degenerate_geometry']+=int((area<=1e-10).sum()); report['degenerate_uv']+=int((np.abs(det)<=1e-10).sum()); t=t[good]; e1=e1[good]; e2=e2[good]; du=du[good]; dv=dv[good]; det=det[good]; T=(e1*dv[:,1,None]-e2*du[:,1,None])/det[:,None]; B=(-e1*dv[:,0,None]+e2*du[:,0,None])/det[:,None]
  for c in range(3):
   n=normal[t[:,c]]; v=tan[t[:,c],:3]; w=tan[t[:,c],3]; proj=T-(T*n).sum(axis=1)[:,None]*n; plen=np.linalg.norm(proj,axis=1); valid=plen>1e-10; dot=np.zeros(len(t)); dot[valid]=(proj[valid]*v[valid]).sum(axis=1)/plen[valid]; report['bad_direction']+=int((dot<.9).sum()); report['bad_handed']+=int(((np.cross(n,v)*B).sum(axis=1)*w<=0).sum())
for image in g.get('images',[]):
 v=g['bufferViews'][image['bufferView']]; data=binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]; im=Image.open(io.BytesIO(data)); im.load(); report['images'].append({'size':im.size,'sha256':hashlib.sha256(data).hexdigest()})
for f in sorted((R/'assets/residential_quality/textures/concrete_floor_worn_001').glob('*.jpg')): report.setdefault('texture_sources',{})[str(f.relative_to(R))]=hashlib.sha256(f.read_bytes()).hexdigest()
(O/'audit_glb.json').write_text(json.dumps(report,indent=2),encoding='utf8'); print(json.dumps(report,indent=2)); print('PASS?',not any(report[k] for k in ('missing_tangents','degenerate_geometry','degenerate_uv','bad_unit','bad_orthogonal','bad_handed','bad_direction')))
if any(report[k] for k in ('missing_tangents','degenerate_geometry','degenerate_uv','bad_unit','bad_orthogonal','bad_handed','bad_direction')):
 raise SystemExit(1)
