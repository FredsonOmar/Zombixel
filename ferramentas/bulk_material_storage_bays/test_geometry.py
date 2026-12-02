"""Finite geometry checks on transformed staged GLB, not physics certification.
Usage: python -B ferramentas/bulk_material_storage_bays/test_geometry.py [model.glb]
Writes output/bulk-material-storage-bays/geometry-audit.json, including failures.
Coordinates: exported glTF Y-up converted to Blender author frame (x,-z,y).
"""
import argparse
import collections
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import audit_export as api


def collect(path):
    val = api.load('bulk_geometry_validator', api.ROOT / 'ferramentas/fuel_station/validate.py')
    garage = api.load('bulk_geometry_garage', api.ROOT / 'ferramentas/neighborhood_garage_row/audit_export.py')
    a = val.Audit(path)
    r = a.run()
    if r['errors'] or r['warnings']:
        raise ValueError('GLB validation errors/warnings: ' + str(r))
    nodes, seen = [], set()
    def visit(i, parent):
        if i in seen: raise ValueError('cyclic or multiply parented node')
        seen.add(i)
        node = a.doc['nodes'][i]
        matrix = parent @ garage.local_matrix(node)
        if not np.isfinite(matrix).all() or abs(np.linalg.det(matrix[:3,:3])) < 1e-12:
            raise ValueError('invalid transform')
        if 'mesh' in node:
            chunks = []
            for prim in a.doc['meshes'][node['mesh']]['primitives']:
                if prim.get('mode', 4) != 4: raise ValueError('non-triangle primitive')
                v = np.asarray(a.accessor(prim['attributes']['POSITION'])[1], dtype=float)
                v = v @ matrix[:3,:3].T + matrix[:3,3]
                v = v[:, [0,2,1]] * [1,-1,1]
                ix = np.asarray(a.accessor(prim['indices'])[1], dtype=int).reshape(-1) if 'indices' in prim else np.arange(len(v))
                chunks.append(v[ix.reshape(-1,3)])
            if chunks: nodes.append((f"{i}:{node.get('name','')}", np.concatenate(chunks)))
        for child in node.get('children', []): visit(child, matrix)
    for i in a.doc['scenes'][a.doc.get('scene',0)]['nodes']: visit(i, np.eye(4))
    if not nodes: raise ValueError('no active geometry')
    return nodes


def heights(faces, x, y):
    a = faces[:,0,:]; e1 = faces[:,1,:]-a; e2 = faces[:,2,:]-a
    det = e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]
    valid = np.abs(det) > 1e-12
    safe = np.where(valid, det, 1.)
    dx, dy = x-a[:,0], y-a[:,1]
    u = (dx*e2[:,1]-dy*e2[:,0])/safe
    v = (e1[:,0]*dy-e1[:,1]*dx)/safe
    mask = valid & (u >= -1e-8) & (v >= -1e-8) & (u+v <= 1+1e-8)
    return (a[:,2]+u*e1[:,2]+v*e2[:,2])[mask]


