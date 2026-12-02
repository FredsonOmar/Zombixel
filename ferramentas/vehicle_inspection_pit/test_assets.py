#!/usr/bin/env python3
"""Offline GLB audit for the inspection pit. Does not run Godot or modify assets.

Assumptions: pieces are axis-aligned solid boxes in glTF Y-up coordinates.
Tolerance is 0.0001 world units. Finite rays and AABB tests are not a physics
or self-intersection certification. Reports use the hash of the actual input.
"""
import argparse
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np

TOL = 1e-4
REQUIRED = ('bottom', 'long_left', 'long_right', 'end_front', 'end_back',
            'ledge_left', 'ledge_right')
FORMATS = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2',
           5125: '<u4', 5126: '<f4'}
SIZES = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
ATTR_ERRORS = []
ATTR_STATS = {}


def load_glb(path):
    data = Path(path).read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) < 20 or data[:4] != b'glTF':
        raise ValueError('not a GLB')
    _, version, length = struct.unpack_from('<4sII', data)
    if version != 2 or length != len(data):
        raise ValueError('invalid GLB version or length')
    chunks = []
    offset = 12
    while offset < len(data):
        if offset + 8 > len(data):
            raise ValueError('truncated chunk header')
        size, kind = struct.unpack_from('<II', data, offset)
        offset += 8
        if size % 4 or offset + size > len(data):
            raise ValueError('invalid GLB chunk length')
        chunks.append((kind, data[offset:offset + size]))
        offset += size
    if not chunks or chunks[0][0] != 0x4e4f534a:
        raise ValueError('missing JSON chunk')
    doc = json.loads(chunks[0][1].decode('utf-8').rstrip(' \0'))
    bins = [x for k, x in chunks if k == 0x004e4942]
    buffers = doc.get('buffers', [])
    if len(buffers) != 1 or 'uri' in buffers[0] or len(bins) != 1:
        raise ValueError('requires one embedded binary buffer')
    blob = bins[0]
    if buffers[0]['byteLength'] > len(blob):
        raise ValueError('truncated buffer')

    def accessor(index):
        a = doc['accessors'][index]
        if 'sparse' in a or a.get('normalized', False):
            raise ValueError('sparse/normalized geometry accessor unsupported')
        view = doc['bufferViews'][a['bufferView']]
        if view.get('buffer', 0) != 0:
            raise ValueError('external buffer unsupported')
        dtype = np.dtype(FORMATS[a['componentType']])
        n = SIZES[a['type']]
        count = a['count']
        stride = view.get('byteStride', dtype.itemsize * n)
        start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
        end = start + (count - 1) * stride + dtype.itemsize * n if count else start
        if stride < dtype.itemsize * n or start < view.get('byteOffset', 0) or end > view.get('byteOffset', 0) + view['byteLength'] or end > buffers[0]['byteLength']:
            raise ValueError('accessor out of buffer bounds')
        return np.ndarray((count, n), dtype=dtype, buffer=blob, offset=start,
                          strides=(stride, dtype.itemsize)).copy()

    def matrix(node):
        if 'matrix' in node:
            if any(k in node for k in ('translation', 'rotation', 'scale')):
                raise ValueError('node has matrix and TRS')
            return np.array(node['matrix'], dtype=float).reshape((4, 4), order='F')
        t = np.array(node.get('translation', [0, 0, 0]), dtype=float)
        s = np.array(node.get('scale', [1, 1, 1]), dtype=float)
        x, y, z, w = node.get('rotation', [0, 0, 0, 1])
        if abs(x*x+y*y+z*z+w*w-1) > 1e-4:
            raise ValueError('non-unit rotation')
        r = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                      [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                      [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        m = np.eye(4); m[:3, :3] = r @ np.diag(s); m[:3, 3] = t
        return m

    pieces = {}
    nodes = doc.get('nodes', [])
    scene = doc.get('scene', 0)
    roots = doc['scenes'][scene]['nodes']
    seen = set()
    def walk(i, parent):
        if i in seen:
            raise ValueError('node appears twice or cycle')
        seen.add(i)
        node = nodes[i]
        world = parent @ matrix(node)
        if not np.isfinite(world).all() or abs(np.linalg.det(world[:3, :3])) < 1e-12:
            raise ValueError('invalid transform')
        if 'mesh' in node:
            mesh = doc['meshes'][node['mesh']]
            name = node.get('name') or mesh.get('name')
            if not name or name in pieces:
                raise ValueError('missing or duplicate piece name: ' + str(name))
            verts, faces = [], []
            for prim in mesh['primitives']:
                if prim.get('mode', 4) != 4 or 'POSITION' not in prim['attributes']:
                    raise ValueError('only POSITION triangle primitives supported')
                pos_acc = doc['accessors'][prim['attributes']['POSITION']]
                if pos_acc['type'] != 'VEC3' or pos_acc['componentType'] != 5126:
                    raise ValueError('POSITION must be float VEC3')
                pos = accessor(prim['attributes']['POSITION']).astype(float)
                pos = (world @ np.column_stack((pos, np.ones(len(pos)))).T).T[:, :3]
                if 'indices' in prim:
                    ia = doc['accessors'][prim['indices']]
                    if ia['type'] != 'SCALAR' or ia['componentType'] not in (5121, 5123, 5125):
                        raise ValueError('invalid indices accessor')
                    idx = accessor(prim['indices']).reshape(-1).astype(np.int64)
                else:
                    idx = np.arange(len(pos))
                if len(idx) % 3 or not len(idx) or idx.max() >= len(pos):
                    raise ValueError('invalid triangle indices')
                attrs = prim['attributes']
                if 'NORMAL' not in attrs or 'TEXCOORD_0' not in attrs:
                    ATTR_ERRORS.append(name + ': missing NORMAL or TEXCOORD_0')
                else:
                    normal = accessor(attrs['NORMAL']).astype(float)
                    uv = accessor(attrs['TEXCOORD_0']).astype(float)
                    if normal.shape != pos.shape or uv.shape != (len(pos), 2) or not np.isfinite(normal).all() or not np.isfinite(uv).all():
                        ATTR_ERRORS.append(name + ': invalid NORMAL or TEXCOORD_0')
                    else:
                        lengths = np.linalg.norm(normal, axis=1)
                        transformed = normal @ np.linalg.inv(world[:3, :3])
                        lengths_world = np.linalg.norm(transformed, axis=1)
                        if np.any(abs(lengths-1) > 1e-4) or np.any(lengths_world < 1e-12):
                            ATTR_ERRORS.append(name + ': non-unit or zero NORMAL')
                        else:
                            transformed /= lengths_world[:, None]
                            triangles = pos[idx.reshape(-1, 3)]
                            face_n = np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0])
                            face_len = np.linalg.norm(face_n, axis=1)
                            if np.any(face_len < 1e-12):
                                ATTR_ERRORS.append(name + ': degenerate normal face')
                            else:
                                face_n /= face_len[:, None]
                                dots = np.einsum('ijk,ik->ij', transformed[idx.reshape(-1, 3)], face_n)
                                if np.any(dots < .999): ATTR_ERRORS.append(name + ': NORMAL disagrees with world winding')
                                uvtri = uv[idx.reshape(-1, 3)]
                                du = uvtri[:, 1]-uvtri[:, 0]; dv = uvtri[:, 2]-uvtri[:, 0]
                                if np.any(abs(du[:, 0]*dv[:, 1]-du[:, 1]*dv[:, 0]) < 1e-12): ATTR_ERRORS.append(name + ': degenerate UV triangle')
                                ATTR_STATS[name] = {'normal_corners': int(dots.size), 'min_normal_dot': float(dots.min()), 'world_determinant': float(np.linalg.det(world[:3, :3]))}
                faces.append(idx.reshape(-1, 3) + sum(len(v) for v in verts)); verts.append(pos)
            pieces[name] = (np.concatenate(verts), np.concatenate(faces))
        for child in node.get('children', []):
            walk(child, world)
    for root in roots:
        walk(root, np.eye(4))
    return digest, pieces


