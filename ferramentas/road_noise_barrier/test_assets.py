"""Audit the exported barrier; no dependency on the authoring application.

Box-specific tests are enabled only after proving every transformed triangle is on
an axis-aligned box face and the face triangulations cover that face exactly.
This is not a structural, acoustic, renderer, or physics-engine certification.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

TOL = .001
EPS = 2e-6


def load_glb(path):
    raw = path.read_bytes()
    magic, version, length = struct.unpack_from('<4sII', raw)
    if magic != b'glTF' or version != 2 or length != len(raw):
        raise ValueError('invalid GLB header')
    pos, chunks = 12, {}
    while pos < len(raw):
        n, typ = struct.unpack_from('<I4s', raw, pos)
        pos += 8
        if pos + n > len(raw):
            raise ValueError('truncated GLB chunk')
        chunks[typ] = raw[pos:pos+n]
        pos += n
    doc = json.loads(chunks[b'JSON'])
    binary = chunks.get(b'BIN\0', b'')
    if len(doc.get('buffers', [])) != 1 or doc['buffers'][0].get('uri'):
        raise ValueError('external/multiple buffers unsupported')
    if len(binary) < doc['buffers'][0]['byteLength']:
        raise ValueError('truncated BIN')
    types = {5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
    widths = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
    def accessor(i):
        a = doc['accessors'][i]
        if 'sparse' in a or 'bufferView' not in a:
            raise ValueError('sparse or missing bufferView unsupported')
        view = doc['bufferViews'][a['bufferView']]
        if view.get('buffer',0) != 0:
            raise ValueError('unsupported buffer')
        dt = np.dtype(types[a['componentType']]); width = widths[a['type']]
        start = view.get('byteOffset',0) + a.get('byteOffset',0)
        stride = view.get('byteStride',dt.itemsize*width)
        count = a['count']; end = start + (count-1)*stride + dt.itemsize*width if count else start
        if end > view.get('byteOffset',0)+view['byteLength'] or end > len(binary):
            raise ValueError('accessor exceeds bufferView')
        return np.ndarray((count,width),dtype=dt,buffer=binary,offset=start,strides=(stride,dt.itemsize)).copy()
    def matrix(n):
        if 'matrix' in n:
            return np.array(n['matrix'], dtype=float).reshape((4,4),order='F')
        x,y,z,w = n.get('rotation',[0,0,0,1]); s = n.get('scale',[1,1,1]); t = n.get('translation',[0,0,0])
        r = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)], [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)], [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        m = np.eye(4); m[:3,:3] = r @ np.diag(s); m[:3,3] = t
        return m
    parts = {}; seen = set()
    def visit(index, parent, stack):
        if index in stack or index in seen:
            raise ValueError('cyclic or multiply parented node')
        seen.add(index); node = doc['nodes'][index]; transform = parent @ matrix(node)
        if not np.isfinite(transform).all() or abs(np.linalg.det(transform[:3,:3])) < 1e-12:
            raise ValueError('invalid/singular transform')
        if 'mesh' in node:
            name = node.get('name','')
            if not name or name in parts:
                raise ValueError('missing/duplicate component node name')
            vertices=[]; faces=[]; materials=[]
            for p in doc['meshes'][node['mesh']]['primitives']:
                if p.get('mode',4) != 4 or 'POSITION' not in p['attributes']:
                    raise ValueError('non-triangle primitive or missing POSITION')
                v=accessor(p['attributes']['POSITION']).astype(float)
                if v.shape[1] != 3 or not np.isfinite(v).all(): raise ValueError('invalid POSITION')
                v=(np.column_stack((v,np.ones(len(v)))) @ transform.T)[:,:3]
                f=accessor(p['indices']).reshape(-1) if 'indices' in p else np.arange(len(v))
                if len(f)%3 or len(f) == 0 or np.max(f)>=len(v): raise ValueError('invalid triangle indices')
                faces.extend((f.reshape(-1,3)+len(vertices)).tolist()); vertices.extend(v.tolist()); materials.append(p.get('material'))
            parts[name]={'v':np.array(vertices),'f':np.array(faces,dtype=int),'materials':materials}
        for child in node.get('children',[]): visit(child,transform,stack | {index})
    scenes=doc.get('scenes',[])
    for node in scenes[doc.get('scene',0)].get('nodes',[]): visit(node,np.eye(4),set())
    return raw,doc,parts


def box_proof(p):
    v,f=p['v'],p['f']; lo=v.min(axis=0); hi=v.max(axis=0); size=hi-lo
    if np.any(size < EPS): return False, 'zero extent', None
    # Weld attribute seams, but reject coordinates not at actual box corners.
    corner=np.where(abs(v-lo)<EPS,0,np.where(abs(v-hi)<EPS,1,-1))
    if np.any(corner<0): return False,'vertex not at box corner',None
    ids=corner[:,0]*4+corner[:,1]*2+corner[:,2]
    if len(set(ids)) != 8: return False,'missing corners',None
    edges=Counter(); adjacency=defaultdict(set); areas=defaultdict(float); volume=0.; triangles=set()
    for face in f:
        a,b,c=map(int,ids[face]); key=tuple(sorted((a,b,c)))
        if len(set(key))<3 or key in triangles: return False,'degenerate/duplicate triangle',None
        triangles.add(key); tri=v[face]; cross=np.cross(tri[1]-tri[0],tri[2]-tri[0]); area=np.linalg.norm(cross)/2
        if area < 1e-12: return False,'degenerate triangle',None
        fixed=[axis for axis in range(3) if np.ptp(corner[face,axis])==0]
        if len(fixed)!=1: return False,'triangle not on one box face',None
        axis=fixed[0]; side=int(corner[face[0],axis]); normal=np.zeros(3); normal[axis]=1 if side else -1
        if np.dot(cross,normal)<=0: return False,'inward or inconsistent winding',None
        areas[(axis,side)]+=area
        volume += np.dot(tri[0],np.cross(tri[1],tri[2]))/6
        for x,y in ((a,b),(b,c),(c,a)):
            edges[(min(x,y),max(x,y), x<y)]+=1; adjacency[x].add(y); adjacency[y].add(x)
    for a,b in {(x,y) for x,y,_ in edges}:
        if edges[(a,b,True)]!=1 or edges[(a,b,False)]!=1: return False,'nonmanifold/open edge or inconsistent winding',None
    reached=set(); todo=[0]
    while todo:
        x=todo.pop()
        if x not in reached: reached.add(x); todo.extend(adjacency[x]-reached)
    if len(reached)!=8: return False,'disconnected shell',None
    if len(f)!=12: return False,'unexpected face triangulation',None
    for axis in range(3):
        expected=float(np.prod(np.delete(size,axis)))
        for side in (0,1):
            if abs(areas[(axis,side)]-expected)>max(1e-9,expected*1e-5): return False,'incomplete/overlapping face',None
    if abs(volume-np.prod(size)) > max(1e-8,np.prod(size)*1e-5): return False,'bad signed volume',None
    return True,'', (lo,hi)


def ray_triangle(origin, direction, tri):
    a,b,c=tri; e1=b-a; e2=c-a; h=np.cross(direction,e2); det=np.dot(e1,h)
    if abs(det)<1e-12: return None
    inv=1/det; s=origin-a; u=inv*np.dot(s,h)
    if u < -1e-9 or u > 1+1e-9: return None
    q=np.cross(s,e1); vv=inv*np.dot(direction,q)
    if vv < -1e-9 or u+vv > 1+1e-9: return None
    t=inv*np.dot(e2,q)
    return t if t>=-1e-9 else None


def triangle_contact(a,b, axis, sign, shift=0.0):
    """Ray query on real target triangles from projected interior samples of source face.

    Axis is the expected contact normal, sign points from source to target.
    Sample a grid over the actual common face; closed proven boxes make this exact
    for a nonzero rectangle, with distance measured on triangles, not the AABB.
    """
    alo,ahi=a['box']; blo,bhi=b['box']; alo=alo.copy(); ahi=ahi.copy()
    alo[axis]+=shift; ahi[axis]+=shift
    uv=[i for i in range(3) if i!=axis]
    low=np.maximum(alo[uv],blo[uv]); high=np.minimum(ahi[uv],bhi[uv])
    if np.any(high-low <= EPS): return False, None
    origin=np.zeros(3); origin[uv]=(low+high)/2
    origin[axis]=ahi[axis] if sign>0 else alo[axis]
    direction=np.zeros(3); direction[axis]=sign
    hits=[]
    probe=origin-direction*EPS
    for face in b['f']:
        t=ray_triangle(probe,direction,b['v'][face])
        if t is not None: hits.append(float(t))
    # Verify source point is on an actual transformed source triangle too.
    source=origin.copy(); source[axis]-=shift
    backwards=-direction
    source_ok=any((t is not None and abs(t)<EPS) for t in (ray_triangle(source,backwards,a['v'][face]) for face in a['f']))
    d=max(0.,min(hits)-EPS) if hits else None
    return bool(source_ok and d is not None and d<=TOL+EPS),d


def audit(path):
    errors=[]; measurements={'limitations':['Box proof required for all geometry; unsupported shapes fail closed.', 'Finite sampled opacity rays are not a physical acoustic or renderer certification.', 'No Godot import, visual review, performance or engineering certification.']}; tests=0
    def check(ok,msg):
        nonlocal tests
        tests+=1
        if not ok: errors.append(msg)
    raw,doc,parts=load_glb(path)
    expected={f'{kind}_{i}' for i in range(1,5) for kind in ('Footing','Base_plate','Post')}
    expected|={f'{kind}_{i}' for i in range(1,4) for kind in ('Lower_support','Opaque_panel','Top_cap')}
    expected|={f'Rib_{i}_{j}_{side}' for i in range(1,4) for j in range(1,9) for side in ('front','rear')}
    check(set(parts)==expected,'inventory mismatch: missing=%s extra=%s' % (sorted(expected-set(parts)),sorted(set(parts)-expected)))
    measurements['inventory']={'actual':len(parts),'expected':len(expected),'names':sorted(parts)}
    bad=[]
    for name,p in parts.items():
        ok,reason,box=box_proof(p); check(ok,f'{name}: box/closed/winding: {reason}')
        if ok: p['box']=box
        else: bad.append(name)
    measurements['geometry']={'triangles':sum(len(p['f']) for p in parts.values()),'box_proved':len(parts)-len(bad),'unproved':bad}
    materials=doc.get('materials',[]); images=doc.get('images',[])
    check(len(materials)==4,'expected four materials')
    check(not images and not doc.get('textures',[]),'unexpected image/texture resources')
    for name,p in parts.items():
        check(all(isinstance(i,int) and 0<=i<len(materials) for i in p['materials']),f'{name}: invalid/missing material')
    for i,m in enumerate(materials):
        check(m.get('alphaMode','OPAQUE')=='OPAQUE' and m.get('pbrMetallicRoughness',{}).get('baseColorFactor',[1,1,1,1])[3]>=1, f'material {i} not opaque')
    measurements['resources']={'materials':[m.get('name','') for m in materials], 'images':len(images),'textures':len(doc.get('textures',[]))}
    relations=[]
    def rel(a,b,axis,sign): relations.append((a,b,axis,sign))
    for i in range(1,5):
        rel(f'Base_plate_{i}',f'Footing_{i}',1,-1); rel(f'Post_{i}',f'Base_plate_{i}',1,-1)
    for i in range(1,4):
        panel=f'Opaque_panel_{i}'; support=f'Lower_support_{i}'; cap=f'Top_cap_{i}'
        rel(panel,support,1,-1); rel(panel,f'Post_{i}',0,-1); rel(panel,f'Post_{i+1}',0,1); rel(cap,panel,1,-1)
        rel(support,f'Post_{i}',0,-1); rel(support,f'Post_{i+1}',0,1)
        # Each is a specific opposing-face attachment in the authored box layout.
        rel(support,f'Base_plate_{i}',1,-1); rel(support,f'Base_plate_{i+1}',1,-1)
        rel(cap,f'Post_{i}',0,-1); rel(cap,f'Post_{i+1}',0,1)
        for j in range(1,9):
            for side,sign in (('front',-1),('rear',1)):
                # glTF maps Blender Y to negative Z
                rib=f'Rib_{i}_{j}_{side}'
                rel(rib,panel,2,sign)
                rel(rib,support,1,-1); rel(rib,cap,1,1)
    def relation_contact(scene,a,b,axis,sign,shift=0.):
        if a not in scene or b not in scene:
            return False, None
        return triangle_contact(scene[a],scene[b],axis,sign,shift)
    distances=[]; negatives=0
    for a,b,axis,sign in relations:
        if a not in parts or b not in parts or 'box' not in parts[a] or 'box' not in parts[b]:
            check(False,f'{a} -> {b}: cannot evaluate contact'); continue
        ok,d=relation_contact(parts,a,b,axis,sign)
        check(ok,f'{a} -> {b}: missing contact within 1 mm (distance={d})')
        if d is not None: distances.append(d)
        # Remove only the named supporting component from a shallow scene copy.
        mutated=parts.copy(); del mutated[b]
        removed,_=relation_contact(mutated,a,b,axis,sign)
        check(ok and not removed,f'{a} -> {b}: removal mutation not validated (baseline={ok})'); negatives+=1
        moved,_=relation_contact(parts,a,b,axis,sign,shift=-sign*.002)
        check(ok and not moved,f'{a} -> {b}: 2 mm separation mutation not validated (baseline={ok})'); negatives+=1
    measurements['contact_graph']={'relations':len(relations),'negative_mutations':negatives,'tolerance_m':TOL,'maximum_measured_gap_m':max(distances) if distances else None}
    allowed={frozenset((a,b)):(a,b,axis,sign) for a,b,axis,sign in relations}
    names=sorted(parts); overlaps=[]; coplanar=[]; contacts=[]; same_facing=[]; zero_area=0; pairs=0
    for i,a in enumerate(names):
        if 'box' not in parts[a]: continue
        for b in names[i+1:]:
            if 'box' not in parts[b]: continue
            pairs+=1; alo,ahi=parts[a]['box']; blo,bhi=parts[b]['box']
            lo=np.maximum(alo,blo); hi=np.minimum(ahi,bhi); ext=hi-lo
            for axis in range(3):
                uv=[k for k in range(3) if k!=axis]
                if np.all(ext[uv]>EPS):
                    for side in (0,1):
                        if abs((alo,ahi)[side][axis]-(blo,bhi)[side][axis])<=EPS:
                            same_facing.append([a,b,axis,side,ext[uv].tolist()])
            if np.all(ext>EPS): overlaps.append([a,b,ext.tolist()])
            elif np.all(ext>=-EPS):
                if sum(ext>EPS)<2:
                    zero_area+=1
                else:
                    edge=allowed.get(frozenset((a,b)))
                    axis=int(np.argmin(ext))
                    if edge and edge[2]==axis and relation_contact(parts,*edge)[0]:
                        contacts.append([a,b,axis,ext.tolist()])
                    else: coplanar.append([a,b,ext.tolist()])
    check(not overlaps,f'positive-volume intersections: {overlaps}')
    check(not coplanar,f'unexpected coplanar face contacts: {coplanar}')
    check(not same_facing,f'coincident same-facing outer surfaces: {same_facing}')
    measurements['pairwise']={'pairs_checked':pairs,'positive_volume_intersections':overlaps,'intended_face_contacts':contacts,'zero_area_contacts':zero_area,'unexpected_coplanar':coplanar,'coincident_same_facing_surfaces':same_facing,'method':'all pairs of triangle-proved boxes; explicit named directional graph edges require triangle contact; zero-area edge/point contacts harmless; same-facing coincident faces tested separately'}
    # Rays through panel face, away from ribs, on a regular interior grid.
    ray_count=0; misses=[]
    for i in range(1,4):
        name=f'Opaque_panel_{i}'
        if name not in parts or 'box' not in parts[name]: continue
        p=parts[name]; lo,hi=p['box']
        for x in np.linspace(lo[0]+.01,hi[0]-.01,13):
            for y in np.linspace(lo[1]+.01,hi[1]-.01,13):
                for sign in (-1,1):
                    origin=np.array([x,y,lo[2]-.01 if sign>0 else hi[2]+.01]); direction=np.array([0.,0.,float(sign)])
                    ray_count+=1
                    if not any(ray_triangle(origin,direction,p['v'][f]) is not None for f in p['f']): misses.append([name,float(x),float(y),sign])
    check(not misses and ray_count==1014,f'panel opacity-ray misses or incomplete sampling: {len(misses)}, rays={ray_count}')
    measurements['opacity']={'panel_face_rays':ray_count,'misses':len(misses),'method':'13x13 per panel per direction against transformed triangles'}
    # The authored screen intentionally has a ground-level opening between the
    # concrete footings, below the support.  Probe finite front-to-back segments
    # against every exported triangle, not an AABB or just the panel mesh.
    def segment_hits(scene, origin, direction, length):
        hits=[]
        for name,p in scene.items():
            for f in p['f']:
                t=ray_triangle(origin,direction,p['v'][f])
                if t is not None and t <= length+EPS:
                    hits.append(name); break
        return hits
    opening=[]; controls=[]; opening_mutations=[]
    for i in range(1,4):
        left=f'Footing_{i}'; right=f'Footing_{i+1}'; panel=f'Opaque_panel_{i}'
        if any(n not in parts or 'box' not in parts[n] for n in (left,right,panel)):
            check(False,f'bay {i}: opening probes unavailable'); continue
        x0=parts[left]['box'][1][0]; x1=parts[right]['box'][0][0]
        check(x1-x0>.02,f'bay {i}: no space between footings')
        for x in np.linspace(x0+.01,x1-.01,5):
            for y in (.025,.1,.175):
                for sign in (-1,1):
                    origin=np.array([x,y,-sign*.4]); direction=np.array([0.,0.,float(sign)])
                    hits=segment_hits(parts,origin,direction,.8)
                    opening.append([i,float(x),y,sign,hits])
                    # Insert a translated copy of real panel triangles into this
                    # opening; this must turn the identical query into a hit.
                    p=parts[panel]; center=(p['box'][0]+p['box'][1])/2
                    offset=np.array([x-center[0],y-center[1],0.])
                    blocker={'v':p['v']+offset,'f':p['f']}
                    mutated_scene=parts.copy(); mutated_scene['inserted_panel_triangles']=blocker
                    mhits=segment_hits(mutated_scene,origin,direction,.8)
                    opening_mutations.append([i,float(x),y,sign,'inserted_panel_triangles' in mhits])
            for sign in (-1,1):
                origin=np.array([x,.25,-sign*.4]); direction=np.array([0.,0.,float(sign)])
                controls.append([i,float(x),sign,segment_hits(parts,origin,direction,.8)])
    check(len(opening)==90 and all(not r[-1] for r in opening),'ground opening rays blocked or incomplete')
    check(len(opening_mutations)==90 and all(r[-1] for r in opening_mutations),'inserted triangle blocker not detected by every opening ray')
    check(len(controls)==30 and all(f'Lower_support_{r[0]}' in r[-1] for r in controls),'support blocked controls missed or incomplete')
    measurements['ground_openings']={'rays':opening,'blocker_mutations':opening_mutations,'support_blocked_controls':controls,'method':'five x positions strictly between footing boxes, heights 0.025/0.100/0.175 m and both directions; finite 0.8 m segments against all transformed triangles; inserted real translated panel triangles as per-ray negative; support controls at 0.25 m'}
    if bad: check(False,'pairwise, contacts and rays incomplete because non-box component(s) could not be proved')
    # Audit-only extension of the frozen export; no change to the geometry recipe.
    spec=importlib.util.spec_from_file_location('_barrier_full_quality',Path(__file__).parent/'test_quality.py')
    quality=importlib.util.module_from_spec(spec);spec.loader.exec_module(quality)
    proof=quality.run(path)
    tests+=proof['tests']
    if not proof['passed'] or proof['sha256']!=hashlib.sha256(raw).hexdigest():
        errors.append('Resource/datum/full-seat supplement: '+str(proof['errors']))
    return {'passed':not errors,'sha256':hashlib.sha256(raw).hexdigest(),'tests':tests,'measurements':measurements,'quality_supplement':proof,'errors':errors}


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--model',required=True); args=parser.parse_args()
    try: result=audit(Path(args.model))
    except Exception as exc:
        path=Path(args.model)
        result={'passed':False,'sha256':hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None,'tests':0,'measurements':{},'errors':[f'audit could not complete: {type(exc).__name__}: {exc}']}
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))
    return 0 if result['passed'] else 1

if __name__=='__main__': sys.exit(main())