def run(path):
    result = {'model': str(path), 'passed': False, 'errors': [], 'checks': {},
              'limitations': ['Finite samples only; not a structural, collision, water-tight union or gameplay certification.',
                  'Node-local shells tested after active-scene transforms; discrete decorative open meshes are rejected.',
                  'Author coordinates assume standard Blender glTF Y-up export; verify frame and dimensions on real GLB before changing tolerances.']}
    def check(ok, msg):
        if not ok: result['errors'].append(msg)
    api.ownership()
    result['sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    nodes = collect(path)
    allfaces = np.concatenate([faces for _,faces in nodes])
    lo, hi = allfaces.min(axis=(0,1)), allfaces.max(axis=(0,1))
    result['checks']['bounds_author_xyz'] = {'min': lo.tolist(), 'max': hi.tolist()}
    # Fixed design envelope tolerances, not learned from the object under test.
    check(np.all(np.abs(lo-[-6,-3.5,-.22]) < [.45,.45,.08]) and np.all(np.abs(hi-[6,3.5,2.8]) < [.45,.45,.3]), 'bounds differ from design; verify axes and dimensions before tolerance changes')
    shells = []
    for name, faces in nodes:
        edges = collections.Counter()
        for face in faces:
            pts = [tuple(np.round(p,5)) for p in face]
            for u,v in zip(pts, pts[1:]+pts[:1]): edges[(u,v)] += 1
        bad = sum(n != 1 or edges[(v,u)] != 1 for (u,v),n in list(edges.items()))
        # Signed volume is translation-invariant for a closed surface.
        volume = float(np.einsum('ij,ij->i', faces[:,0,:], np.cross(faces[:,1,:],faces[:,2,:])).sum()/6)
        shells.append({'node':name,'triangles':len(faces),'unpaired_or_duplicate_directed_edges':bad,'signed_volume':volume})
        check(bad == 0 and volume > 1e-7, 'closure/winding: '+name)
    result['checks']['shells'] = shells
    # Identify floor by actual transformed bounds, not names; enforce unique slab.
    floor = [(n,f) for n,f in nodes if np.ptp(f[:,:,0]) >= 11 and np.ptp(f[:,:,1]) >= 6 and np.ptp(f[:,:,2]) < .6 and abs(f[:,:,2].max()) < .1]
    check(len(floor)==1, 'expected exactly one broad, thin floor slab')
    if len(floor)==1:
        fn, ff = floor[0]
        others = np.concatenate([f for n,f in nodes if n != fn])
        gaps=[]
        # Four dividers and back wall: near-center rays avoid mitered corners.
        for x,y in [(x,y) for x in (-5.95,-2,2,5.95) for y in (-2.5,-1,0,1,2.5)] + [(x,3.35) for x in (-5,-3,0,3,5)]:
            floorhits = heights(ff,x,y); wallhits = heights(others,x,y)
            candidates = wallhits[(wallhits >= -.15) & (wallhits < .35)]
            gap = float(candidates.min()-floorhits.max()) if len(floorhits) and len(candidates) else None
            gaps.append({'x':x,'y':y,'gap':gap})
            check(gap is not None and abs(gap) <= .035, f'missing/disconnected support at {x},{y}')
        result['checks']['support_samples'] = gaps
    # Upward rays originate above slab and below wall tops; excludes all ceiling hits.
    samples = [(x,y) for x in (-4,0,4) for x in (x-.7,x,x+.7) for y in (-2.2,-.5,1.4,2.5)]
    lid = np.array([[[-5.7,-2.8,2.9],[5.7,-2.8,2.9],[5.7,3,2.9]], [[-5.7,-2.8,2.9],[5.7,3,2.9],[-5.7,3,2.9]]],float)
    hits = [len(heights(allfaces,x,y)[heights(allfaces,x,y) > .3]) for x,y in samples]
    negative = [len(heights(np.concatenate((allfaces,lid)),x,y)[heights(np.concatenate((allfaces,lid)),x,y) > .3]) for x,y in samples]
    result['checks']['roof_rays'] = {'samples':len(samples),'clear':sum(h==0 for h in hits),'synthetic_lid_detected':sum(h>0 for h in negative), 'origin_z':.3}
    check(all(h==0 for h in hits), 'obstructed upward ray in compartment')
    check(all(h>0 for h in negative), 'negative-control lid not detected')
    # Transverse rays at mid-height must intersect all four dividers and rear wall.
    # Reuse vertical intersection by cyclically permuting axes.
    def xhits(y,z): return heights(allfaces[:,:,[1,2,0]], y,z)
    for y in (-2,0,2):
        xs = xhits(y,1.0)
        for x in (-6,-2,2,6):
            check(bool(np.any(np.abs(xs-x)<.5)), f'divider missing at x={x}, y={y}')
    def yhits(x,z): return heights(allfaces[:,:,[0,2,1]], x,z)
    for x in (-4,0,4):
        check(bool(np.any(np.abs(yhits(x,1)-3.35)<.45)), f'back wall missing at x={x}')
        check(not np.any((yhits(x,1) < -3.0)), f'front blocked at x={x}')
    result['checks']['wall_section_tests'] = 15
    result['passed'] = not result['errors']
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('model', nargs='?',type=Path,default=api.DEFAULT); args=p.parse_args()
    try: report=run(args.model.resolve())
    except Exception as exc: report={'model':str(args.model),'passed':False,'errors':[str(exc)]}
    api.OUT.mkdir(parents=True,exist_ok=True)
    (api.OUT/'geometry-audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(json.dumps(report,indent=2,ensure_ascii=False))
    return 0 if report['passed'] else 1

if __name__=='__main__': sys.exit(main())
