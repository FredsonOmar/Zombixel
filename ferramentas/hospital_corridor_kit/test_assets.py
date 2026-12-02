"""Focused offline validation of actual exported glTF and corridor clearance."""
import json, struct, math, io, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2]; D=R/'assets/environment_3d/hospital_corridor_kit'; report=json.loads((D/'PROVENANCE.json').read_text(encoding='utf8')); results=[]
for record in report['models']:
    p=D/record['file']; raw=p.read_bytes(); assert hashlib.sha256(raw).hexdigest()==record['sha256']; magic,ver,total=struct.unpack_from('<III',raw); assert (magic,ver,total)==(0x46546c67,2,len(raw))
    n,typ=struct.unpack_from('<II',raw,12); assert typ==0x4e4f534a; doc=json.loads(raw[20:20+n]); off=20+n; size,typ=struct.unpack_from('<II',raw,off); assert typ==0x004e4942 and off+8+size==len(raw); data=raw[off+8:]; assert doc['buffers'][0]['byteLength']<=len(data)
    for v in doc['bufferViews']: assert v.get('byteOffset',0)+v['byteLength']<=doc['buffers'][0]['byteLength']
    def acc(idx):
        a=doc['accessors'][idx]; v=doc['bufferViews'][a['bufferView']]; width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]; dt={5126:'<f4',5125:'<u4'}[a['componentType']]; count=a['count']*width; offset=a.get('byteOffset',0); assert offset+np.dtype(dt).itemsize*count<=v['byteLength']; r=np.frombuffer(data,dtype=dt,count=count,offset=v.get('byteOffset',0)+offset).reshape(-1,width); assert np.isfinite(r).all(); return r
    for i in range(len(doc['accessors'])): acc(i)
    for im in doc['images']:
        v=doc['bufferViews'][im['bufferView']]; image=Image.open(io.BytesIO(data[v['byteOffset']:v['byteOffset']+v['byteLength']])); image.load(); assert image.width>0 and image.height>0
    for mat in doc['materials'][:2]:
        assert 'baseColorTexture' in mat['pbrMetallicRoughness'] and 'metallicRoughnessTexture' in mat['pbrMetallicRoughness'] and 'normalTexture' in mat
    triangles=0; walls=[]; slabs=[]
    for mesh in doc['meshes']:
        q=mesh['primitives'][0]; at=q['attributes']; pos=acc(at['POSITION']); normal=acc(at['NORMAL']); uv=acc(at['TEXCOORD_0']); tan=acc(at['TANGENT']); ind=acc(q['indices']).flatten(); assert len(pos)==len(normal)==len(uv)==len(tan) and len(ind)%3==0 and ind.max()<len(pos)
        assert np.allclose(np.linalg.norm(normal,axis=1),1,atol=1e-4) and np.allclose(np.linalg.norm(tan[:,:3],axis=1),1,atol=1e-4) and np.allclose((normal*tan[:,:3]).sum(axis=1),0,atol=1e-4) and np.all(np.abs(tan[:,3])==1)
        tri=pos[ind].reshape(-1,3,3); area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1); assert (area>1e-9).all(); triangles+=len(tri)
        bounds=(pos.min(axis=0),pos.max(axis=0))
        if mesh['name'] in ('wall','corner junction'): walls.append(bounds)
        if mesh['name']=='floor slab': slabs.append(bounds)
    assert triangles==record['triangles']
    cells={(0,0),*(tuple(a) for a in record['arms'])}; assert len(slabs)==len(cells)
    for x,z in cells:
        assert any(np.allclose(lo, [3*x-1.5,-.2,3*z-1.5],atol=1e-5) and np.allclose(hi,[3*x+1.5,0,3*z+1.5],atol=1e-5) for lo,hi in slabs)
    # Centerline plus 2.4m-wide traversable route at height 0.1..2.2, including every mouth.
    for dx,dz in record['arms']:
        for t in np.linspace(0,4.5,91):
            for lateral in np.linspace(-1.2,1.2,13):
                x=dx*t-dz*lateral; z=dz*t+dx*lateral
                assert not any(lo[0]+1e-5<x<hi[0]-1e-5 and lo[2]+1e-5<z<hi[2]-1e-5 and lo[1]<2.2 and hi[1]>.1 for lo,hi in walls), (p.name,x,z)
    results.append({'file':p.name,'triangles':triangles,'images':len(doc['images']),'floor_slabs':len(slabs),'clear_arms':len(record['arms'])})
for source in report['sources']:
    for role in ('diffuse','normal_opengl','roughness'):
        m=source['maps'][role]; assert hashlib.sha256((R/m['path']).read_bytes()).hexdigest()==m['sha256']; assert source['license']=='CC0-1.0'
print(json.dumps({'status':'PASS','models':results,'source_hashes_and_license':'PASS','note':'2.4 m sampled corridor centerline, square slab extents; Godot import not tested'},indent=2))
