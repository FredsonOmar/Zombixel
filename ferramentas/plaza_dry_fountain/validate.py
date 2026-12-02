"""Offline GLB geometry audit; no engine import or rendering is performed."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import struct

import numpy as np
from PIL import Image

ROOT = Path('C:/Projects/jogo godot 2')
DEFAULT = ROOT / 'assets/environment_3d/plaza_dry_fountain/chafariz_seco.glb'
OUTPUT = ROOT / 'output/plaza-dry-fountain/validation.json'


def load_glb(path):
    data = Path(path).read_bytes()
    magic, version, total = struct.unpack_from('<4sII', data)
    if magic != b'glTF' or version != 2 or total != len(data):
        raise ValueError('Invalid GLB header or length')
    pos, chunks = 12, {}
    while pos < len(data):
        length, typ = struct.unpack_from('<I4s', data, pos)
        pos += 8
        if pos + length > len(data):
            raise ValueError('Truncated chunk')
        chunks[typ] = data[pos:pos + length]
        pos += length
    doc = json.loads(chunks[b'JSON'].decode('utf-8'))
    return doc, chunks.get(b'BIN\x00', b''), data


def accessor(doc, blob, index):
    a = doc['accessors'][index]
    if 'sparse' in a:
        raise ValueError('Sparse accessors not supported')
    bv = doc['bufferViews'][a['bufferView']]
    if bv.get('buffer', 0) != 0:
        raise ValueError('External buffers not supported')
    dtype = {5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    width = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    dt = np.dtype(dtype)
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = bv.get('byteStride', width * dt.itemsize)
    count = a['count']
    end = start + (count - 1) * stride + width * dt.itemsize if count else start
    if end > bv.get('byteOffset', 0) + bv['byteLength'] or end > len(blob):
        raise ValueError('Accessor exceeds bufferView')
    out = np.ndarray((count, width), dtype=dt, buffer=blob, offset=start, strides=(stride, dt.itemsize)).copy()
    if a.get('normalized') and dt.kind in 'iu':
        out = out.astype(float) / np.iinfo(dt).max
        if dt.kind == 'i': out = np.maximum(out, -1)
    return out


def node_matrix(node):
    if 'matrix' in node:
        return np.array(node['matrix'], dtype=float).reshape((4,4), order='F')
    x,y,z,w = node.get('rotation', [0,0,0,1])
    r = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)], [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)], [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    m = np.eye(4); m[:3,:3] = r @ np.diag(node.get('scale',[1,1,1])); m[:3,3] = node.get('translation',[0,0,0])
    return m


def instances(doc):
    scenes = doc.get('scenes', [])
    roots = scenes[doc.get('scene',0)].get('nodes',[]) if scenes else []
    def walk(i, parent, ancestry):
        if i in ancestry: raise ValueError('Node cycle')
        n = doc['nodes'][i]; m = parent @ node_matrix(n)
        if 'mesh' in n: yield i, n, m
        for child in n.get('children',[]): yield from walk(child,m,ancestry | {i})
    for i in roots: yield from walk(i,np.eye(4),set())


def vertical_hits(triangles, x, z, y_start):
    """Intersect downward rays with triangle surfaces, not their bounding boxes."""
    if not len(triangles): return np.array([])
    a,b,c = triangles[:,0,:], triangles[:,1,:], triangles[:,2,:]
    den = (b[:,2]-c[:,2])*(a[:,0]-c[:,0]) + (c[:,0]-b[:,0])*(a[:,2]-c[:,2])
    valid = np.abs(den)>1e-12
    d = np.where(valid,den,1)
    u = ((b[:,2]-c[:,2])*(x-c[:,0])+(c[:,0]-b[:,0])*(z-c[:,2]))/d
    v = ((c[:,2]-a[:,2])*(x-c[:,0])+(a[:,0]-c[:,0])*(z-c[:,2]))/d
    h = u*a[:,1]+v*b[:,1]+(1-u-v)*c[:,1]
    return np.sort(h[valid & (u>=-1e-8) & (v>=-1e-8) & (u+v<=1+1e-8) & (h<=y_start+1e-8)])[::-1]


def tangent_stats(p,n,t,uv,idx):
    a,b,c = p[idx[:,0]], p[idx[:,1]], p[idx[:,2]]
    du,dv = uv[idx[:,1]]-uv[idx[:,0]], uv[idx[:,2]]-uv[idx[:,0]]
    det = du[:,0]*dv[:,1]-du[:,1]*dv[:,0]
    good = np.abs(det)>1e-12
    e1,e2 = b-a,c-a
    safe = np.where(good,det,1)[:,None]
    T = (e1*dv[:,1,None]-e2*du[:,1,None])/safe
    B = (e2*du[:,0,None]-e1*dv[:,0,None])/safe
    ns,ts = n[idx].reshape(-1,3),t[idx].reshape(-1,4)
    lensn,lens = np.linalg.norm(ns,axis=1),np.linalg.norm(ts[:,:3],axis=1)
    nn = ns/np.maximum(lensn[:,None],1e-30); tt=ts[:,:3]/np.maximum(lens[:,None],1e-30)
    Td=np.repeat(T,3,axis=0); Bd=np.repeat(B,3,axis=0); mask=np.repeat(good,3)
    tdlen=np.linalg.norm(Td,axis=1); bdlen=np.linalg.norm(Bd,axis=1)
    mask &= (tdlen>1e-12)&(bdlen>1e-12)
    # Remove the normal component before comparing per-vertex smooth tangents.
    proj=Td-nn*np.sum(nn*Td,axis=1)[:,None]; plen=np.linalg.norm(proj,axis=1)
    mask &= plen>1e-12
    alignment=np.sum(tt*proj,axis=1)/np.maximum(plen,1e-30)
    handed=np.sum(np.cross(nn,tt)*Bd,axis=1)*ts[:,3]
    return {'corners':len(ns),'uv_degenerate_triangles':int((~good).sum()),'checked_corners':int(mask.sum()),'normal_nonunit':int((np.abs(lensn-1)>0.02).sum()),'tangent_nonunit':int((np.abs(lens-1)>0.02).sum()),'nonorthogonal':int((np.abs(np.sum(nn*tt,axis=1))>0.05).sum()),'invalid_w':int((np.abs(np.abs(ts[:,3])-1)>0.001).sum()),'opposed_tangent':int((mask & (alignment < -0.1)).sum()),'wrong_handedness':int((mask & (handed < -1e-10)).sum())}


def audit(path):
    doc, blob, raw = load_glb(path)
    result={'file':str(path),'sha256':hashlib.sha256(raw).hexdigest(),'nodes':[], 'materials':doc.get('materials',[]),'images':[], 'issues':[], 'limitations':['Finite ray samples do not certify all cavity or physical support.', 'No engine import, collision, render or aesthetic approval.']}
    alltri=[]; allpoints=[]
    for ni,node,m in instances(doc):
        mesh=doc['meshes'][node['mesh']]
        for pi,prim in enumerate(mesh['primitives']):
            if prim.get('mode',4)!=4: raise ValueError('Only TRIANGLES primitives supported')
            attrs=prim['attributes']; p=accessor(doc,blob,attrs['POSITION']).astype(float)
            ind=accessor(doc,blob,prim['indices']).ravel().astype(int) if 'indices' in prim else np.arange(len(p))
            if len(ind)%3 or np.any(ind>=len(p)): raise ValueError('Invalid triangle indices')
            ix=ind.reshape(-1,3); world=(np.c_[p,np.ones(len(p))] @ m.T)[:,:3]; tri=world[ix]
            alltri.append(tri); allpoints.append(world)
            cross=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); area=np.linalg.norm(cross,axis=1)
            entry={'node':node.get('name',str(ni)),'mesh':mesh.get('name',str(node['mesh'])),'primitive':pi,'material':prim.get('material'),'vertices':len(p),'triangles':len(ix),'bounds':[world.min(axis=0).tolist(),world.max(axis=0).tolist()],'degenerate_triangles':int((area<1e-10).sum()),'transform':m.tolist()}
            if not np.isfinite(world).all(): result['issues'].append('Non-finite POSITION: '+entry['node'])
            if entry['degenerate_triangles']: result['issues'].append('Degenerate triangles: '+entry['node'])
            if 'NORMAL' in attrs:
                n=accessor(doc,blob,attrs['NORMAL']).astype(float)
                lengths=np.linalg.norm(n,axis=1)
                entry['normals']={'nonfinite':int((~np.isfinite(n)).sum()),'nonunit':int((np.abs(lengths-1)>0.02).sum())}
                if entry['normals']['nonfinite'] or entry['normals']['nonunit']: result['issues'].append('Invalid normals: '+entry['node'])
                if 'TANGENT' in attrs and 'TEXCOORD_0' in attrs:
                    t=accessor(doc,blob,attrs['TANGENT']).astype(float); uv=accessor(doc,blob,attrs['TEXCOORD_0']).astype(float)
                    entry['tangents']=tangent_stats(p,n,t,uv,ix)
                    if not np.isfinite(t).all() or not np.isfinite(uv).all(): result['issues'].append('Nonfinite tangent/UV: '+entry['node'])
                    if any(entry['tangents'][k] for k in ('normal_nonunit','tangent_nonunit','nonorthogonal','invalid_w','opposed_tangent','wrong_handedness')): result['issues'].append('Tangent basis mismatch: '+entry['node'])
                else: entry['tangents']='missing tangent or TEXCOORD_0'
            else: result['issues'].append('Missing NORMAL: '+entry['node'])
            result['nodes'].append(entry)
    if not alltri: raise ValueError('No scene triangles')
    triangles=np.concatenate(alltri); points=np.concatenate(allpoints)
    result['bounds']=[points.min(axis=0).tolist(),points.max(axis=0).tolist()]
    result['triangles']=len(triangles)
    # Ring sampled between central pedestal and cavity wall; origin just above rim
    # deliberately excludes the higher bowl and any decorative upper geometry.
    rays=[]
    for radius in (0.95,1.2,1.45):
        for i in range(16):
            angle=2*math.pi*i/16; x,z=radius*math.cos(angle),radius*math.sin(angle)
            hits=vertical_hits(triangles,x,z,0.74)
            rays.append({'x':round(x,5),'z':round(z,5),'first_y':round(float(hits[0]),6) if len(hits) else None})
    bad=[r for r in rays if r['first_y'] is None or not (0.20 <= r['first_y'] <= 0.42)]
    result['cavity']={'description':'48 downward triangle rays at radii 0.95/1.20/1.45 m, origin y=0.74, floor target y=0.20..0.42 m', 'rays':rays,'failures':len(bad)}
    if bad: result['issues'].append(f'Cavity floor rays outside target: {len(bad)}/48')
    # Sample the pedestal immediately below the specified bowl bottom. A ray starts
    # below the bowl, so a bowl surface cannot by itself count as a support hit.
    # This measures an assumed contact plane, not structural connectivity.
    support=[]
    for radius in (0.1, 0.2, 0.3):
        for i in range(12):
            angle=2*math.pi*i/12; x,z=radius*math.cos(angle),radius*math.sin(angle)
            hits=vertical_hits(triangles,x,z,1.349)
            support.append({'x':round(x,5),'z':round(z,5),'first_y':round(float(hits[0]),6) if len(hits) else None})
    result['support']={'description':'36 downward rays below nominal bowl bottom y=1.35 m, radii 0.1/0.2/0.3 m; report gap to nominal underside, not proof of contact','rays':support,'within_0_10m':sum(r['first_y'] is not None and r['first_y']>=1.25 for r in support)}
    result['support_candidates']=[{'node':e['node'],'bounds':e['bounds']} for e in result['nodes'] if any(k in e['node'].lower() for k in ('bowl','taca','taça','pedestal','column','coluna','base','bacia'))]
    for i,image in enumerate(doc.get('images',[])):
        if 'bufferView' in image:
            bv=doc['bufferViews'][image['bufferView']]; payload=blob[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]
        elif image.get('uri','').startswith('data:'):
            import base64
            payload=base64.b64decode(image['uri'].split(',',1)[1])
        else:
            uri=image.get('uri',''); target=(Path(path).parent/uri).resolve()
            if not uri or not target.is_relative_to(Path(path).parent.resolve()): raise ValueError('Invalid external image path')
            payload=target.read_bytes()
        with Image.open(io.BytesIO(payload)) as im:
            im.load(); result['images'].append({'index':i,'name':image.get('name'),'size':list(im.size),'mode':im.mode,'format':im.format,'sha256':hashlib.sha256(payload).hexdigest()})
    result['status']='issues' if result['issues'] else 'pass_with_limitations'
    return result


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('path',nargs='?',type=Path,default=DEFAULT); parser.add_argument('--output',type=Path,default=OUTPUT); args=parser.parse_args()
    result=audit(args.path); args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({'status':result['status'],'issues':result['issues'],'bounds':result['bounds'],'triangles':result['triangles'],'images':len(result['images']),'output':str(args.output)},indent=2))
    return 1 if result['issues'] else 0

if __name__=='__main__': raise SystemExit(main())
