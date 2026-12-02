"""Read-only geometric observer for industrial_louvered_screen.

Usage: python -B audit.py MODEL.glb CONTRACT.json
       python -B audit.py --self-test
The contract is an independent, reviewed drawing, NOT generated from the GLB:
{
  "world_from_gltf": [[...4 numbers...], ... 4 rows ...],
  "parts": {"node name": {"role":"foot|post|rail|louver",
                         "vertices":[[x,y,z], ...]}},
  "interfaces": [{"child":"...", "support":"...", "normal":[x,y,z]}],
  "angle_degrees": 30.0,
  "gaps": [{"min":[x,y,z], "max":[x,y,z]}, ...]
}
Coordinates use X width, Y depth, Z up. Each part must be a single closed,
convex, flat-shaded solid; vertices are the independent nominal corners.
Interfaces require full coverage of the child face. There must be exactly two
foot/post interfaces and two end interfaces for each rail and louver. Six
independent axis-aligned gap boxes must fit entirely in the intended openings.
A general contract may require smaller interior gap boxes than the full gap.
No output files are created; JSON is printed to stdout.
"""
import argparse
import hashlib
import importlib.util
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
EPS = 2e-5


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g = load_module('louver_glb_reader', ROOT / 'ferramentas/workshop_interior/test_assets.py')
sat = load_module('louver_convex', ROOT / 'ferramentas/industrial_cylinder_storage_cage/geometry.py')


def shell(tris):
    edges = {}
    volume = 0.0
    for tri in tris:
        a, b, c = tri
        volume += np.dot(a, np.cross(b, c)) / 6
        for p, q in ((a,b),(b,c),(c,a)):
            p, q = tuple(np.round(p, 7)), tuple(np.round(q, 7))
            key = tuple(sorted((p,q)))
            edges.setdefault(key, []).append((p,q))
    return bool(volume > 1e-12 and all(len(v) == 2 and v[0] == v[1][::-1] for v in edges.values()))


def normal_ok(tri, normals):
    n = sat.unit(np.cross(tri[1]-tri[0], tri[2]-tri[0]))
    return bool(n is not None and np.all(np.isfinite(normals)) and
                np.all(np.abs(np.linalg.norm(normals, axis=1)-1) < 1e-4) and
                np.all(normals @ n > 1-1e-4))


def read_model(path, conversion):
    model = g.GLB(path)
    result = {}
    normal_errors = []
    for name, mi, matrix in model.instances():
        if name in result:
            raise ValueError('duplicate instance name: ' + name)
        m = conversion @ np.asarray(matrix)
        if np.linalg.det(m[:3,:3]) <= 1e-12:
            raise ValueError('singular or reflected transform: ' + name)
        inv = np.linalg.inv(m[:3,:3])
        triangles = []
        for prim in model.doc['meshes'][mi]['primitives']:
            if prim.get('mode',4) != 4 or 'NORMAL' not in prim['attributes']:
                raise ValueError('expected triangles with NORMAL: ' + name)
            pos = np.asarray(model.accessor(prim['attributes']['POSITION']), dtype=float)
            normals = np.asarray(model.accessor(prim['attributes']['NORMAL']), dtype=float)
            ids = model.accessor(prim['indices']) if 'indices' in prim else list(range(len(pos)))
            if len(ids)%3 or len(normals)!=len(pos): raise ValueError('invalid primitive')
            for i in range(0,len(ids),3):
                ix = np.asarray(ids[i:i+3], dtype=int)
                if np.any(ix < 0) or np.any(ix >= len(pos)): raise ValueError('invalid index')
                tri = pos[ix] @ m[:3,:3].T + m[:3,3]
                raw = normals[ix]
                transformed = raw @ inv
                lengths = np.linalg.norm(transformed,axis=1)
                if (not np.all(np.isfinite(tri)) or not np.all(np.isfinite(raw)) or
                    np.any(np.abs(np.linalg.norm(raw,axis=1)-1)>1e-4) or
                    np.any(lengths < 1e-12) or not np.all(np.isfinite(lengths))):
                    normal_errors.append(name + ': invalid POSITION/NORMAL')
                elif not normal_ok(tri, transformed / lengths[:,None]):
                    normal_errors.append(name + ': NORMAL differs from winding')
                triangles.append(tri)
        result[name] = triangles
    return model.sha, result, normal_errors


def outline(tris, expected):
    if not tris or not shell(tris): return False
    try: sat.axes(tris)
    except ValueError: return False
    vertices = np.unique(np.asarray(tris).reshape(-1,3),axis=0)
    target = np.asarray(expected,dtype=float)
    if target.ndim != 2 or target.shape[1] != 3 or not np.all(np.isfinite(target)) or len(target)!=len(vertices): return False
    d = np.linalg.norm(vertices[:,None,:]-target[None,:,:],axis=2)
    return bool(np.all(d.min(axis=0)<=EPS) and np.all(d.min(axis=1)<=EPS))


