"""Validate exported GLB accessors and embedded textures; no engine required."""
import json,struct,hashlib,io,math
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'assets/environment_3d/hospital_door_kit'
EXPECTED={'room_closed','room_open','room_damaged','double_closed','double_open','fire_closed','fire_open'}
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}; SZ={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def read(p):
 b=p.read_bytes(); magic,ver,total=struct.unpack_from('<4sII',b); assert (magic,ver,total)==(b'glTF',2,len(b)); n,t=struct.unpack_from('<I4s',b,12); assert t==b'JSON'; j=json.loads(b[20:20+n]); pos=20+n; n2,t=struct.unpack_from('<I4s',b,pos); assert t==b'BIN\0' and pos+8+n2==len(b); data=b[pos+8:]; assert j['buffers'][0]['byteLength']<=len(data)
 def acc(i):
  a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; assert v.get('buffer',0)==0; dtype=np.dtype(DT[a['componentType']]); width=SZ[a['type']]; stride=v.get('byteStride',dtype.itemsize*width); start=v.get('byteOffset',0)+a.get('byteOffset',0); end=start+(a['count']-1)*stride+width*dtype.itemsize; assert end<=v.get('byteOffset',0)+v['byteLength']<=len(data); return np.ndarray((a['count'],width),dtype=dtype,buffer=data,offset=start,strides=(stride,dtype.itemsize)).copy()
 for im in j.get('images',[]):
  v=j['bufferViews'][im['bufferView']]; raw=data[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]; img=Image.open(io.BytesIO(raw)); img.load(); assert img.width>0 and img.height>0
 tris=vertices=0
 for mesh in j['meshes']:
  for pr in mesh['primitives']:
   a=pr['attributes']; v=acc(a['POSITION']); normal=acc(a['NORMAL']); uv=acc(a['TEXCOORD_0']); tang=acc(a['TANGENT']); ix=acc(pr['indices']).ravel(); assert np.isfinite(v).all() and np.isfinite(normal).all() and np.isfinite(uv).all() and np.isfinite(tang).all(); assert len(v)==len(normal)==len(uv)==len(tang); assert ix.max()<len(v) and len(ix)%3==0; xyz=v[ix.reshape(-1,3)]; area=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1); assert np.all(area>1e-10), (p.name,float(area.min())); assert np.allclose(np.linalg.norm(normal,axis=1),1,atol=1e-4); assert np.allclose(np.linalg.norm(tang[:,:3],axis=1),1,atol=1e-4); assert np.allclose(np.sum(normal*tang[:,:3],axis=1),0,atol=1e-4); assert np.all(np.isin(tang[:,3],[-1,1])); tris+=len(ix)//3; vertices+=len(v)
 return {'id':p.stem,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'meshes':len(j['meshes']),'vertices':vertices,'triangles':tris,'embedded_images':len(j.get('images',[])),'nodes':len(j['nodes'])}
def main():
 files=list(OUT.glob('*.glb')); assert {p.stem for p in files}==EXPECTED; rows=[read(p) for p in sorted(files)]; assert len({x['sha256'] for x in rows})==7
 provenance=json.loads((ROOT/'assets/residential_quality/PROVENANCE.json').read_text(encoding='utf8')); checks=[]
 for entry in [provenance['color_derivatives'][0],provenance['assets'][0]['maps']['normal_opengl']]:
  path=ROOT/entry['path']; actual=hashlib.sha256(path.read_bytes()).hexdigest(); assert actual==entry['sha256']; checks.append({'path':entry['path'],'sha256':actual,'license':'CC0-1.0'})
 report={'checks':'PASS: GLB lengths/accessor bounds/indices/finiteness/nondegenerate triangles/normal tangent orthogonality/UV/image decode/hash', 'models':rows,'source_textures':checks,'limitations':['Not a collision, gap, pivot, hardware-support or visual test.','Dimensions and pivot are artistic proposals.','Mixar/Godot runtime and human aesthetic acceptance are separate.']}; (OUT/'validation.json').write_text(json.dumps(report,indent=2),encoding='utf8'); print(json.dumps(report,indent=2))
if __name__=='__main__': main()
