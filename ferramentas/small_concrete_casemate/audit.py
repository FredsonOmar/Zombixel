#!/usr/bin/env python3
"""Independent GLB geometry audit. Usage: audit.py MODEL.glb --report audit-result.json
Self-test: audit.py --self-test --report audit-selftest.json
Requires numpy. Coordinates: glTF X=source X, Y=source Z, Z=-source Y.
Reports are exclusive-create and must be under this asset's output/audit* path.
"""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = (ROOT / 'output' / 'campground-canvas-ridge-tent').resolve()
NAMES = ['groundsheet', 'roof_left', 'roof_right', 'skirt_left', 'skirt_right',
         'rear', 'front_left', 'front_right', 'support_front_left',
         'support_front_right', 'support_rear_left', 'support_rear_right', 'ridge']
PAIRS = [('roof_left','roof_right'), ('roof_left','skirt_left'), ('roof_right','skirt_right'),
         ('roof_left','rear'), ('roof_right','rear'), ('roof_left','front_left'),
         ('roof_right','front_right'), ('ridge','roof_left'), ('ridge','roof_right'),
         ('support_front_left','front_left'), ('support_front_right','front_right'),
         ('support_rear_left','rear'), ('support_rear_right','rear'),
         ('groundsheet','skirt_left'), ('groundsheet','skirt_right')]
COMP = {5120:('b',1),5121:('B',1),5122:('h',2),5123:('H',2),5125:('I',4),5126:('f',4)}
WIDTH = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}