def box(lo, hi):
    lo=np.asarray(lo,float); hi=np.asarray(hi,float)
    if lo.shape!=(3,) or hi.shape!=(3,) or not np.all(np.isfinite([lo,hi])) or np.any(hi-lo<=EPS): raise ValueError('invalid gap box')
    p=np.array(list(itertools.product(*zip(lo,hi))))
    # Each quad is oriented outwards.
    quads=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    return [p[list(t)] for q in quads for t in ((q[0],q[1],q[2]),(q[0],q[2],q[3]))]


def contract_check(c):
    parts=c['parts']; roles={r:[n for n,p in parts.items() if p['role']==r] for r in ('foot','post','rail','louver')}
    if set(p['role'] for p in parts.values()) != set(roles) or [len(roles[r]) for r in roles] != [2,2,2,7]: raise ValueError('expected exactly 2 feet, 2 posts, 2 rails and 7 louvers')
    if len(c['gaps'])!=6: raise ValueError('six independent gap boxes required')
    angle=float(c['angle_degrees'])
    if not 0 < abs(angle) < 90: raise ValueError('angle must be nonzero and below 90 degrees')
    expected=set()
    for n in roles['post']:
        # Must be assigned exactly one foot; paired by explicit declaration below.
        links=[j for j in c['interfaces'] if j['child']==n and j['support'] in roles['foot']]
        if len(links)!=1: raise ValueError('each post requires one foot')
        expected.add((n,links[0]['support']))
    if len({s for _,s in expected})!=2: raise ValueError('both feet require a post')
    for n in roles['rail']+roles['louver']:
        expected.update((n,p) for p in roles['post'])
    links=c['interfaces']
    if len(links)!=len(expected) or {(j['child'],j['support']) for j in links}!=expected: raise ValueError('interfaces must enumerate both ends and both foot/post joints')
    for j in links:
        n=np.asarray(j['normal'],float)
        if n.shape!=(3,) or not np.all(np.isfinite(n)) or abs(np.linalg.norm(n)-1)>1e-6: raise ValueError('invalid interface normal')
        if j['child'] in roles['post'] and np.linalg.norm(n-[0,0,-1])>1e-6: raise ValueError('post bottom must contact foot top')
        if j['child'] not in roles['post'] and abs(abs(n[0])-1)>1e-6: raise ValueError('rail/louver ends must face along X')
    for n in roles['rail']+roles['louver']:
        ns=[j['normal'][0] for j in links if j['child']==n]
        if sorted(ns)!=[-1,1]: raise ValueError('opposite terminal normals required')
    return roles


