"""Audit a ready GLB with Blender/Mixar; never rebuild it.

mixar --background --factory-startup --python ferramentas/public_bicycle_repair_stand/helpers/validate_exported_geometry.py -- --ready-sha256 SHA256
The SHA must come from the builder after it signals the candidate is complete.
Reports are exclusive-create files in the claim-guarded owned staging directory.
"""
import argparse
import copy
import hashlib
import importlib.util
import itertools
import json
import math
from collections import Counter
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import intersect_ray_tri

ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / 'ferramentas' / 'public_bicycle_repair_stand'
OUT = ROOT / 'output' / 'public-bicycle-repair-stand'
INPUT = OUT / 'repair_a.glb'
STAGE = OUT / 'geometry-validation-staging'
OWNER = 'fountain-follow-on-bicycle-repair'
EPS = 1e-6  # metres; FLOAT export residual, not a gameplay clearance


def load_observer():
    spec = importlib.util.spec_from_file_location('stand_source_geometry', TOOLS / 'geometry.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.TOL = EPS
    return mod


def guard():
    claim = json.loads((TOOLS / 'ownership.json').read_text(encoding='utf-8'))
    if (claim.get('id'), claim.get('owner')) != ('public_bicycle_repair_stand', OWNER):
        raise RuntimeError('ownership claim mismatch')
    expected = ROOT.resolve() / 'output' / 'public-bicycle-repair-stand'
    if OUT.is_symlink() or OUT.resolve() != expected or not OUT.is_dir():
        raise RuntimeError('unowned output directory')
    if INPUT.is_symlink() or INPUT.resolve().parent != expected or not INPUT.is_file():
        raise RuntimeError('invalid candidate path')
    if STAGE.is_symlink() or STAGE.resolve().parent != expected:
        raise RuntimeError('invalid staging path')


def box_proof(obj):
    """Return measured box and actual triangles only after complete mesh proof."""
    mesh = obj.data
    mesh.calc_loop_triangles()
    mat = obj.matrix_world.copy()
    if mat.to_3x3().determinant() <= 0:
        raise ValueError(obj.name + ': mirrored/singular transform unsupported')
    normal_mat = mat.to_3x3().inverted().transposed()
    vertices = [mat @ v.co for v in mesh.vertices]
    if not vertices or any(not math.isfinite(x) for v in vertices for x in v):
        raise ValueError(obj.name + ': nonfinite or empty vertices')
    lo = [min(v[i] for v in vertices) for i in range(3)]
    hi = [max(v[i] for v in vertices) for i in range(3)]
    if any(hi[i] - lo[i] <= EPS for i in range(3)):
        raise ValueError(obj.name + ': degenerate bounds')
    corners = list(itertools.product((0, 1), repeat=3))
    ids = []
    for v in vertices:
        choices = [tuple(c) for c in corners if all(abs(v[i] - (hi[i] if c[i] else lo[i])) <= EPS for i in range(3))]
        if len(choices) != 1:
            raise ValueError(obj.name + ': vertex is not a unique box corner')
        ids.append(choices[0])
    if set(ids) != set(corners) or len(mesh.loop_triangles) != 12:
        raise ValueError(obj.name + ': missing corners or not 12 triangles')
    edges = Counter(); directed = Counter(); faces = Counter(); volume_terms = []; triangles = []
    # Evaluate the triple product relative to a nearby corner in Python doubles;
    # mathutils vector cross/dot use float and lose precision far from origin.
    origin = tuple(vertices[0])
    for tri in mesh.loop_triangles:
        indexes = list(tri.vertices); p, q, r = [vertices[i] for i in indexes]
        cross = (q-p).cross(r-p)
        if cross.length <= EPS * EPS:
            raise ValueError(obj.name + ': degenerate triangle')
        normal = cross.normalized()
        common = [(axis, side) for axis in range(3) for side in (0, 1)
                  if all(ids[i][axis] == side for i in indexes)]
        if len(common) != 1:
            raise ValueError(obj.name + ': triangle not on one box face')
        axis, side = common[0]
        target = Vector((0, 0, 0)); target[axis] = 1 if side else -1
        if normal.dot(target) < 1 - 1e-5:
            raise ValueError(obj.name + ': incorrect winding')
        for loop_id in tri.loops:
            n = normal_mat @ mesh.loops[loop_id].normal
            if n.length == 0 or n.normalized().dot(normal) < 1 - 1e-5:
                raise ValueError(obj.name + ': imported normal differs from winding')
        faces[axis, side] += 1
        a, b, c = [tuple(float(v[i]) - origin[i] for i in range(3)) for v in (p, q, r)]
        volume_terms.append((a[0]*(b[1]*c[2]-b[2]*c[1]) + a[1]*(b[2]*c[0]-b[0]*c[2]) + a[2]*(b[0]*c[1]-b[1]*c[0])) / 6)
        triangles.append((tuple(p), tuple(q), tuple(r)))
        for a, b in zip(indexes, indexes[1:] + indexes[:1]):
            u, v = ids[a], ids[b]
            edges[tuple(sorted((u, v)))] += 1; directed[u, v] += 1
    volume = math.fsum(volume_terms)
    expected = math.prod(hi[i] - lo[i] for i in range(3))
    if (set(faces) != {(a, s) for a in range(3) for s in (0, 1)}
            or any(n != 2 for n in faces.values()) or any(n != 2 for n in edges.values())
            or any(directed[v, u] != n for (u, v), n in directed.items())
            or volume <= 0 or abs(volume - expected) > max(1e-9, expected * 1e-5)):
        raise ValueError(obj.name + ': box shell, edge orientation, or volume failed')
    return {'name': obj.name, 'material': '', 'min': lo, 'max': hi}, triangles


def first_hit(parts, origin, direction, distance):
    origin = Vector(origin); direction = Vector(direction).normalized(); hits = []
    for part in parts:
        for triangle in part['triangles']:
            hit = intersect_ray_tri(*(Vector(v) for v in triangle), direction, origin, True)
            if hit is not None:
                t = (hit - origin).dot(direction)
                if EPS < t <= distance + EPS:
                    hits.append((t, part['box']['name']))
    return min(hits) if hits else None


def observe(parts, observer):
    boxes = [p['box'] for p in parts]
    result = observer.validate(boxes)
    errors = list(result['errors'])
    by = {p['box']['name']: p['box'] for p in parts}
    # Sample actual triangles from the entire assembly, not just tray or arm subset.
    # Fixed design region: 3x3 downward rays must encounter the floor first.
    cavity_hits = []
    for x in (.35, .44, .53):
        for y in (-.14, 0, .14):
            hit = first_hit(parts, (x, y, .86), (0, 0, -1), .12)
            cavity_hits.append(hit)
            if hit is None or hit[1] != 'tray_floor' or abs(hit[0] - .10) > EPS:
                errors.append('whole-assembly tray ray blocked/missing: %s,%s %s' % (x, y, hit))
    # Sample the top of each rim independently; the interior samples above
    # establish the open region, while these establish its surrounding edge.
    rim_hits = []
    for name, x, y in (('rim_left', .31, 0), ('rim_right', .57, 0),
                       ('rim_front', .44, -.19), ('rim_back', .44, .19)):
        hit = first_hit(parts, (x, y, .86), (0, 0, -1), .12)
        rim_hits.append({'expected': name, 'hit': hit})
        if hit is None or hit[1] != name or abs(hit[0] - .03) > EPS:
            errors.append('whole-assembly rim ray blocked/missing: %s %s' % (name, hit))
    # Horizontal segment spanning the interior between arms, sampled at 3 depths
    # and two heights. Starting and ending just inside the nominal open gap.
    gap_hits = []
    for y in (.15, .30, .48):
        for z in (1.32, 1.38):
            hit = first_hit(parts, (-.179, y, z), (1, 0, 0), .358)
            gap_hits.append(hit)
            if hit is not None:
                errors.append('whole-assembly arm gap ray obstructed: %s,%s %s' % (y, z, hit))
    return {'passed': not errors, 'errors': errors, 'analytic': result,
            'cavity_first_hits': cavity_hits, 'rim_first_hits': rim_hits, 'arm_gap_hits': gap_hits}


def shifted(parts, name, axis, amount):
    p = next(p for p in parts if p['box']['name'] == name)
    p['box']['min'][axis] += amount; p['box']['max'][axis] += amount
    p['triangles'] = [tuple(tuple(c + (amount if i == axis else 0) for i, c in enumerate(v)) for v in tri) for tri in p['triangles']]


def controls(original, observer):
    results = {}
    def check(label, action, expected):
        p = copy.deepcopy(original); action(p); res = observe(p, observer)
        expected = [expected] if isinstance(expected, str) else expected
        results[label] = {'expected_errors': expected, 'rejected_for_expected_reason': not res['passed'] and all(any(e == wanted or e.startswith(wanted + ':') for e in res['errors']) for wanted in expected), 'errors': res['errors']}
    for name in ('column', 'arm_left', 'arm_right'):
        axis = 2 if name == 'column' else 1
        joint = {'column': 'column/footplate', 'arm_left': 'arm_left/head', 'arm_right': 'arm_right/head'}[name]
        for label, delta in (('raised_or_separated', .002), ('buried', -.002)):
            check(name + '_' + label + '_2mm', lambda p, n=name, a=axis, d=delta: shifted(p, n, a, d), 'missing/full-coverage joint: ' + joint)
    check('disconnected_cap', lambda p: shifted(p, 'cap_left', 1, .01), 'missing/full-coverage joint: cap_left/arm_left')
    check('missing_foundation', lambda p: p.__setitem__(slice(None), [v for v in p if v['box']['name'] != 'foundation']), 'role set mismatch')
    check('assembly_raised', lambda p: [shifted(p, x['box']['name'], 2, .01) for x in p], 'foundation off ground datum')
    # Move actual imported solids into sampled empty regions; require the ray-specific RED.
    check('cavity_ray_obstruction', lambda p: shifted(p, 'tray_floor', 2, .04), 'whole-assembly tray ray blocked/missing')
    check('arm_gap_ray_obstruction', lambda p: shifted(p, 'arm_left', 0, .20), 'whole-assembly arm gap ray obstructed')
    def remove(p, name):
        p[:] = [v for v in p if v['box']['name'] != name]
    def float_tray(p):
        for name in ('tray_floor', 'rim_left', 'rim_right', 'rim_front', 'rim_back'):
            shifted(p, name, 2, .01)
    check('floating_tray', float_tray, ['missing/full-coverage joint: tray_floor/bracket_front', 'missing/full-coverage joint: tray_floor/bracket_back'])
    for name in ('bracket_front', 'bracket_back'):
        check('removed_' + name, lambda p, n=name: remove(p, n),
              ['missing/full-coverage joint: tray_floor/' + name, 'missing/full-coverage joint: ' + name + '/column'])
    check('detached_head', lambda p: shifted(p, 'head', 2, .01), 'missing/full-coverage joint: head/column')
    def add_blocker(p, name, lo, hi):
        box = {'name': name, 'material': '', 'min': list(lo), 'max': list(hi)}
        vertices, faces = observer.box_mesh(box)
        p.append({'box': box, 'triangles': [tuple(vertices[i] for i in face) for face in faces]})
    check('synthetic_cavity_cap', lambda p: add_blocker(p, 'synthetic_cavity_cap', (.32, -.18, .82), (.56, .18, .825)),
          ['whole-assembly tray ray blocked/missing', 'tray cavity obstructed: synthetic_cavity_cap'])
    check('synthetic_gap_blocker', lambda p: add_blocker(p, 'synthetic_gap_blocker', (-.02, .14, 1.31), (.02, .49, 1.39)),
          'whole-assembly arm gap ray obstructed')
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ready-sha256', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    if len(args.ready_sha256) != 64 or any(c not in '0123456789abcdef' for c in args.ready_sha256):
        raise ValueError('ready SHA must be 64 lowercase hex characters')
    guard()
    data = INPUT.read_bytes(); digest = hashlib.sha256(data).hexdigest()
    if digest != args.ready_sha256:
        raise RuntimeError('candidate does not match builder-ready SHA256')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(INPUT))
    bpy.context.view_layer.update()
    observer = load_observer()
    parts = []
    for obj in bpy.context.scene.objects:
        if obj.type == 'MESH':
            box, tris = box_proof(obj); parts.append({'box': box, 'triangles': tris})
        elif obj.type not in ('EMPTY',):
            raise ValueError('unexpected imported object: ' + obj.name)
    baseline = observe(parts, observer)
    negative = controls(parts, observer)
    result = {'input': str(INPUT), 'sha256': digest, 'geometry_sha256': hashlib.sha256((TOOLS / 'geometry.py').read_bytes()).hexdigest(),
              'validator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'tolerance_m': EPS,
              'mesh_box_proofs': len(parts), 'baseline': baseline, 'negative_controls': negative,
              'scope': 'Imported transformed box shells and normals, analytic box joints, sampled whole-assembly triangle rays; not physical certification.',
              'passed': baseline['passed'] and all(c['rejected_for_expected_reason'] for c in negative.values())}
    guard()
    if hashlib.sha256(INPUT.read_bytes()).hexdigest() != digest:
        raise RuntimeError('candidate changed during audit; no report written')
    STAGE.mkdir(exist_ok=True)
    guard()
    target = STAGE / ('geometry-expanded-controls-' + digest + '.json')
    if target.is_symlink() or target.resolve().parent != STAGE.resolve():
        raise RuntimeError('invalid report path')
    with target.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    print(json.dumps({'report': str(target), 'passed': result['passed'], 'baseline_errors': baseline['errors'], 'negative_controls': len(negative)}, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