def ray(origin, direction, vertices, faces):
    """Nearest strictly forward intersection with actual triangles."""
    tri = vertices[faces]
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    h = np.cross(np.broadcast_to(direction, e2.shape), e2)
    a = np.einsum('ij,ij->i', e1, h)
    good = np.abs(a) > 1e-12
    inv = np.zeros_like(a); inv[good] = 1 / a[good]
    s = origin - tri[:, 0]
    u = inv * np.einsum('ij,ij->i', s, h)
    q = np.cross(s, e1)
    v = inv * np.einsum('j,ij->i', direction, q)
    t = inv * np.einsum('ij,ij->i', e2, q)
    hit = good & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1+1e-9) & (t > TOL)
    return float(t[hit].min()) if hit.any() else None


def audit(pieces):
    errors, checks, boxes = [], {}, {}
    def fail(msg): errors.append(msg)
    for name in REQUIRED:
        if name not in pieces: fail('missing required piece: ' + name)
    for prefix in ('stair_', 'lamp_mount_', 'lamp_lens_'):
        if not any(n.startswith(prefix) for n in pieces): fail('missing piece family: ' + prefix)
    mounts = {n[len('lamp_mount_'):] for n in pieces if n.startswith('lamp_mount_')}
    lenses = {n[len('lamp_lens_'):] for n in pieces if n.startswith('lamp_lens_')}
    if mounts != lenses: fail('lamp mounts and lenses do not have matching suffixes')
    stairs = sorted(int(n[6:]) for n in pieces if re.fullmatch(r'stair_\d+', n))
    if stairs and stairs != list(range(len(stairs))): fail('stair indices must be contiguous from zero')
    for name, (v, f) in pieces.items():
        if not len(v) or not len(f) or not np.isfinite(v).all():
            fail(name + ': empty or nonfinite mesh'); continue
        lo, hi = v.min(axis=0), v.max(axis=0)
        boxes[name] = (lo, hi)
        if np.any(hi-lo <= TOL): fail(name + ': degenerate bounds'); continue
        tri = v[f]
        area = np.linalg.norm(np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]), axis=1)/2
        if np.any(area < 1e-12): fail(name + ': degenerate triangle')
        # Weld duplicated render vertices by position before testing topological closure.
        _, ids = np.unique(np.round(v / (TOL / 10)).astype(np.int64), axis=0, return_inverse=True)
        edges = Counter(); oriented = Counter()
        for face in ids[f]:
            for a, b in zip(face, np.roll(face, -1)):
                edges[tuple(sorted((int(a), int(b))))] += 1
                oriented[(int(a), int(b))] += 1
        if any(c != 2 for c in edges.values()) or any(oriented[(a,b)] != oriented[(b,a)] for a,b in oriented):
            fail(name + ': mesh is not closed, consistently oriented two-manifold')
        volume = float(np.einsum('ij,ij->i', tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum()/6)
        expected = float(np.prod(hi-lo))
        # Every triangle must lie on a box plane, and volume must fill the box.
        on_box = np.zeros(len(f), dtype=bool)
        for axis in range(3):
            for plane in (lo[axis], hi[axis]):
                on_box |= np.all(np.abs(tri[:, :, axis]-plane) <= TOL, axis=1)
        if len(np.unique(ids)) != 8 or len(f) != 12 or not on_box.all() or volume <= 0 or abs(volume-expected) > max(1e-9, expected*1e-4):
            fail(name + ': not a solid axis-aligned box')
        checks[name] = {'bounds': [lo.tolist(), hi.tolist()], 'vertices': len(v),
                        'triangles': len(f), 'volume': volume}
    # Since certified pieces fill their AABBs, AABB intersection is exact for them.
    names = sorted(boxes)
    contacts = []
    for i, a in enumerate(names):
        for b in names[i+1:]:
            alo, ahi = boxes[a]; blo, bhi = boxes[b]
            overlap = np.minimum(ahi, bhi)-np.maximum(alo, blo)
            if np.all(overlap > TOL):
                fail('volume intersection: ' + a + ' / ' + b)
            elif np.all(overlap >= -TOL) and np.count_nonzero(overlap > TOL) >= 2:
                contacts.append([a, b])
            # Same-facing exterior planes cannot share positive area.
            for axis in range(3):
                other = [k for k in range(3) if k != axis]
                if all(overlap[k] > TOL for k in other):
                    for side in (0, 1):
                        if abs(boxes[a][side][axis] - boxes[b][side][axis]) <= TOL:
                            fail('same-facing exterior overlap: ' + a + ' / ' + b)
    # Named load-bearing interfaces. End walls can meet the bottom or a long wall.
    contactset = {frozenset(pair) for pair in contacts}
    def connected(a, alternatives):
        if a in boxes and not any(frozenset((a, b)) in contactset for b in alternatives):
            fail(a + ': no face contact with ' + ', '.join(alternatives))
    connected('long_left', ['bottom']); connected('long_right', ['bottom'])
    connected('end_front', ['bottom', 'long_left', 'long_right'])
    connected('end_back', ['bottom', 'long_left', 'long_right'])
    connected('ledge_left', ['long_left']); connected('ledge_right', ['long_right'])
    for suffix in mounts & lenses:
        connected('lamp_lens_' + suffix, ['lamp_mount_' + suffix])
        connected('lamp_mount_' + suffix, ['long_left', 'long_right', 'end_front', 'end_back', 'bottom'])
    for name in pieces:
        if name.startswith('stair_'):
            connected(name, [n for n in pieces if n != name and (n in REQUIRED or n.startswith('stair_'))])
    # Required full-footprint support; no alternatives can substitute for the named base.
    interfaces = []
    relations = [('long_left', 'bottom', 1, 0), ('long_right', 'bottom', 1, 0),
                 ('end_front', 'bottom', 1, 0), ('end_front_right', 'bottom', 1, 0),
                 ('end_back', 'bottom', 1, 0), ('ledge_left', 'long_left', 1, 0),
                 ('ledge_right', 'long_right', 1, 0)]
    relations += [(n, 'bottom', 1, 0) for n in pieces if re.fullmatch(r'stair_\d+', n)]
    relations += [('lamp_mount_'+s, 'long_left', 0, 0) for s in sorted(mounts)]
    relations += [('lamp_lens_'+s, 'lamp_mount_'+s, 0, 0) for s in sorted(lenses)]
    for child, support, axis, side in relations:
        if child not in boxes or support not in boxes:
            fail('missing interface: '+child+' / '+support); continue
        lo, hi = boxes[child]; slo, shi = boxes[support]
        gap = float((lo if side == 0 else hi)[axis] - (shi if side == 0 else slo)[axis])
        dims = [k for k in range(3) if k != axis]
        expected_area = float(np.prod((hi-lo)[dims]))
        coverage = float(np.prod(np.maximum(0, np.minimum(hi, shi)[dims]-np.maximum(lo, slo)[dims])))
        budget = float(2*sum((hi-lo)[dims])*TOL)
        ok = abs(gap) <= TOL and expected_area-coverage <= budget
        interfaces.append({'child': child, 'support': support, 'axis': axis, 'gap': gap, 'expected_area': expected_area, 'covered_area': coverage, 'area_tolerance': budget, 'passed': ok})
        if not ok: fail('interface incomplete: '+child+' / '+support)
    if len(stairs) != 7: fail('stair count must be seven')
    # Rays originate above the rim; exclude only actual stair footprint.
    rays = []
    if all(n in boxes for n in ('bottom', 'long_left', 'long_right', 'end_front', 'end_back')):
        l, r = boxes['long_left'], boxes['long_right']
        sides = sorted((l, r), key=lambda x: (x[0][0]+x[1][0])/2)
        x0, x1 = sides[0][1][0], sides[1][0][0]
        ends = sorted((boxes['end_front'], boxes['end_back']), key=lambda x: (x[0][2]+x[1][2])/2)
        z0, z1 = ends[0][1][2], ends[1][0][2]
        floor = boxes['bottom'][1][1]
        top = min(l[1][1], r[1][1])
        if x1-x0 <= 4*TOL or z1-z0 <= 4*TOL or top-floor <= 4*TOL:
            fail('invalid cavity envelope (expected X width, Y height, Z length)')
        else:
            for x in np.linspace(x0 + .1*(x1-x0), x0 + .9*(x1-x0), 7):
                for z in np.linspace(z0 + .1*(z1-z0), z0 + .9*(z1-z0), 11):
                    if any(lo[0]-TOL <= x <= hi[0]+TOL and lo[2]-TOL <= z <= hi[2]+TOL for n, (lo, hi) in boxes.items() if re.fullmatch(r'stair_\d+', n)):
                        continue
                    origin = np.array([x, max(b[1][1] for b in boxes.values()) + .1, z])
                    down = [(ray(origin, np.array([0.,-1.,0.]), *mesh), n) for n, mesh in pieces.items()]
                    down = sorted((d,n) for d,n in down if d is not None)
                    rays.append({'origin': origin.tolist(), 'down': down[0] if down else None})
                    if not down or down[0][1] != 'bottom': fail('cavity ray does not reach bottom at ' + str(origin.tolist()))
    if 'bottom' in boxes and abs(boxes['bottom'][0][1]) > TOL: fail('bottom: datum not at y=0')
    return {'passed': not errors, 'tests': len(checks) + len(names)*(len(names)-1)//2 + len(rays),
            'measurements': {'piece_count': len(pieces), 'piece_audit': checks, 'contacts': contacts, 'interfaces': interfaces, 'cavity_rays': rays, 'contact_count': len(contacts), 'ray_count': len(rays), 'tolerance': TOL}, 'errors': errors}


def adversarial(pieces, baseline):
    """Exercise failure detection against mutations of the actual model in memory."""
    outcomes = {}
    def probe(name, mutant, expected):
        result = audit(mutant)
        outcomes[name] = {'rejected': not result['passed'], 'detected': any(expected in e for e in result['errors'])}
    if 'long_left' in pieces:
        missing = dict(pieces); missing.pop('long_left')
        probe('missing_wall', missing, 'missing required piece: long_left')
        moved = dict(pieces); v, f = moved['long_left']; moved['long_left'] = (v + np.array([-100., 0., 0.]), f)
        probe('detached_wall', moved, 'long_left: no face contact')
    if 'bottom' in pieces:
        duplicate = dict(pieces); duplicate['adversarial_duplicate'] = pieces['bottom']
        probe('duplicate_solid', duplicate, 'volume intersection:')
        broken = dict(pieces); v, f = broken['bottom']; broken['bottom'] = (v, f[:-1])
        probe('open_bottom', broken, 'bottom: mesh is not closed')
        inverted = dict(pieces); inverted['bottom'] = (v, f[:, ::-1])
        probe('inverted_bottom', inverted, 'bottom: not a solid')
        probe('duplicate_same_facing', duplicate, 'same-facing exterior overlap:')
    if 'ledge_left' in pieces:
        for label, delta in [('raised', .01), ('buried', -.01)]:
            mutant = dict(pieces); v, f = mutant['ledge_left']
            mutant['ledge_left'] = (v + np.array([0., delta, 0.]), f)
            probe('ledge_'+label, mutant, 'interface incomplete: ledge_left / long_left')
        mutant = dict(pieces); mutant.pop('long_left', None)
        probe('support_removed', mutant, 'missing interface: ledge_left / long_left')
    if 'bottom' in pieces and baseline['measurements']['cavity_rays']:
        origin = np.array(baseline['measurements']['cavity_rays'][0]['origin'])
        v, f = pieces['bottom']; lo, hi = v.min(axis=0), v.max(axis=0)
        cap_lo = origin + np.array([-.02, -.2, -.02]); cap_hi = origin + np.array([.02, -.19, .02])
        cap = cap_lo + (v-lo)/(hi-lo)*(cap_hi-cap_lo)
        mutant = dict(pieces); mutant['synthetic_cap'] = (cap, f)
        probe('synthetic_cap', mutant, 'cavity ray does not reach bottom')
        outcomes['cap_removed'] = {'rejected': not baseline['passed'], 'detected': baseline['passed'] and not audit(mutant)['passed']}
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True, help='path to GLB')
    args = parser.parse_args()
    result = {'passed': False, 'sha256': None, 'tests': 0, 'measurements': {}, 'errors': []}
    try:
        # Hash is retained even when parsing fails.
        result['sha256'] = hashlib.sha256(Path(args.model).read_bytes()).hexdigest()
        digest, pieces = load_glb(args.model)
        result = audit(pieces); result['sha256'] = digest
        controls = adversarial(pieces, result)
        result['measurements']['adversarial_controls'] = controls
        result['measurements']['attribute_checks'] = ATTR_STATS
        result['errors'].extend(ATTR_ERRORS)
        if ATTR_ERRORS: result['passed'] = False
        if len(controls) != 11 or not all(c['detected'] and (c['rejected'] or n == 'cap_removed') for n, c in controls.items()):
            result['errors'].append('adversarial controls incomplete or failed')
            result['passed'] = False
        # Do not claim full audit until the remaining independent requirements exist.
        result['errors'].append('audit incomplete: stair rise/run and entrance geometry, positive wall rays, per-interface mutation coverage, and explicit cap-removal isolation are not verified')
        result['passed'] = False
    except Exception as exc:
        result['errors'].append(type(exc).__name__ + ': ' + str(exc))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