def load(path):
    data = path.read_bytes()
    if len(data)<20 or data[:4]!=b'glTF': raise ValueError('not a GLB')
    magic, version, size = struct.unpack_from('<4sII',data)
    if version != 2 or size != len(data): raise ValueError('invalid GLB version/length')
    pos=12; doc=None; binary=None
    while pos < size:
        if pos+8>size: raise ValueError('truncated chunk header')
        n, typ=struct.unpack_from('<II',data,pos); pos+=8
        if pos+n>size: raise ValueError('truncated chunk')
        chunk=data[pos:pos+n]; pos+=n
        if typ==0x4e4f534a: doc=json.loads(chunk.decode('utf8'))
        elif typ==0x004e4942: binary=chunk
    if doc is None or binary is None: raise ValueError('missing JSON or BIN chunk')
    if len(doc.get('buffers',[])) != 1 or 'uri' in doc['buffers'][0]: raise ValueError('only embedded single-buffer GLBs supported')
    def accessor(i):
        a=doc['accessors'][i]
        if 'sparse' in a or 'bufferView' not in a: raise ValueError('sparse/missing bufferView unsupported')
        v=doc['bufferViews'][a['bufferView']]
        if v.get('buffer',0)!=0: raise ValueError('external buffer unsupported')
        fmt, unit=COMP[a['componentType']]; width=WIDTH[a['type']]
        stride=v.get('byteStride',unit*width); offset=v.get('byteOffset',0)+a.get('byteOffset',0)
        if stride < unit*width or a.get('normalized',False): raise ValueError('unsupported accessor layout')
        if a['count'] and (offset < v.get('byteOffset',0) or offset+(a['count']-1)*stride+unit*width > v.get('byteOffset',0)+v['byteLength'] or offset+(a['count']-1)*stride+unit*width>len(binary)): raise ValueError('accessor out of bounds')
        return np.array([struct.unpack_from('<'+fmt*width,binary,offset+j*stride) for j in range(a['count'])])
    def transform(node):
        if 'matrix' in node: return np.array(node['matrix'],float).reshape((4,4),order='F')
        t=np.eye(4); t[:3,3]=node.get('translation',[0,0,0]); x,y,z,w=node.get('rotation',[0,0,0,1]);
        r=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)], [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)], [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        t[:3,:3]=r @ np.diag(node.get('scale',[1,1,1])); return t
    parts={}; mirrored=[]
    nodes=doc.get('nodes',[]); seen=set()
    def visit(i,parent,ancestors):
        if i in ancestors: raise ValueError('node cycle')
        node=nodes[i]; m=parent@transform(node)
        if 'mesh' in node:
            mesh=doc['meshes'][node['mesh']]; name=node.get('name',mesh.get('name',''))
            if name in parts: raise ValueError('duplicate mesh node name: '+name)
            tris=[]; norms=[]
            det=float(np.linalg.det(m[:3,:3]))
            if abs(det)<1e-12: raise ValueError('singular transform: '+name)
            if det<0: mirrored.append(name)
            for prim in mesh['primitives']:
                if prim.get('mode',4)!=4: raise ValueError('non-triangle primitive: '+name)
                attrs=prim['attributes']; p=accessor(attrs['POSITION']).astype(float)
                if p.shape[1]!=3: raise ValueError('POSITION not VEC3')
                p=(np.c_[p,np.ones(len(p))]@m.T)[:,:3]
                idx=accessor(prim['indices']).reshape(-1).astype(int) if 'indices' in prim else np.arange(len(p))
                if len(idx)%3 or np.any(idx<0) or np.any(idx>=len(p)): raise ValueError('invalid triangle indices')
                tris.append(p[idx].reshape(-1,3,3))
                if 'NORMAL' in attrs:
                    n=accessor(attrs['NORMAL']).astype(float) @ np.linalg.inv(m[:3,:3]); norms.append(n[idx].reshape(-1,3,3))
                else: norms.append(None)
            parts[name]=(np.concatenate(tris), None if any(n is None for n in norms) else np.concatenate(norms))
        for child in node.get('children',[]): visit(child,m,ancestors|{i})
        seen.add(i)
    scenes=doc.get('scenes',[])
    if not scenes: raise ValueError('no scene')
    for i in scenes[doc.get('scene',0)].get('nodes',[]): visit(i,np.eye(4),set())
    return data,parts,mirrored


def ray_hits(tris, origin, direction):
    # Moller-Trumbore, double sided. Positive ray distances only.
    e1=tris[:,1]-tris[:,0]; e2=tris[:,2]-tris[:,0]
    h=np.cross(np.broadcast_to(direction,e2.shape),e2); a=np.einsum('ij,ij->i',e1,h)
    ok=np.abs(a)>1e-10; f=np.zeros_like(a); f[ok]=1/a[ok]
    s=origin-tris[:,0]; u=f*np.einsum('ij,ij->i',s,h); q=np.cross(s,e1)
    v=f*np.einsum('j,ij->i',direction,q); t=f*np.einsum('ij,ij->i',e2,q)
    return int(np.count_nonzero(ok & (u>=-1e-9)&(v>=-1e-9)&(u+v<=1+1e-9)&(t>1e-8)))


def normal_stats(tris,normals):
    if not np.isfinite(tris).all(): return {'passed':False,'error':'nonfinite positions'}
    cross=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]); lengths=np.linalg.norm(cross,axis=1); valid=lengths>1e-10
    if normals is None: return {'passed':False,'error':'missing NORMAL','degenerate':int((~valid).sum())}
    if not np.isfinite(normals).all(): return {'passed':False,'error':'nonfinite normals'}
    nl=np.linalg.norm(normals,axis=2); good=nl>1e-12
    face=np.zeros_like(cross); face[valid]=cross[valid]/lengths[valid,None]
    dot=np.einsum('ijk,ik->ij',normals,face); dot=np.divide(dot,nl,out=np.zeros_like(dot),where=good)
    wrong=(dot<=0)&valid[:,None]
    return {'passed':bool(valid.all() and good.all() and not wrong.any() and np.max(np.abs(nl-1))<=0.01), 'triangles':len(tris), 'degenerate':int((~valid).sum()), 'bad_hemisphere_corners':int(wrong.sum()), 'max_normal_length_error':float(np.max(np.abs(nl-1)))}