def audit(path,c):
    roles=contract_check(c)
    conv=np.asarray(c['world_from_gltf'],float)
    if conv.shape!=(4,4) or not np.all(np.isfinite(conv)) or not np.allclose(conv[3],[0,0,0,1]): raise ValueError('invalid coordinate conversion')
    sha,objects,errors=read_model(path,conv)
    checks=[]
    def check(label, ok, detail=None):
        checks.append({'check':label,'passed':bool(ok),'detail':detail})
        if not ok: errors.append(label)
    check('inventory',set(objects)==set(c['parts']),{'actual':sorted(objects),'expected':sorted(c['parts'])})
    for name,p in c['parts'].items():
        ts=objects.get(name,[])
        check('outline '+name,outline(ts,p['vertices']))
        if p['role']=='foot' and ts:
            check('ground '+name,abs(min(t[:,2].min() for t in ts))<=EPS)
    valid={n:ts for n,ts in objects.items() if n in c['parts'] and outline(ts,c['parts'][n]['vertices'])}
    for a,b in itertools.combinations(sorted(valid),2):
        result=sat.sat(valid[a],valid[b]);check('SAT '+a+' / '+b,not result['penetrates'],result)
    for j in c['interfaces']:
        a,b=j['child'],j['support']; result=sat.coverage(objects.get(a,[]),objects.get(b,[]),j['normal'])
        check('interface '+a+' / '+b,result['passed'],result)
        if a in valid and b in valid and result['passed']:
            normal=np.asarray(j['normal'],float); child=objects[a]; support=objects[b]
            for label, mutated in [('removed', []), ('separated', [t-normal*.002 for t in child]), ('penetrated', [t+normal*.002 for t in child])]:
                check('control interface '+label+' '+a+' / '+b, not sat.coverage(mutated,support,normal)['passed'])
    for name in sorted(valid):
        check('control SAT duplicate '+name,sat.sat(valid[name],valid[name])['penetrates'])
    # Long inclined face normals must agree with the signed nominal angle.
    angles=[]; centers=[]
    for n in roles['louver']:
        ts=objects.get(n,[])
        if not ts: check('angle '+n,False);continue
        faces=[]
        for t in ts:
            v=np.cross(t[1]-t[0],t[2]-t[0]); size=np.linalg.norm(v)
            if size>1e-12:
                u=v/size
                if abs(u[0])<1e-5: faces.append((size,u))
        if not faces: check('angle '+n,False);continue
        u=max(faces,key=lambda x:x[0])[1]
        if u[2]<0:u=-u
        angle=math.degrees(math.atan2(-u[1],u[2]));angles.append(angle)
        check('angle '+n,abs(angle-float(c['angle_degrees']))<0.05,angle)
        centers.append((float(np.mean(np.unique(np.asarray(ts).reshape(-1,3),axis=0)[:,2])),n))
    centers.sort()
    if len(centers)==7:
        steps=np.diff([x[0] for x in centers]);check('uniform louver spacing',bool(np.min(steps)>EPS and np.max(steps)-np.min(steps)<=EPS),steps.tolist())
        # Every authored test box must lie between the associated adjacent centres.
        gaps=sorted(c['gaps'],key=lambda x:x['min'][2])
        for i, gap in enumerate(gaps):
            probe=box(gap['min'],gap['max']); lo=float(gap['min'][2]);hi=float(gap['max'][2])
            check('gap location '+str(i),centers[i][0] < lo < hi < centers[i+1][0])
            blockers=[n for n,ts in valid.items() if sat.sat(probe,ts)['penetrates']]
            check('gap clear '+str(i),not blockers,blockers)
    else: check('six gaps evaluated',False)
    return {'id':'industrial_louvered_screen','sha256':sha,'passed':not errors,'errors':errors,'checks':checks,'tolerance_m':EPS,'limitations':['Independent contract must be reviewed against producer recipe.','Only closed convex flat-shaded solids; SAT excludes penetration above tolerance, not self-intersection certification.','Gap boxes are finite subvolumes, not whole-opening or ventilation proof.','No structural, visual, runtime or engineering certification.']}


def self_test():
    a=box([0,0,0],[1,1,1]); b=box([1,0,0],[2,1,1]); shift=lambda ts,v:[t+np.asarray(v) for t in ts]
    checks={
      'valid_shell':shell(a), 'missing_face':not shell(a[1:]),
      'convex':bool(sat.axes(a)), 'duplicate_penetrates':sat.sat(a,a)['penetrates'],
      'touch_not_penetrating':not sat.sat(a,b)['penetrates'],
      'separated_not_penetrating':not sat.sat(a,shift(b,[.1,0,0]))['penetrates'],
      'overlap_penetrates':sat.sat(a,shift(b,[-.1,0,0]))['penetrates'],
      'interface_full':sat.coverage(a,b,[1,0,0])['passed'],
      'interface_removed':not sat.coverage(a,[],[1,0,0])['passed'],
      'interface_gap':not sat.coverage(a,shift(b,[.002,0,0]),[1,0,0])['passed'],
      'interface_penetration':not sat.coverage(a,shift(b,[-.002,0,0]),[1,0,0])['passed'],
      'interface_partial':not sat.coverage(a,shift(b,[0,.5,0]),[1,0,0])['passed'],
      'nominal_outline':outline(a,np.unique(np.asarray(a).reshape(-1,3),axis=0)),
      'wrong_outline':not outline(shift(a,[.002,0,0]),np.unique(np.asarray(a).reshape(-1,3),axis=0)),
    }
    tri=a[0]; n=sat.unit(np.cross(tri[1]-tri[0],tri[2]-tri[0])); ns=np.array([n,n,n]);
    checks.update({'normal':normal_ok(tri,ns),'normal_inverted':not normal_ok(tri,-ns),'normal_length':not normal_ok(tri,ns*2)})
    return {'passed':all(checks.values()),'checks':checks,'scope':'synthetic observer primitives only; no candidate audited'}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('model',nargs='?',type=Path);parser.add_argument('contract',nargs='?',type=Path);parser.add_argument('--self-test',action='store_true');args=parser.parse_args()
    try:
        if args.self_test: result=self_test()
        else:
            if not args.model or not args.contract: parser.error('model and independent contract required')
            result=audit(args.model,json.loads(args.contract.read_text(encoding='utf-8')))
        print(json.dumps(result,indent=2,allow_nan=False));return 0 if result['passed'] else 1
    except Exception as exc:
        print(json.dumps({'passed':False,'error':str(exc)}));return 2


if __name__=='__main__': sys.exit(main())
