#!/usr/bin/env python3
"""Independent GLB geometry audit; JSON on stdout, nonzero on failure.

Run: python ferramentas/concrete_helipad/test_assets.py --model path/to/model.glb
     python ferramentas/concrete_helipad/test_assets.py --self-test
Coordinates: glTF Y-up, south = +Z. Dimensions in metres. Contact is a
finite triangle-sampling test, not a physics or aviation certification.
Requires numpy. Only embedded binary GLB buffers and triangle primitives are
supported; unsupported encodings fail closed rather than being silently ignored.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = ROOT / 'output/concrete-helipad/round-a/heliponto_concreto.glb'
REQUIRED = ['Deck', 'Approach', 'H_Left', 'H_Right', 'H_Bar'] + [f'Ring_{i:02}' for i in range(16)] + [f'Marker_{i:02}' for i in range(5)]
CONTACT = 0.001
SAMPLE_STEP = 0.025  # finite footprint sampling spacing, NOT a 1 mm coverage guarantee
EPS = 1e-5


def load_glb(path):
    raw = Path(path).read_bytes()
    if len(raw) < 20 or raw[:4] != b'glTF':
        raise ValueError('not a GLB')
    magic, version, length = struct.unpack_from('<4sII', raw)
    if version != 2 or length != len(raw):
        raise ValueError('invalid GLB version or length')
    chunks = []
    p = 12
    while p < len(raw):
        if p + 8 > len(raw):
            raise ValueError('truncated chunk header')
        n, kind = struct.unpack_from('<I4s', raw, p); p += 8
        if p + n > len(raw) or n % 4:
            raise ValueError('invalid chunk length')
        chunks.append((kind, raw[p:p+n])); p += n
    if not chunks or chunks[0][0] != b'JSON' or sum(k == b'JSON' for k, _ in chunks) != 1 or sum(k == b'BIN\0' for k, _ in chunks) != 1:
        raise ValueError('expected one JSON and one BIN chunk')
    doc = json.loads(chunks[0][1].decode('utf-8'))
    binary = next(v for k, v in chunks if k == b'BIN\0')
    if len(doc.get('buffers', [])) != 1 or doc['buffers'][0].get('uri') or doc['buffers'][0]['byteLength'] > len(binary):
        raise ValueError('expected one embedded buffer')
    if doc.get('extensionsRequired'):
        raise ValueError('required glTF extensions are not supported')
    return doc, binary, hashlib.sha256(raw).hexdigest()


def accessor(doc, binary, idx):
    a = doc['accessors'][idx]
    if 'sparse' in a or 'bufferView' not in a or a.get('normalized'):
        raise ValueError('unsupported sparse, implicit or normalized accessor')
    view = doc['bufferViews'][a['bufferView']]
    if view.get('buffer', 0) != 0 or view.get('extensions'):
        raise ValueError('unsupported buffer view')
    types = {5120:'i1', 5121:'u1', 5122:'<i2', 5123:'<u2', 5125:'<u4', 5126:'<f4'}
    dims = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4}
    dt = np.dtype(types[a['componentType']]); count = int(a['count']); width = dims[a['type']]
    stride = view.get('byteStride', width * dt.itemsize)
    off = view.get('byteOffset', 0) + a.get('byteOffset', 0)
    end = off + (count - 1) * stride + width * dt.itemsize if count else off
    if count < 0 or stride < width * dt.itemsize or off < view.get('byteOffset', 0) or end > view.get('byteOffset', 0) + view['byteLength'] or end > len(binary):
        raise ValueError('accessor outside buffer view')
    return np.ndarray((count, width), dtype=dt, buffer=binary, offset=off, strides=(stride, dt.itemsize)).copy()


def transform(node):
    if 'matrix' in node:
        if any(k in node for k in ('translation','rotation','scale')):
            raise ValueError('matrix and TRS both present')
        m = np.asarray(node['matrix'], dtype=float).reshape((4,4), order='F')
    else:
        t = np.asarray(node.get('translation', [0,0,0]), dtype=float)
        s = np.asarray(node.get('scale', [1,1,1]), dtype=float)
        x,y,z,w = np.asarray(node.get('rotation', [0,0,0,1]), dtype=float)
        if abs(x*x+y*y+z*z+w*w-1) > 1e-4:
            raise ValueError('non-unit quaternion')
        r = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)], [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)], [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        m = np.eye(4); m[:3,:3] = r @ np.diag(s); m[:3,3] = t
    if not np.isfinite(m).all() or not np.allclose(m[3], [0,0,0,1], atol=1e-7) or abs(np.linalg.det(m[:3,:3])) < 1e-12:
        raise ValueError('invalid, non-affine or singular transform')
    return m


def extract(doc, binary):
    if doc.get('animations') or doc.get('skins'):
        raise ValueError('animated or skinned geometry unsupported')
    nodes = doc['nodes']; scenes = doc['scenes']; scene = scenes[doc.get('scene', 0)]
    found = {}; seen = set()
    def visit(i, parent):
        if i in seen: raise ValueError('node cycle or multiple parents')
        seen.add(i); node = nodes[i]; world = parent @ transform(node)
        if 'mesh' in node:
            name = node.get('name', '')
            if not name or name in found: raise ValueError('missing or duplicate mesh node name: ' + name)
            if 'weights' in node: raise ValueError('morph weights unsupported')
            vs = []; fs = []; ns = []; offset = 0
            for prim in doc['meshes'][node['mesh']]['primitives']:
                if prim.get('mode', 4) != 4 or prim.get('extensions') or prim.get('targets'):
                    raise ValueError(name + ': unsupported primitive')
                attrs = prim['attributes']
                pos = accessor(doc, binary, attrs['POSITION']).astype(float)
                if pos.shape[1] != 3 or not np.isfinite(pos).all(): raise ValueError(name + ': bad positions')
                if 'NORMAL' not in attrs: raise ValueError(name + ': missing normals')
                normal = accessor(doc, binary, attrs['NORMAL']).astype(float)
                if normal.shape != pos.shape or not np.isfinite(normal).all(): raise ValueError(name + ': invalid normals')
                normal = normal @ np.linalg.inv(world[:3,:3])
                lengths = np.linalg.norm(normal, axis=1)
                if np.any(lengths < 1e-10): raise ValueError(name + ': zero normal')
                normal /= lengths[:,None]
                ind = accessor(doc, binary, prim['indices']).reshape(-1) if 'indices' in prim else np.arange(len(pos))
                if len(ind) % 3 or np.any(ind >= len(pos)): raise ValueError(name + ': invalid indices')
                vs.append(pos @ world[:3,:3].T + world[:3,3]); ns.append(normal); fs.append(ind.astype(int).reshape(-1,3) + offset); offset += len(pos)
            if not vs: raise ValueError(name + ': empty mesh')
            found[name] = (np.concatenate(vs), np.concatenate(fs), np.concatenate(ns))
        for child in node.get('children', []): visit(child, world)
    for i in scene.get('nodes', []): visit(i, np.eye(4))
    return found


def top_height(mesh, x, z):
    v, f, _ = mesh; tri = v[f]; x0,z0 = tri[:,0,0],tri[:,0,2]
    ax,az = tri[:,1,0]-x0,tri[:,1,2]-z0
    bx,bz = tri[:,2,0]-x0,tri[:,2,2]-z0
    det = ax*bz-az*bx; valid = np.abs(det)>1e-12
    det = np.where(valid, det, 1.0)
    u = ((x-x0)*bz-(z-z0)*bx)/det; w = (ax*(z-z0)-az*(x-x0))/det
    valid &= (u >= -1e-7) & (w >= -1e-7) & (u+w <= 1+1e-7)
    if not valid.any(): return None
    y = tri[:,0,1] + u*(tri[:,1,1]-tri[:,0,1]) + w*(tri[:,2,1]-tri[:,0,1])
    return float(np.max(y[valid]))


def audit(parts):
    errors = []; measurements = {}
    def fail(msg): errors.append(msg)
    missing = sorted(set(REQUIRED)-set(parts)); extra = sorted(set(parts)-set(REQUIRED))
    if missing: fail('missing components: ' + ', '.join(missing))
    if extra: fail('unexpected mesh components: ' + ', '.join(extra))
    for name, (v,f,n) in parts.items():
        if len(v) == 0 or len(f) == 0 or not np.isfinite(v).all() or not np.isfinite(n).all():
            fail(name + ': empty or non-finite geometry'); continue
        low = v.min(axis=0); high = v.max(axis=0)
        measurements[name] = {'bounds_min':low.tolist(), 'bounds_max':high.tolist(), 'triangles':len(f)}
        tri = v[f]; cross = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); mag = np.linalg.norm(cross,axis=1)
        if np.any(mag < 1e-10): fail(name + ': degenerate triangles')
        else:
            geometric = cross / mag[:,None]
            dots = np.sum(geometric[:,None,:]*n[f],axis=2)
            if np.any(dots < -0.01): fail(name + ': normals oppose triangle winding')
        # Weld export seams geometrically; count directed edges to catch holes,
        # inconsistent winding and non-manifold topology per named component.
        _, ids = np.unique(np.round(v / EPS).astype(np.int64), axis=0, return_inverse=True)
        wf = ids[f]; edges = Counter(); directed = Counter()
        for a,b,c in wf:
            for x,y in ((a,b),(b,c),(c,a)):
                edges[tuple(sorted((int(x),int(y))))] += 1; directed[(int(x),int(y))] += 1
        bad = sum(count != 2 or directed[(a,b)] != 1 or directed[(b,a)] != 1 for (a,b),count in edges.items())
        if bad: fail(f'{name}: {bad} boundary/non-manifold/orientation edges')
        vol = float(np.einsum('ij,ij->i', tri[:,0], np.cross(tri[:,1],tri[:,2])).sum()/6)
        if vol <= 1e-9: fail(name + ': non-positive signed volume')
        # Connected components by welded shared edges, not by summed mesh volume.
        adjacency = [[] for _ in f]; owners = {}
        for fi, (a,b,c) in enumerate(wf):
            for x,y in ((a,b),(b,c),(c,a)):
                owners.setdefault(tuple(sorted((int(x),int(y)))), []).append(fi)
        for group in owners.values():
            for fi in group[1:]:
                adjacency[group[0]].append(fi); adjacency[fi].append(group[0])
        unseen=set(range(len(f))); solids=[]
        while unseen:
            stack=[unseen.pop()]; faces=[]
            while stack:
                i=stack.pop(); faces.append(i)
                for j in adjacency[i]:
                    if j in unseen: unseen.remove(j); stack.append(j)
            face_set=set(faces)
            bad_solid=sum(1 for edge, group in owners.items() if any(i in face_set for i in group) and (len(group)!=2 or directed[edge]!=1 or directed[(edge[1],edge[0])]!=1))
            t=tri[faces]; volume=float(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)
            solids.append({'triangles':len(faces),'bad_edges':bad_solid,'signed_volume_m3':volume})
            if bad_solid or volume <= 1e-9: fail(f'{name}: disconnected solid {len(solids)} invalid: {bad_solid} bad edges, signed volume {volume:.9g}')
        measurements[name]['disconnected_solids']=solids
    if 'Deck' not in measurements: return errors, measurements
    deck = parts['Deck']; d0=np.array(measurements['Deck']['bounds_min']); d1=np.array(measurements['Deck']['bounds_max']); top=d1[1]
    if abs(d0[1]) > CONTACT: fail('Deck: bottom is not ground-supported at y=0')
    if not (12.8 <= d1[0]-d0[0] <= 13.2 and 12.8 <= d1[2]-d0[2] <= 13.2): fail('Deck: X/Z span must be approximately 13 m')
    if abs(d0[0]+d1[0]) > 0.1 or abs(d0[2]+d1[2]) > 0.1: fail('Deck: expected centered octagon')
    # Top outline must be an eight-vertex convex octagon; remove collinear
    # points from the convex hull so triangulation and split seams are harmless.
    v=deck[0]; pts=sorted(set((round(float(x),5),round(float(z),5)) for x,y,z in v if abs(y-top)<1e-4))
    def turn(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    def half(seq):
        h=[]
        for p in seq:
            while len(h)>=2 and turn(h[-2],h[-1],p)<=1e-5: h.pop()
            h.append(p)
        return h
    hull=half(pts)[:-1]+half(reversed(pts))[:-1] if len(pts)>=3 else []
    measurements['Deck']['top_hull_vertices'] = len(hull)
    if len(hull)!=8: fail('Deck: top outline is not octagonal')
    if 'Approach' in measurements:
        a0=np.array(measurements['Approach']['bounds_min']); a1=np.array(measurements['Approach']['bounds_max'])
        if abs(a0[1])>CONTACT: fail('Approach: bottom is not ground-supported')
        if a1[2] <= d1[2]+0.1 or a0[2] > d1[2]+CONTACT or a1[0] < d0[0] or a0[0] > d1[0]: fail('Approach: must meet south (+Z) edge and extend outward')
        if abs(a1[1]-top)>CONTACT: fail('Approach: top not level with deck')
    for name in REQUIRED[2:]:
        if name not in measurements: continue
        v,f,_=parts[name]; lo=np.array(measurements[name]['bounds_min']); hi=np.array(measurements[name]['bounds_max'])
        # Sample actual bottom-facing triangles, not an AABB or a ray originating inside deck.
        tri=v[f]; cr=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); bottoms=tri[cr[:,1] < -1e-10]
        samples=[]
        for t in bottoms:
            # Include vertices, edges and an interior barycentric lattice.
            steps=max(1,int(math.ceil(max(np.linalg.norm(t[i,[0,2]]-t[j,[0,2]]) for i,j in ((0,1),(1,2),(2,0)))/SAMPLE_STEP)))
            for i in range(steps+1):
                for j in range(steps+1-i):
                    samples.append((1-(i+j)/steps)*t[0]+(i/steps)*t[1]+(j/steps)*t[2])
        if not samples: fail(name + ': no downward support faces'); continue
        gaps=[]; unsupported=0
        for x,y,z in samples:
            h=top_height(deck,x,z)
            # Markers may stand outside the pad on the ground, but not float.
            if h is None and name.startswith('Marker_'): h=0.0
            if h is None: unsupported+=1; continue
            gap=y-h; gaps.append(gap)
            if gap < -CONTACT or gap > CONTACT: unsupported+=1
        measurements[name]['support_samples']=len(samples); measurements[name]['unsupported_samples']=unsupported
        if gaps: measurements[name]['support_gap_range']=[min(gaps),max(gaps)]
        if unsupported: fail(f'{name}: {unsupported}/{len(samples)} bottom samples unsupported or penetrating (tolerance {CONTACT} m)')
        if lo[1] < -CONTACT: fail(name + ': below ground')
        if name.startswith(('H_','Ring_')) and hi[1] > top+0.25: fail(name + ': marking exceeds 0.25 m clearance above deck')
    return errors, measurements


def box(x0,x1,y0,y1,z0,z1):
    v=np.array([[x0,y0,z0],[x1,y0,z0],[x1,y0,z1],[x0,y0,z1],[x0,y1,z0],[x1,y1,z0],[x1,y1,z1],[x0,y1,z1]],float)
    f=np.array([[0,1,2],[0,2,3],[4,6,5],[4,7,6],[0,4,5],[0,5,1],[1,5,6],[1,6,2],[2,6,7],[2,7,3],[3,7,4],[3,4,0]])
    # Expand vertices so each corner carries the corresponding face normal.
    return faceted(v,f)


def faceted(v,f):
    t=v[f]; cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); normals=cross/np.linalg.norm(cross,axis=1)[:,None]
    return t.reshape(-1,3),np.arange(len(f)*3).reshape(-1,3),np.repeat(normals,3,axis=0)


def fixture():
    # Regular octagonal prism with 13m axis span, top at 0.2m.
    a=6.5; b=a*(math.sqrt(2)-1); xy=[(-b,-a),(b,-a),(a,-b),(a,b),(b,a),(-b,a),(-a,b),(-a,-b)]
    v=np.array([[x,y,z] for y in (0,.2) for x,z in xy]); f=[]
    for i in range(1,7): f.extend([(0,i,i+1),(8,8+i+1,8+i)])
    for i in range(8): j=(i+1)%8; f.extend([(i,8+i,8+j),(i,8+j,j)])
    p={'Deck':faceted(v,np.array(f)), 'Approach':box(-1,1,0,.2,6.45,8)}
    for i,name in enumerate(REQUIRED[2:]):
        x=-2+(i%6)*.7; z=-2+(i//6)*.7
        p[name]=box(x,x+.15,.2,.21,z,z+.15)
    return p


def self_test():
    p=fixture(); tests={}
    tests['valid_fixture'] = not audit(p)[0]
    def mutated(name, value):
        q=dict(p)
        if value is None: del q[name]
        else: q[name]=value
        return audit(q)[0]
    tests['missing_specific_ring'] = any('Ring_03' in e for e in mutated('Ring_03',None))
    v,f,n=p['H_Left']; tests['floating_h'] = any('H_Left' in e and 'unsupported' in e for e in mutated('H_Left',(v+np.array([0,.2,0]),f,n)))
    tests['open_mesh'] = any('boundary' in e for e in mutated('H_Bar',(p['H_Bar'][0],p['H_Bar'][1][1:],p['H_Bar'][2])))
    tests['inverted_normals'] = any('normals oppose' in e for e in mutated('Ring_01',(p['Ring_01'][0],p['Ring_01'][1],-p['Ring_01'][2])))
    tests['north_approach'] = any('south' in e for e in mutated('Approach',box(-1,1,0,.2,-8,-6.45)))
    v,f,n=p['Marker_00']; tests['floating_marker'] = any('unsupported' in e for e in mutated('Marker_00',(v+np.array([0,.2,0]),f,n)))
    v,f,n=p['Ring_00'];    tests['excess_clearance'] = any('clearance' in e for e in mutated('Ring_00',(v+np.array([0,.3,0]),f,n)))
    v,f,n=p['H_Left']; tests['two_mm_gap'] = any('H_Left' in e and 'unsupported' in e for e in mutated('H_Left',(v+np.array([0,.002,0]),f,n)))
    v,f,n=p['Approach']; tests['two_mm_approach_gap'] = any('south' in e for e in mutated('Approach',(v+np.array([0,0,.052]),f,n)))
    v,f,n=p['H_Bar']; b,bf,bn=box(3,3.2,.2,.3,3,3.2); tests['inverted_disconnected_solid'] = any('disconnected solid' in e for e in mutated('H_Bar',(np.concatenate((v,b)),np.concatenate((f,bf[:,::-1]+len(v))),np.concatenate((n,-bn)))))
    # Exercise accessors and hierarchy as well as the in-memory mesh auditor.
    v,f,n=p['H_Left']; vp=v.astype('<f4').tobytes(); npart=n.astype('<f4').tobytes(); ip=f.astype('<u4').tobytes(); data=vp+npart+ip
    doc={'buffers':[{'byteLength':len(data)}], 'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':len(vp)},{'buffer':0,'byteOffset':len(vp),'byteLength':len(npart)},{'buffer':0,'byteOffset':len(vp)+len(npart),'byteLength':len(ip)}], 'accessors':[{'bufferView':0,'componentType':5126,'count':len(v),'type':'VEC3'},{'bufferView':1,'componentType':5126,'count':len(n),'type':'VEC3'},{'bufferView':2,'componentType':5125,'count':f.size,'type':'SCALAR'}], 'meshes':[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1},'indices':2}]}], 'nodes':[{'translation':[2,0,0],'children':[1]},{'name':'H_Left','translation':[0,1,0],'mesh':0}], 'scenes':[{'nodes':[0]}]}
    actual=extract(doc,data)['H_Left']
    tests['accessor_hierarchy_transform'] = np.allclose(actual[0],v+np.array([2,1,0])) and np.array_equal(actual[1],f)
    return {'mode':'self-test','passed':all(tests.values()),'tests':tests,'fixture_errors':audit(p)[0]}


def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--model',type=Path,default=DEFAULT); parser.add_argument('--self-test',action='store_true'); args=parser.parse_args()
    if args.self_test: result=self_test()
    else:
        result={'model':str(args.model),'passed':False,'sha256':None,'tests':0,'measurements':{},'errors':[],'limitations':['Finite 25mm maximum projected triangle-edge sampling; contact gap tolerance 1mm; coverage is not exhaustive.', 'Ground is the y=0 plane; south is +Z.', 'Only static embedded triangle GLB geometry supported.', 'Not structural, collision, renderer or aviation certification.']}
        try:
            doc,binary,digest=load_glb(args.model); result['sha256']=digest
            parts=extract(doc,binary); result['errors'],result['measurements']=audit(parts)
            # Count per-mesh topology groups and marking support groups, not samples.
            result['tests']=len(result['measurements'])+sum('support_samples' in m for m in result['measurements'].values())
            result['measurements']['test_count_definition']='one topology group per mesh plus one sampled support group per marking'
            spec=importlib.util.spec_from_file_location('helipad_full_interfaces',Path(__file__).parent/'test_interfaces.py')
            supplement=importlib.util.module_from_spec(spec);spec.loader.exec_module(supplement)
            proof=supplement.run(args.model)
            result['interface_supplement']=proof
            result['tests']+=proof['tests']
            if not proof['passed'] or proof['sha256']!=digest:
                result['errors'].append('Interface coverage/clearance controls failed: '+str(proof['errors']))
            result['passed']=not result['errors']
        except (OSError,ValueError,KeyError,IndexError,TypeError,struct.error,np.linalg.LinAlgError) as exc:
            result['errors'].append(f'{type(exc).__name__}: {exc}')
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    return 0 if result['passed'] else 1

if __name__ == '__main__': sys.exit(main())
