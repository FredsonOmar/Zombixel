"""Read actual GLB bytes and append numeric audit to individual records."""
from pathlib import Path
import json, struct, hashlib, math
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[4]; OUT=ROOT/'output/structure-completion-batch/shelter/furniture'
for f in sorted(OUT.glob('*.json')):
 r=json.loads(f.read_text()); p=ROOT/r['glb']; data=p.read_bytes(); magic,version,length=struct.unpack_from('<4sII',data); assert magic==b'glTF' and version==2 and length==len(data)
 jlen,jtype=struct.unpack_from('<I4s',data,12); assert jtype==b'JSON'; doc=json.loads(data[20:20+jlen]); off=20+jlen; blen,btype=struct.unpack_from('<I4s',data,off); assert btype==b'BIN\0' and off+8+blen==len(data); binary=data[off+8:]
 def acc(i):
  a=doc['accessors'][i]; v=doc['bufferViews'][a['bufferView']]; types={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}; dtypes={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}; dt=np.dtype(dtypes[a['componentType']]); n=types[a['type']]; start=v.get('byteOffset',0)+a.get('byteOffset',0); stride=v.get('byteStride',dt.itemsize*n); end=start+(a['count']-1)*stride+dt.itemsize*n; assert end<=v.get('byteOffset',0)+v['byteLength'] and end<=len(binary); return np.ndarray((a['count'],n),dt,buffer=binary,offset=start,strides=(stride,dt.itemsize)).copy()
 counts={'primitives':0,'vertices':0,'triangles':0,'degenerate_geometry':0,'degenerate_uv':0,'tangent_bad':0,'handedness_bad':0,'tangent_direction_bad':0,'nonfinite':0}
 for mesh in doc['meshes']:
  for pr in mesh['primitives']:
   a=pr['attributes']; pos=acc(a['POSITION']); norm=acc(a['NORMAL']); uv=acc(a['TEXCOORD_0']); tan=acc(a['TANGENT']); ind=acc(pr['indices']).ravel().astype(int); assert len(ind)%3==0 and ind.max()<len(pos); counts['primitives']+=1; counts['vertices']+=len(pos); counts['triangles']+=len(ind)//3
   counts['nonfinite']+=sum(int((~np.isfinite(x)).sum()) for x in (pos,norm,uv,tan)); counts['tangent_bad']+=int(((abs(np.linalg.norm(norm,axis=1)-1)>1e-4)|(abs(np.linalg.norm(tan[:,:3],axis=1)-1)>1e-4)|(abs((norm*tan[:,:3]).sum(axis=1))>1e-4)|(abs(abs(tan[:,3])-1)>1e-4)).sum())
   ids=ind.reshape(-1,3); p0,p1,p2=(pos[ids[:,i]] for i in range(3)); u0,u1,u2=(uv[ids[:,i]] for i in range(3)); e1=p1-p0; e2=p2-p0; d1=u1-u0; d2=u2-u0; det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]; geo=np.linalg.norm(np.cross(e1,e2),axis=1); ok=(abs(det)>1e-10)&(geo>1e-10); counts['degenerate_geometry']+=int((geo<=1e-10).sum()); counts['degenerate_uv']+=int((abs(det)<=1e-10).sum());
   T=(e1[ok]*d2[ok,1,None]-e2[ok]*d1[ok,1,None])/det[ok,None]; B=(e2[ok]*d1[ok,0,None]-e1[ok]*d2[ok,0,None])/det[ok,None]; ix=ids[ok]
   for k in range(3):
    N=norm[ix[:,k]]; S=tan[ix[:,k],:3]; w=tan[ix[:,k],3]; projected=T-N*(N*T).sum(axis=1)[:,None]; lens=np.linalg.norm(projected,axis=1); good=lens>1e-10; dot=np.zeros(len(lens)); dot[good]=(projected[good]*S[good]).sum(axis=1)/lens[good]; counts['tangent_direction_bad']+=int((dot<.99).sum()); counts['handedness_bad']+=int(((np.cross(N,S)*B).sum(axis=1)*w<=0).sum())
 Image.open(ROOT/r['render']).verify(); assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']; assert hashlib.sha256((ROOT/r['render']).read_bytes()).hexdigest()==r['render_sha256']
 r['glb_audit']=counts; r['foot_contact_tolerance_m']=1e-5; r['feet_contact_pass']=len(r['feet_bounds']) in (1,4) and all(abs(x['min_z'])<1e-5 for x in r['feet_bounds']); r['material_maps_embedded']=len(doc.get('images',[]))
 woods=[m for m in doc['materials'] if m.get('name','').startswith(('Wood PBR','Dark wood PBR'))]; r['wood_maps_pass']=bool(woods) and all('baseColorTexture' in m.get('pbrMetallicRoughness',{}) and 'metallicRoughnessTexture' in m.get('pbrMetallicRoughness',{}) and 'normalTexture' in m for m in woods)
 for image in doc.get('images',[]):
  import io
  v=doc['bufferViews'][image['bufferView']]; Image.open(io.BytesIO(binary[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).verify()
 r['audit_verdict']='PASS' if not any(counts[k] for k in ('degenerate_geometry','degenerate_uv','tangent_bad','handedness_bad','tangent_direction_bad','nonfinite')) and r['feet_contact_pass'] and r['wood_maps_pass'] else 'FAIL'; f.write_text(json.dumps(r,indent=2),encoding='utf8'); print(f.name,r['audit_verdict'],counts,'feet',r['feet_contact_pass'],'wood_maps',r['wood_maps_pass'])
