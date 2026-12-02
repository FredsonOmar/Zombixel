#!/usr/bin/env python3
"""Offline, exported-geometry audit; no Godot or generator imports.

Usage: python ferramentas/rural_washhouse/test_assets.py [--model PATH]
Four basin nodes and structural nodes must have recognizable names. Measurements
are finite samples, not a collision/structural engineering certification.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('independent_glb_reader', ROOT / 'ferramentas/fuel_station/validate.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def matrix(node):
    if 'matrix' in node:
        return np.array(node['matrix'], dtype=float).reshape((4, 4), order='F')
    x, y, z, w = node.get('rotation', [0, 0, 0, 1])
    require(abs(x*x+y*y+z*z+w*w-1) < .001, 'non-unit node rotation')
    rot = np.array([[1-2*y*y-2*z*z, 2*x*y-2*z*w, 2*x*z+2*y*w],
                    [2*x*y+2*z*w, 1-2*x*x-2*z*z, 2*y*z-2*x*w],
                    [2*x*z-2*y*w, 2*y*z+2*x*w, 1-2*x*x-2*y*y]])
    result = np.eye(4)
    result[:3, :3] = rot @ np.diag(node.get('scale', [1, 1, 1]))
    result[:3, 3] = node.get('translation', [0, 0, 0])
    return result


def extract(reader):
    doc = reader.doc
    objects = []
    def visit(index, parent, ancestors):
        require(index not in ancestors, 'cyclic scene graph')
        node = doc['nodes'][index]
        transform = parent @ matrix(node)
        require(abs(np.linalg.det(transform[:3, :3])) > 1e-12, 'singular transform')
        if 'mesh' in node:
            mesh = doc['meshes'][node['mesh']]
            triangles = []
            for prim in mesh['primitives']:
                require(prim.get('mode', 4) == 4, 'only triangle primitives supported')
                pos = np.asarray(reader.accessor(prim['attributes']['POSITION'])[1], dtype=float)
                p = (np.c_[pos, np.ones(len(pos))] @ transform.T)[:, :3]
                ids = np.asarray(reader.accessor(prim['indices'])[1], dtype=int).ravel() if 'indices' in prim else np.arange(len(p))
                require(len(ids) % 3 == 0 and len(ids) and ids.min() >= 0 and ids.max() < len(p), 'invalid indices')
                triangles.extend(p[ids.reshape(-1, 3)])
            name = node.get('name', '') + ' ' + mesh.get('name', '')
            objects.append({'name': name.strip(), 'tri': np.asarray(triangles), 'node': index})
        for child in node.get('children', []):
            visit(child, transform, ancestors | {index})
    for node in doc['scenes'][doc.get('scene', 0)]['nodes']:
        visit(node, np.eye(4), set())
    require(objects, 'scene has no mesh instances')
    return objects


def hits_y(x, z, tris):
    """All heights at an XZ point; double-sided, computed from actual triangles."""
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    v, w = b-a, c-a
    det = v[:, 0]*w[:, 2]-v[:, 2]*w[:, 0]
    mask = np.abs(det) > 1e-12
    d = np.where(mask, det, 1)
    px, pz = x-a[:, 0], z-a[:, 2]
    u = (px*w[:, 2]-pz*w[:, 0])/d
    t = (v[:, 0]*pz-v[:, 2]*px)/d
    mask &= (u >= -1e-8) & (t >= -1e-8) & (u+t <= 1+1e-8)
    return a[mask, 1]+u[mask]*v[mask, 1]+t[mask]*w[mask, 1]


def cavity_probe(obj, all_tri):
    """Find an open depressed floor with bounding rim, on a 19x19 XZ grid."""
    tri = obj['tri']; pts = tri.reshape(-1, 3)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    require(min(hi[0]-lo[0], hi[2]-lo[2]) > .08, obj['name'] + ': basin too narrow')
    cells = []
    for fx in np.linspace(.12, .88, 19):
        for fz in np.linspace(.12, .88, 19):
            x, z = lo[0]+fx*(hi[0]-lo[0]), lo[2]+fz*(hi[2]-lo[2])
            local = hits_y(x, z, tri)
            if not len(local):
                continue
            floor = max(local)
            # A meaningful visible depression below the high rim, not the underside.
            if hi[1]-floor < .025:
                continue
            global_hits = hits_y(x, z, all_tri)
            if len(global_hits) and max(global_hits) <= floor + .001:
                cells.append((x, z, floor))
    require(len(cells) >= 8, obj['name'] + ': no open depressed cavity (19x19 samples)')
    # Each selected opening must be enclosed on both horizontal axes by higher geometry.
    bounded = []
    for x, z, y in cells:
        horizontal = []
        for axis, value in ((0, x), (2, z)):
            values = np.linspace(lo[axis]+.005*(hi[axis]-lo[axis]), hi[axis]-.005*(hi[axis]-lo[axis]), 31)
            sides = []
            for side in (-1, 1):
                candidates = values[values < value] if side < 0 else values[values > value]
                sides.append(any(len(h := hits_y(q if axis == 0 else x, z if axis == 0 else q, tri)) and max(h) > y+.02 for q in candidates))
            horizontal.extend(sides)
        if all(horizontal):
            bounded.append((x, z, y))
    require(len(bounded) >= 4, obj['name'] + ': depression lacks surrounding rim')
    return bounded


def contact_probe(piece, support):
    """Intersect projected triangle areas and compare their planes within 1 mm.

    A centroid can fall in a gap between real supports. Clipping finds even
    partial positive-area overlap, without treating an AABB as solid geometry.
    """
    tri = piece['tri']; normal = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    lengths = np.linalg.norm(normal, axis=1)
    down = tri[(lengths > 1e-12) & (normal[:, 1] < -.7*lengths)]
    require(len(down), piece['name'] + ': no downward-facing support surface')
    minimum = tri[:, :, 1].min()
    bottoms = down[down.mean(axis=1)[:, 1] <= minimum + .002]
    require(len(bottoms), piece['name'] + ': no bottom triangles')

    def cross(a, b):
        return a[0]*b[1] - a[1]*b[0]

    def plane(t):
        a = np.column_stack((t[:, 0], t[:, 2], np.ones(3)))
        if abs(np.linalg.det(a)) < 1e-12:
            return None
        return np.linalg.solve(a, t[:, 1])

    # Only upward-facing surface can support from below; underside/vertical
    # faces of a nearby object are not evidence of load-bearing contact.
    candidates = []
    for t in support:
        n = np.cross(t[1]-t[0], t[2]-t[0])
        if n[1] <= .7*np.linalg.norm(n):
            continue
        h = plane(t)
        if h is not None:
            candidates.append((t[:, (0, 2)], h))
    found = 0
    for bottom in bottoms:
        bp = bottom[:, (0, 2)]; bh = plane(bottom)
        contacted = False
        for sp, sh in candidates:
            if np.any(bp.max(axis=0) < sp.min(axis=0)) or np.any(sp.max(axis=0) < bp.min(axis=0)):
                continue
            poly = list(bp)
            orientation = 1 if cross(sp[1]-sp[0], sp[2]-sp[0]) > 0 else -1
            for a, b in zip(sp, np.roll(sp, -1, axis=0)):
                if not poly:
                    break
                clipped = []
                prev = poly[-1]; dp = orientation * cross(b-a, prev-a)
                for cur in poly:
                    dc = orientation * cross(b-a, cur-a)
                    if (dc >= 0) != (dp >= 0):
                        clipped.append(prev + (cur-prev) * (dp/(dp-dc)))
                    if dc >= 0:
                        clipped.append(cur)
                    prev, dp = cur, dc
                poly = clipped
            if len(poly) < 3:
                continue
            area2 = abs(sum(cross(poly[i], poly[(i+1) % len(poly)]) for i in range(len(poly))))
            if area2 <= 1e-12:
                continue
            heights = np.column_stack((poly, np.ones(len(poly)))) @ (bh-sh)
            if heights.min() <= .001 and heights.max() >= -.001:
                contacted = True
                break
        found += int(contacted)
    return found, len(bottoms)


def topology(tris, label):
    # Weld attribute-split vertices by position, then check directed edge pairing
    # and signed volume on each connected shell independently.
    points = np.round(tris.reshape(-1, 3), 6)
    vertices, inv = np.unique(points, axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    edges = defaultdict(list)
    for fi, (a, b, c) in enumerate(faces):
        require(len({a, b, c}) == 3, label + ': degenerate welded face')
        for u, v in ((a,b), (b,c), (c,a)):
            edges[tuple(sorted((u,v)))].append((fi, u, v))
    adj = [[] for _ in faces]
    for occurrences in edges.values():
        require(len(occurrences) == 2, label + ': open/nonmanifold edge')
        (f, a, b), (g, c, d) = occurrences
        require(a == d and b == c, label + ': inconsistent winding')
        adj[f].append(g); adj[g].append(f)
    pending = set(range(len(faces))); count = 0
    while pending:
        stack = [pending.pop()]; component = []
        while stack:
            f = stack.pop(); component.append(f)
            for g in adj[f]:
                if g in pending:
                    pending.remove(g); stack.append(g)
        t = vertices[faces[component]]
        origin = t[0, 0].copy()
        t = t-origin
        volume = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum()/6
        require(volume > 1e-12, label + ': non-positive component volume')
        count += 1
    return count


def basis(reader):
    checks = 0
    for mesh in reader.doc.get('meshes', []):
        for prim in mesh['primitives']:
            attrs = prim['attributes']
            require(all(k in attrs for k in ('POSITION','NORMAL','TEXCOORD_0','TANGENT')), 'missing PBR vertex basis/UV')
            p, n, uv, tangent = [np.asarray(reader.accessor(attrs[k])[1], dtype=float) for k in ('POSITION','NORMAL','TEXCOORD_0','TANGENT')]
            require(len(p) == len(n) == len(uv) == len(tangent), 'attribute count mismatch')
            require(np.all(np.isfinite(p)) and np.all(np.isfinite(n)) and np.all(np.isfinite(uv)) and np.all(np.isfinite(tangent)), 'nonfinite basis')
            require(np.all(np.abs(np.linalg.norm(n, axis=1)-1)<.01) and np.all(np.abs(np.linalg.norm(tangent[:, :3], axis=1)-1)<.01), 'nonunit basis')
            require(np.all(np.abs(np.einsum('ij,ij->i', n, tangent[:, :3]))<.01) and np.all(np.abs(np.abs(tangent[:, 3])-1)<1e-5), 'invalid tangent orthogonality/handedness')
            ids = np.asarray(reader.accessor(prim['indices'])[1], dtype=int).ravel() if 'indices' in prim else np.arange(len(p))
            for i, j, k in ids.reshape(-1, 3):
                e1, e2 = p[j]-p[i], p[k]-p[i]; d1, d2 = uv[j]-uv[i], uv[k]-uv[i]
                det = d1[0]*d2[1]-d1[1]*d2[0]
                require(abs(det)>1e-14, 'degenerate UV triangle')
                t = (e1*d2[1]-e2*d1[1])/det; b = (e2*d1[0]-e1*d2[0])/det
                for index in (i,j,k):
                    projection = t-n[index]*np.dot(n[index], t); length = np.linalg.norm(projection)
                    require(length > 1e-12 and np.dot(projection/length, tangent[index, :3]) > .98, 'tangent direction mismatch')
                    require(np.dot(np.cross(n[index], tangent[index, :3]), b)*tangent[index, 3] > 0, 'tangent handedness mismatch')
                    checks += 1
            require('material' in prim and prim['material'] < len(reader.doc.get('materials', [])), 'missing PBR material')
            material = reader.doc['materials'][prim['material']]
            require('KHR_materials_unlit' not in material.get('extensions', {}), 'unlit material')
            pbr = material.get('pbrMetallicRoughness', {})
            for key in ('metallicFactor', 'roughnessFactor'):
                require(0 <= pbr.get(key, 1) <= 1, 'invalid PBR factor')
    return checks


def run(path):
    result = {'passed': False, 'sha256': None, 'tests': 0, 'errors': [], 'limitations': ['Cavity uses finite sampling; no engine import, render, physics or aesthetic validation', 'Basin and structural component discovery requires descriptive node/mesh names', 'Contact requires positive projected triangle overlap within 1 mm, not a stability or coverage guarantee; cavity opening uses 19x19 grid']}
    def test(label, fn):
        result['tests'] += 1
        try:
            result.setdefault('measurements', {})[label] = fn()
        except Exception as exc:
            result['errors'].append(label + ': ' + str(exc))
    try:
        raw = path.read_bytes(); result['sha256'] = hashlib.sha256(raw).hexdigest()
        reader = module.Audit(path); basic = reader.run()
        test('GLB integrity', lambda: require(not basic['errors'], '; '.join(basic['errors'])) or basic['statistics'])
        objects = extract(reader)
        all_tri = np.concatenate([o['tri'] for o in objects])
        test('closed positive solid components', lambda: sum(topology(o['tri'], o['name']) for o in objects))
        test('UV PBR tangent corner samples', lambda: basis(reader))
        # A basin may be assembled from separate floor and wall solids. Assign
        # wall candidates geometrically to each named basin floor, never by index.
        floors_basin = [o for o in objects if re.search(r'^(fundo tanque|basin floor|fundo cuba)', o['name'], re.I)]
        walls = [o for o in objects if re.search(r'^(frente ou fundo tanque|lateral tanque|basin wall)', o['name'], re.I)]
        basins = []
        for floor in floors_basin:
            pts = floor['tri'].reshape(-1, 3); lo, hi = pts.min(axis=0), pts.max(axis=0)
            parts = [floor]
            for wall in walls:
                wpts = wall['tri'].reshape(-1, 3); centre = (wpts.min(axis=0)+wpts.max(axis=0))/2
                if lo[0]-.01 <= centre[0] <= hi[0]+.01 and lo[2]-.01 <= centre[2] <= hi[2]+.01:
                    parts.append(wall)
            basins.append({'name': floor['name'], 'tri': np.concatenate([p['tri'] for p in parts]), 'parts': parts})
        test('four basin instances', lambda: require(len(basins) == 4, f'expected four identifiable basin floors, got {len(basins)}') or len(basins))
        for o in basins:
            def cavity(o=o):
                cells = cavity_probe(o, all_tri)
                # An oversized horizontal cap above the entire scene must block every sample.
                lo = all_tri.reshape(-1, 3).min(axis=0)-1; hi = all_tri.reshape(-1, 3).max(axis=0)+1
                y = hi[1]; a = [lo[0],y,lo[2]]; b = [hi[0],y,lo[2]]; c = [hi[0],y,hi[2]]; d = [lo[0],y,hi[2]]
                capped = np.concatenate([all_tri, np.array([[a,b,c],[a,c,d]])])
                try: cavity_probe(o, capped)
                except ValueError: pass
                else: raise ValueError('synthetic cap mutation was not rejected')
                return {'open_bounded_samples':len(cells), 'synthetic_cap_rejected':True}
            test('cavity ' + o['name'], cavity)
        def slope():
            scrub = [o['tri'] for o in objects if re.search(r'esfregador|scrub', o['name'], re.I)]
            require(bool(scrub), 'no identifiable scrub surface')
            triangles = np.concatenate(scrub)
            normals = np.cross(triangles[:,1]-triangles[:,0], triangles[:,2]-triangles[:,0]); norm = np.linalg.norm(normals, axis=1)
            valid = norm > 1e-10; ratio = np.zeros(len(norm)); ratio[valid] = normals[valid,1]/norm[valid]
            count = int(np.sum((ratio > .1) & (ratio < .98)))
            require(count > 0, 'no upward inclined geometry')
            return count
        test('inclined surfaces', slope)
        floor_re = re.compile(r'piso|pav|floor|ground|base', re.I)
        floors = [o for o in objects if floor_re.search(o['name'])]
        test('paving geometry', lambda: require(any(np.ptp(o['tri'].reshape(-1,3)[:,0])>.3 and np.ptp(o['tri'].reshape(-1,3)[:,2])>.3 for o in floors), 'no identifiable actual paving geometry') or len(floors))
        support_re = re.compile(r'apoio|support|pedestal|pillar|pilar|leg|perna|p[eé][ _.-]', re.I)
        supports = [o for o in objects if support_re.search(o['name'])]
        test('support instances', lambda: require(bool(supports), 'no identifiable supports') or len(supports))
        for obj in supports + basins:
            excluded = obj.get('parts', [obj])
            others = [o['tri'] for o in objects if all(o is not part for part in excluded)]
            def contact(obj=obj, others=others):
                require(bool(others), 'no separate supporting geometry')
                support = np.concatenate(others)
                found, total = contact_probe(obj, support)
                require(found > 0, f'no positive-area bottom contact within 1 mm ({total} triangles)')
                # Remove all other geometry, then raise the piece by 2 mm.
                empty = np.empty((0,3,3)); missing, _ = contact_probe(obj, empty)
                require(missing == 0, 'removal mutation survived')
                raised = dict(obj, tri=obj['tri'] + np.array([0,.002,0]))
                lifted, _ = contact_probe(raised, support)
                require(lifted == 0, '2 mm lift mutation survived')
                return {'contact_bottom_triangles':found, 'total_bottom_triangles':total, 'all_other_geometry_removed_rejected':True, 'lift_2mm_rejected':True}
            test('support contact ' + obj['name'], contact)
        def attachment_graph():
            spec = importlib.util.spec_from_file_location('washhouse_attachments', Path(__file__).with_name('test_attachments.py'))
            attachments = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(attachments)
            report = attachments.run(path)
            require(report['sha256'] == result['sha256'], 'attachment audit model hash mismatch')
            require(report['passed'], '; '.join(report['errors']))
            return report
        test('specific attachment graph', attachment_graph)
    except Exception as exc:
        result['errors'].append('audit aborted: ' + str(exc))
    result['passed'] = not result['errors'] and result['tests'] > 0
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', default=os.environ.get('MODEL_PATH') or str(ROOT/'output/rural-washhouse/round-a/lavadouro_comunitario.glb'))
    args = parser.parse_args()
    result = run(Path(args.model))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
