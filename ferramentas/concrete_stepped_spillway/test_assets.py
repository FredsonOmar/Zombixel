#!/usr/bin/env python3
"""Independent GLB spillway geometry gate. Prints JSON only; never writes files.

Coordinates in measurements are Blender axes (X width, Y length, Z up),
assuming the conventional Blender glTF export (x, z, -y). Tolerance: 1e-5.
Run: python ferramentas/concrete_stepped_spillway/test_assets.py --model path.glb
Use --self-test for in-memory positive/negative observer controls.
"""
import argparse
import collections
import hashlib
import importlib.util
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('corridor_audit', ROOT / 'ferramentas/hospital_corridors/validate.py')
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)
TOL = 1e-5
SECTIONS = ['upper'] + [f'{i:02}' for i in range(1, 8)] + ['lower']
EXPECTED = {f'{kind}_{suffix}' for suffix in SECTIONS for kind in ('bed', 'curb_L', 'curb_R')}


def mat(node):
    if 'matrix' in node:
        return np.array(node['matrix'], dtype=float).reshape((4, 4), order='F')
    t = np.array(node.get('translation', [0, 0, 0]), dtype=float)
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    q = math.sqrt(x*x+y*y+z*z+w*w)
    if abs(q-1) > 1e-5:
        raise ValueError('node quaternion is not unit length')
    r = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                  [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                  [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    m = np.eye(4); m[:3,:3] = r @ np.diag(node.get('scale', [1,1,1])); m[:3,3] = t
    return m


def load(path):
    audit = helper.Audit(path)
    # Audit.run assumes paths within the project; validate accessors/primitives directly
    # so --model also accepts external absolute paths.
    for i in range(len(audit.accessors)):
        audit.accessor(i)
    for i, mesh in enumerate(audit.doc.get('meshes', [])):
        for j, p in enumerate(mesh.get('primitives', [])):
            audit.primitive(p, f'mesh {i} primitive {j}')
    if audit.errors or audit.metrics['degenerate_triangles']:
        raise ValueError('GLB audit: ' + str(audit.errors) + ' degenerate=' + str(audit.metrics['degenerate_triangles']))
    doc = audit.doc; nodes = doc.get('nodes', []); scenes = doc.get('scenes', [])
    if not scenes: raise ValueError('missing scene')
    scene = scenes[doc.get('scene', 0)]; out = {}; active = set(); seen = set()
    def walk(index, parent):
        if index in active or index in seen: raise ValueError('cyclic or multiply parented scene node')
        active.add(index); seen.add(index); node = nodes[index]; world = parent @ mat(node)
        if not np.isfinite(world).all(): raise ValueError('nonfinite transform')
        if 'mesh' in node:
            mesh = doc['meshes'][node['mesh']]; name = node.get('name', mesh.get('name', ''))
            if name in out: raise ValueError('duplicate mesh node name: '+name)
            verts, tris = [], []
            for p in mesh.get('primitives', []):
                if p.get('mode', 4) != 4: raise ValueError(name + ': expected triangle list')
                pos = np.asarray(audit.accessor(p['attributes']['POSITION']), dtype=float)
                for attr in ('NORMAL', 'TEXCOORD_0'):
                    if attr not in p['attributes']:
                        raise ValueError(name + ': missing ' + attr)
                    values = np.asarray(audit.accessor(p['attributes'][attr]), dtype=float)
                    if len(values) != len(pos) or not np.isfinite(values).all():
                        raise ValueError(name + ': invalid ' + attr)
                    if attr == 'NORMAL' and np.any(np.abs(np.linalg.norm(values, axis=1)-1) > 1e-4):
                        raise ValueError(name + ': nonunit normal')
                if not np.isfinite(pos).all(): raise ValueError(name + ': nonfinite positions')
                coords = (world @ np.column_stack((pos, np.ones(len(pos)))).T).T[:,:3]
                coords = coords[:, [0,2,1]] * np.array([1,-1,1])
                ids = [x[0] for x in audit.accessor(p['indices'])] if 'indices' in p else list(range(len(pos)))
                if len(ids)%3: raise ValueError(name + ': invalid triangle count')
                offset = len(verts); verts.extend(coords.tolist())
                tris.extend([[offset+v for v in ids[k:k+3]] for k in range(0,len(ids),3)])
            out[name] = (np.asarray(verts), np.asarray(tris, dtype=int))
        for child in node.get('children', []): walk(child, world)
        active.remove(index)
    for i in scene.get('nodes', []): walk(i, np.eye(4))
    return out, audit.warnings


def box_proof(v, f):
    if len(v)==0 or len(f)==0: raise ValueError('empty mesh')
    lo, hi = v.min(axis=0), v.max(axis=0); size = hi-lo
    if np.any(size <= TOL): raise ValueError('zero extent')
    # Weld split normals/UV vertices using quantized coordinates, then enforce exact
    # corner set, closed oriented two-manifold, and per-face area coverage.
    corners = list(itertools.product((0,1), repeat=3)); ids=[]
    for p in v:
        bits = tuple(int(abs(p[k]-hi[k]) < abs(p[k]-lo[k])) for k in range(3))
        if any(abs(p[k]-(hi[k] if bits[k] else lo[k])) > TOL for k in range(3)):
            raise ValueError('vertex not an AABB corner')
        ids.append(corners.index(bits))
    if set(ids) != set(range(8)): raise ValueError('missing box corner')
    edges = collections.Counter(); directed = collections.Counter(); areas = collections.Counter(); volume = 0.
    for face in f:
        a,b,c = (v[i] for i in face); ia,ib,ic = (ids[i] for i in face)
        cross = np.cross(b-a,c-a); area = np.linalg.norm(cross)/2
        if area <= 1e-12: raise ValueError('degenerate triangle')
        axes = [k for k in range(3) if len({corners[i][k] for i in (ia,ib,ic)}) == 1]
        if len(axes)!=1: raise ValueError('triangle not on exactly one box face')
        k=axes[0]; areas[(k,corners[ia][k])] += area
        for u,w in ((ia,ib),(ib,ic),(ic,ia)):
            edges[tuple(sorted((u,w)))] += 1; directed[(u,w)] += 1
        volume += np.dot(a, np.cross(b,c))/6
    if any(n!=2 for n in edges.values()) or any(directed[(a,b)] != directed[(b,a)] for a,b in edges):
        raise ValueError('not a closed consistently oriented manifold')
    for k in range(3):
        target = size[(k+1)%3]*size[(k+2)%3]
        for side in (0,1):
            if not math.isclose(areas[(k,side)], target, rel_tol=1e-5, abs_tol=1e-8): raise ValueError('box face area mismatch')
    if volume <= 0 or not math.isclose(volume, np.prod(size), rel_tol=1e-5, abs_tol=1e-8):
        raise ValueError(f'nonpositive or wrong signed volume {volume}')
    return {'min': lo.tolist(), 'max': hi.tolist(), 'volume': float(volume), 'triangles': len(f)}


def geometric_checks(boxes):
    errors=[]; measurements={'intersections': [], 'supports': {}, 'clearances': {}, 'bed_top_heights': [], 'datums': {}, 'bed_interfaces': {}, 'coplanar_same_facing': []}
    def fail(msg): errors.append(msg)
    if set(boxes) != EXPECTED:
        fail('inventory mismatch: missing='+str(sorted(EXPECTED-set(boxes)))+' extra='+str(sorted(set(boxes)-EXPECTED)))
    def bounds(n): return np.array(boxes[n]['min']), np.array(boxes[n]['max'])
    for a,b in itertools.combinations(sorted(boxes),2):
        al,ah=bounds(a); bl,bh=bounds(b); overlap=np.minimum(ah,bh)-np.maximum(al,bl)
        if np.all(overlap > TOL):
            measurements['intersections'].append({'a':a,'b':b,'depth':overlap.tolist()})
            fail(f'positive-volume intersection: {a} / {b}')
        # box_proof establishes each face is a complete axis-aligned rectangle.
        # Equal outward-facing planes with positive projected overlap are z-fighting.
        for axis in range(3):
            other=[k for k in range(3) if k != axis]
            for side in (0,1):
                plane_a=(al,ah)[side][axis]; plane_b=(bl,bh)[side][axis]
                if abs(plane_a-plane_b)<=TOL and np.all(overlap[other]>TOL):
                    measurements['coplanar_same_facing'].append([a,b,axis,side])
                    fail(f'same-facing coplanar overlap: {a} / {b}')
    heights=[]
    for s in SECTIONS:
        if 'bed_'+s not in boxes:
            for side in ('L','R'):
                if f'curb_{side}_{s}' in boxes: fail(f'curb_{side}_{s}: unsupported by missing bed_{s}')
            continue
        bl,bh=bounds('bed_'+s); heights.append(float(bh[2])); pair=[]
        measurements['datums']['bed_'+s]=float(bl[2])
        if abs(bl[2])>TOL: fail(f'bed_{s}: foundation datum not zero: {bl[2]}')
        for side in ('L','R'):
            n=f'curb_{side}_{s}'
            if n not in boxes: continue
            cl,ch=bounds(n)
            gap=float(cl[2]-bh[2]); containment=bool(np.all(cl[:2]>=bl[:2]-TOL) and np.all(ch[:2]<=bh[:2]+TOL))
            measurements['supports'][n]={'vertical_gap':gap,'footprint_contained':containment}
            if abs(gap)>TOL or not containment: fail(f'{n}: unsupported by bed_{s} (gap={gap}, contained={containment})')
            pair.append((cl,ch))
        if len(pair)!=2: continue
        left,right=sorted(pair,key=lambda p:p[0][0]); clearance=float(right[0][0]-left[1][0])
        measurements['clearances'][s]=clearance
        if clearance<=TOL: fail(f'{s}: channel has no positive transverse clearance')
        # Full rectangular channel prism from the bed top to the lower curb top,
        # tested against every other assembly box, not just the paired curbs.
        low=np.array([left[1][0],bl[1],bh[2]])
        high=np.array([right[0][0],bh[1],min(left[1][2],right[1][2])])
        for other in boxes:
            if other in (f'bed_{s}', f'curb_L_{s}', f'curb_R_{s}'): continue
            ol,oh=bounds(other)
            if np.all(np.minimum(high,oh)-np.maximum(low,ol)>TOL):
                fail(f'{s}: channel clearance obstructed by {other}')
    measurements['bed_top_heights']=heights
    if len(heights)==len(SECTIONS):
        if abs(heights[0]-heights[1])>TOL or abs(heights[-1]-heights[-2])>TOL:
            fail('apron must be flush with adjacent central landing')
        if any(heights[i] <= heights[i+1]+TOL for i in range(1,len(heights)-2)):
            fail('central bed tops do not strictly descend through six drops')
    for a,b in zip(SECTIONS,SECTIONS[1:]):
        if 'bed_'+a not in boxes or 'bed_'+b not in boxes: continue
        al,ah=bounds('bed_'+a); bl,bh=bounds('bed_'+b)
        gap=float(bl[1]-ah[1]); overlap=np.minimum(ah[[0,2]],bh[[0,2]])-np.maximum(al[[0,2]],bl[[0,2]])
        # Closed-box face coverage is exact here, after box_proof: require
        # the entire smaller mating rectangle, not only nonzero overlap.
        required_width=min(ah[0]-al[0],bh[0]-bl[0]); required_height=min(ah[2]-al[2],bh[2]-bl[2])
        covered=float(np.prod(np.maximum(overlap,0)));required=float(required_width*required_height)
        full=abs(overlap[0]-required_width)<=TOL and abs(overlap[1]-required_height)<=TOL
        measurements['bed_interfaces'][a+'__'+b]={'gap':gap,'overlap':overlap.tolist(),'covered_area_m2':covered,'required_area_m2':required,'entire_smaller_face_covered':bool(full)}
        if abs(gap)>TOL or not full or np.any(overlap<=TOL): fail(f'bed interface {a}/{b} disconnected or incompletely covered')
    return errors, measurements


def synthetic():
    boxes={}
    for i,s in enumerate(SECTIONS):
        z=9-min(max(i,1),7); y=i*2
        for name,lo,hi in [('bed',[0,y,0],[4,y+2,z]),('curb_L',[0,y,z],[.4,y+2,z+.3]),('curb_R',[3.6,y,z],[4,y+2,z+.3])]:
            boxes[f'{name}_{s}']={'min':lo,'max':hi}
    return boxes


def controls(boxes):
    import copy
    result={}
    def trial(label, fn, expected):
        b=copy.deepcopy(boxes); fn(b); errors,_=geometric_checks(b)
        result[label]={'passed':any(expected in e for e in errors),'observed_errors':errors}
    for s in SECTIONS:
        for side in ('L','R'):
            n=f'curb_{side}_{s}'
            trial(n+'_support_removed',lambda b,s=s:b.pop('bed_'+s),n+': unsupported')
            for label,delta in [('raised',.002),('buried',-.002)]:
                trial(n+'_'+label,lambda b,n=n,delta=delta:[b[n][k].__setitem__(2,b[n][k][2]+delta) for k in ('min','max')],n+': unsupported')
        trial('datum_'+s,lambda b,s=s:[b['bed_'+s][k].__setitem__(2,b['bed_'+s][k][2]+.002) for k in ('min','max')],'bed_'+s+': foundation datum')
    for a,b in zip(SECTIONS,SECTIONS[1:]):
        trial('interface_'+a+'_'+b,lambda x,b=b:[x['bed_'+b][k].__setitem__(1,x['bed_'+b][k][1]+.002) for k in ('min','max')],f'bed interface {a}/{b} disconnected')
        trial('interface_partial_width_'+a+'_'+b,lambda x,b=b:[x['bed_'+b][k].__setitem__(0,x['bed_'+b][k][0]+.002) for k in ('min','max')],f'bed interface {a}/{b} disconnected')
    trial('whole_structure_raised',lambda b:[v[k].__setitem__(2,v[k][2]+.1) for v in b.values() for k in ('min','max')],'datum')
    trial('intersection',lambda b:b['curb_L_03']['min'].__setitem__(2,b['curb_L_03']['min'][2]-.1),'intersection')
    trial('height_order',lambda b:b['bed_03']['max'].__setitem__(2,b['bed_02']['max'][2]+.1),'strictly descend')
    trial('blocked_channel',lambda b:b['curb_L_03']['max'].__setitem__(0,b['curb_R_03']['min'][0]),'clearance')
    def cap(b):
        bed=b['bed_03']; l=b['curb_L_03']; r=b['curb_R_03']
        b['synthetic_cap']={'min':[l['max'][0],bed['min'][1],bed['max'][2]+.01], 'max':[r['min'][0],bed['max'][1],bed['max'][2]+.02]}
    trial('whole_assembly_clearance_cap',cap,'channel clearance obstructed by synthetic_cap')
    trial('coplanar_duplicate',lambda b:b.__setitem__('duplicate',copy.deepcopy(b['bed_03'])),'same-facing coplanar overlap')
    def partial(b):
        b['partial']=copy.deepcopy(b['bed_03']); b['partial']['min'][0] += .1; b['partial']['max'][0] -= .1
    trial('coplanar_partial',partial,'same-facing coplanar overlap')
    return result


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--model',type=Path); parser.add_argument('--self-test',action='store_true'); args=parser.parse_args()
    report={'passed':False,'sha256':None,'tests':0,'checks':{},'measurements':{},'errors':[]}
    try:
        if args.self_test:
            boxes=synthetic(); errors, measurements=geometric_checks(boxes)
            report['checks']['synthetic_positive']=not errors; report['errors']+=errors
            v=np.array(list(itertools.product((0.,1.), repeat=3)))
            # Outward winding for the six faces of the unit cube.
            f=np.array([[0,2,3],[0,3,1],[4,5,7],[4,7,6],
                        [0,1,5],[0,5,4],[2,6,7],[2,7,3],
                        [0,4,6],[0,6,2],[1,3,7],[1,7,5]])[:, ::-1]
            box_proof(v,f)
            for label, vv, ff in [('open_box',v,f[:-1]), ('reversed_box',v,f[:,::-1]),
                                  ('noncorner_vertex',v + np.array([[0,.2,0]]+[[0,0,0]]*7),f)]:
                try: box_proof(vv,ff)
                except ValueError: report['checks'][label+'_rejected']=True
                else: report['errors'].append(label+' was incorrectly accepted')
            report['checks']['unit_box_proof']=True
        else:
            if not args.model: raise ValueError('--model is required unless --self-test')
            raw=args.model.read_bytes(); report['sha256']=hashlib.sha256(raw).hexdigest()
            meshes,warnings=load(args.model); report['warnings']=warnings
            report['checks']['inventory']=set(meshes)==EXPECTED
            if not report['checks']['inventory']:
                report['errors'].append('inventory mismatch: missing='+str(sorted(EXPECTED-set(meshes)))+' extra='+str(sorted(set(meshes)-EXPECTED)))
            boxes={}
            for name,(v,f) in meshes.items():
                try: boxes[name]=box_proof(v,f)
                except Exception as exc: report['errors'].append(f'{name}: {exc}')
            report['checks']['closed_positive_axis_aligned_boxes']=len(boxes)==27 and len(meshes)==27
            # Mutate each exported piece itself, not just an invented unit cube.
            topology={}
            for name,(v,f) in meshes.items():
                for label, ff in [('duplicate',np.concatenate((f,f[:1]))),('open',f[:-1]),('inverted',f[:,::-1])]:
                    try: box_proof(v,ff)
                    except ValueError: topology[name+'_'+label]=True
                    else:
                        topology[name+'_'+label]=False
                        report['errors'].append(name+': accepted '+label+' topology mutation')
            report['checks']['piece_topology_controls']=topology
            errors,measurements=geometric_checks(boxes); report['errors']+=errors
            report['measurements']['boxes']=boxes
            report['checks']['geometry']=not errors
        report['measurements'].update(measurements)
        # Controls on the candidate when possible, otherwise exercise a known-valid fixture.
        base=boxes if not geometric_checks(boxes)[0] else synthetic()
        report['checks']['negative_controls']=controls(base)
        if not all(x['passed'] for x in report['checks']['negative_controls'].values()): report['errors'].append('one or more mutation controls failed')
        report['tests']=sum(1 for k,v in report['checks'].items() if not isinstance(v,dict)) + len(report['checks']['negative_controls']) + len(report['checks'].get('piece_topology_controls',{}))
        if not args.self_test:
            channel_spec=importlib.util.spec_from_file_location('_spillway_channel_gate',Path(__file__).parent/'test_channel.py')
            channel=importlib.util.module_from_spec(channel_spec);channel_spec.loader.exec_module(channel)
            proof=channel.run(args.model)
            report['channel_supplement']=proof;report['tests']+=proof['tests']
            if not proof['passed'] or proof['sha256']!=report['sha256']:
                report['errors'].append('Triangle channel supplement failed: '+str(proof['errors']))
        report['passed']=not report['errors']
    except Exception as exc:
        report['errors'].append(f'{type(exc).__name__}: {exc}')
    print(json.dumps(report,indent=2,allow_nan=False)); return 0 if report['passed'] else 1

if __name__=='__main__': sys.exit(main())
