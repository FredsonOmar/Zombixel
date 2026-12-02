"""Exact material-domain audit of active GLB triangles, identity nodes required."""
import json,struct
import numpy as np
import acceptance as a

def groups(raw):
    n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);off=20+n;length,kind=struct.unpack_from('<II',raw,off);assert kind==0x004e4942;bin=raw[off+8:off+8+length]
    def acc(i):
        x=d['accessors'][i];v=d['bufferViews'][x['bufferView']];fmt={5126:'f',5125:'I',5123:'H',5121:'B'}[x['componentType']];unit=struct.calcsize(fmt);width={'VEC3':3,'SCALAR':1}[x['type']];start=v.get('byteOffset',0)+x.get('byteOffset',0);stride=v.get('byteStride',width*unit)
        return np.array([struct.unpack_from('<'+fmt*width,bin,start+j*stride) for j in range(x['count'])])
    rows=[]
    for node in d['nodes']:
        if 'mesh' not in node:continue
        assert not any(k in node for k in ('matrix','rotation','translation','scale','children')),'Unexpected transform: use world-space reader'
        for p in d['meshes'][node['mesh']]['primitives']:
            v=acc(p['attributes']['POSITION']);ix=acc(p['indices']).astype(int).reshape(-1,3);t=v[ix][:,:,[0,2,1]]*np.array([1,-1,1]);rows.append((node['name'],d['materials'][p['material']]['name'],t))
    return d,rows

def observe(rows,spec):
    expected={};counts={};errors=[]
    for name,part in spec['parts'].items():
        verts=np.array(part['vertices']);faces=[]
        for i,ix in enumerate(part['faces']):
            p=verts[ix];n=a.c.unit(np.cross(p[1]-p[0],p[2]-p[0]));normal=a.project(p,n);area=a.c.area(normal);mat=part.get('per_face_material',[part['material']]*len(part['faces']))[i]
            faces.append((p,n,normal,mat));expected[(name,mat)]=expected.get((name,mat),0)+area
        for node,material,tris in rows:
            if node!=name:continue
            for tri in tris:
                hits=[];area=np.linalg.norm(np.cross(tri[1]-tri[0],tri[2]-tri[0]))/2
                for poly,n,projected,mat in faces:
                    if np.max(abs((tri-poly[0])@n))>a.T:continue
                    overlap=a.c.area(a.c.clip(a.project(tri,n),projected))
                    if abs(overlap-area)<a.T*sum(np.linalg.norm(x-y) for x,y in zip(tri,np.roll(tri,-1,axis=0))):hits.append(mat)
                if len(hits)!=1 or hits[0]!=material:errors.append(dict(node=node,material=material,nominal_candidates=hits))
                counts[(node,material)]=counts.get((node,material),0)+area
    if set(counts)!=set(expected):errors.append('material semantic domains mismatch')
    for key,area in expected.items():
        if abs(counts.get(key,0)-area)>a.T*100:errors.append('material area mismatch '+str(key))
    return dict(passed=not errors,errors=errors,areas=[dict(node=k[0],material=k[1],expected_m2=v,actual_m2=counts.get(k,0)) for k,v in expected.items()])

def verify(raw,spec):
    d,rows=groups(raw);r=observe(rows,spec)
    swapped=[(n,'dome_bluegrey' if mat=='shutter_dark' else mat,t) for n,mat,t in rows]
    r['painted_strip_removed_red']=not observe(swapped,spec)['passed']
    r['passed'] &= r['painted_strip_removed_red']
    return d,r
