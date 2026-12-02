"""Supplementary sampled support audit of evaluated world-space GLB triangles.

Mixar -b --factory-startup --python-exit-code 5 --python support_checks.py -- INPUT.glb [REPORT.json] [--self-test]
API: audit(meshes, tolerance=0.005), where meshes maps object names to world-Z-up
triangle iterables. pair_contact returns sampled ray-interval evidence. self_test
mutates copies in memory only. No asset is written. Finite sampling is not proof
of structural stability, watertightness, or continuous contact.
"""
import hashlib
import importlib.util
import json
import math
import os
import re
import sys

# Import the existing observer without creating bytecode beside project files.
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('watermill_geometry', os.path.join(os.path.dirname(__file__), 'geometry.py'))
_geometry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_geometry)
bounds, hits = _geometry.bounds, _geometry._ref.hits
TOL = .005
GRID = (.1, .3, .5, .7, .9)


def pair_contact(a, b, tolerance=TOL, axis=None):
    """Ray intervals along each axis; overlap or gap <= tolerance counts.

    Each of 25 rays per axis spans the overlapping projected AABBs. Both meshes
    must have triangle hits on the SAME ray. Min/max hit intervals admit intended
    solid intersections; concave/disconnected shells can overestimate occupancy.
    """
    if not a or not b:
        return {'pass': False, 'reason': 'empty mesh'}
    selected_axis = axis
    if selected_axis not in (None, 'X', 'Y', 'Z'):
        raise ValueError('axis must be X, Y, Z or None')
    ba, bb = bounds(a), bounds(b)
    axes = []
    for axis in range(3):
        uv = [i for i in range(3) if i != axis]
        lo = [max(ba[i][0], bb[i][0]) for i in uv]
        hi = [min(ba[i][1], bb[i][1]) for i in uv]
        accepted = both = 0
        gaps = []
        if all(hi[i]-lo[i] > 1e-9 for i in range(2)):
            origin_axis = min(ba[axis][0], bb[axis][0])-1
            distance = max(ba[axis][1], bb[axis][1])-origin_axis+1
            direction = [0., 0., 0.]; direction[axis] = 1.
            for u in GRID:
                for v in GRID:
                    p = [0., 0., 0.]; p[axis] = origin_axis
                    p[uv[0]] = lo[0]+u*(hi[0]-lo[0])
                    p[uv[1]] = lo[1]+v*(hi[1]-lo[1])
                    ha, hb = hits(a, p, direction, distance), hits(b, p, direction, distance)
                    if ha and hb:
                        both += 1
                        gap = max(min(ha), min(hb))-min(max(ha), max(hb))
                        gaps.append(gap)
                        accepted += gap <= tolerance + 1e-9
        axes.append({'axis': 'XYZ'[axis], 'both_hit_samples': both,
                     'contact_samples': accepted,
                     'interval_gap_range_m': [min(gaps), max(gaps)] if gaps else None})
    best = max((x for x in axes if selected_axis is None or x['axis'] == selected_axis), key=lambda x: x['contact_samples'])
    return {'pass': best['contact_samples'] >= 3, 'axes': axes, 'required_axis': selected_axis,
            'tolerance_m': tolerance, 'samples_per_axis': 25, 'minimum_contact_samples': 3}


def audit(meshes, tolerance=TOL):
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError('tolerance must be finite and nonnegative')
    mapped = {}
    checks = []
    for name, tris in meshes.items():
        key = name.lower()
        if key in mapped:
            checks.append({'check': 'duplicate_label', 'label': key, 'pass': False})
        else:
            mapped[key] = list(tris)
    def pair(label, left, right, axis='Z'):
        missing = [n for n in left+right if not mapped.get(n)]
        if missing:
            checks.append({'check': label, 'parts': [left, right], 'pass': False, 'missing': missing})
            return
        a = [t for n in left for t in mapped[n]]
        b = [t for n in right for t in mapped[n]]
        checks.append({'check': label, 'parts': [left, right], **pair_contact(a, b, tolerance, axis)})
    def one(label, a, b, axis='Z'): pair(label, [a], [b], axis)
    front = ['wall_front_left','wall_front_right','wall_front_windowbottom','wall_front_windowtop','door_lintel']
    for side in ('left','right'):
        one('roof_gutter_'+side, 'roof_'+side, 'gutter_'+side)
        one('roof_wall_'+side, 'roof_'+side, 'wall_'+side)
        for end in ('front','back'):
            one('roof_gable_'+side+'_'+end, 'roof_'+side, 'gable_'+end)
    pair('gable_front_wall', ['gable_front'], front)
    one('gable_back_wall', 'gable_back', 'wall_back')
    for name in ['wall_left','wall_right','wall_back']+front:
        # Upper front segments and lintel do not reach foundation.
        if name in ('wall_front_windowtop','door_lintel'): continue
        one('foundation_'+name, 'foundation', name)
    for side in ('inner','outer'):
        one('bearing_pedestal_'+side, 'bearing_'+side, 'bearing_pedestal_'+side)
        one('pedestal_foot_'+side, 'bearing_pedestal_'+side, 'bearing_foot_'+side)
    for suffix in ('', '.001'):
        post, cross, side = ('trough_post'+suffix, 'trough_cross'+suffix, 'trough_side'+suffix)
        one('post_cross'+suffix, post, cross)
        one('cross_bottom'+suffix, cross, 'trough_bottom')
        one('side_bottom'+suffix, side, 'trough_bottom')
    return {'pass': bool(checks) and all(c['pass'] for c in checks), 'checks': checks,
            'method': '25 projected triangle rays per axis; >=3 shared-ray interval contacts on Z; intersections allowed',
            'limitations': 'Z-up; finite samples, closed/simple component interval assumption, not continuous contact or structural proof; no ground test for feet/posts; intended intersections allowed.'}


def self_test(meshes):
    """Observer negative controls on actual triangles, without changing input."""
    original = audit(meshes)
    controls = []
    for label, part in [('roof_gutter_left','gutter_left'), ('roof_gable_left_front','gable_front'),
                        ('bearing_pedestal_inner','bearing_inner'), ('pedestal_foot_outer','bearing_foot_outer'),
                        ('post_cross','trough_post'), ('cross_bottom.001','trough_cross.001'),
                        ('side_bottom','trough_side')]:
        source = next(c for c in original['checks'] if c['check'] == label)
        moved = dict(meshes)
        moved[part] = [tuple((p[0]+20, p[1]+20, p[2]+20) for p in t) for t in meshes[part]]
        result = next(c for c in audit(moved)['checks'] if c['check'] == label)
        controls.append({'check': label, 'baseline_pass': source['pass'], 'mutated_pass': result['pass'],
                         'pass': not result['pass'], 'note': 'translated +20m on every axis'})
    # Removing all horizontal faces from boxes preserves their AABB via side faces.
    part = 'bearing_foot_inner'
    stripped = [t for t in meshes[part] if max(p[2] for p in t)-min(p[2] for p in t) > 1e-7]
    # Test directional vertical contact directly, rather than accepting side rays.
    b = bounds(stripped); cx = (b[0][0]+b[0][1])/2; cy = (b[1][0]+b[1][1])/2
    vertical_hits = hits(stripped, (cx, cy, b[2][0]-1), (0,0,1), b[2][1]-b[2][0]+2)
    stripped_meshes = dict(meshes); stripped_meshes[part] = stripped
    stripped_check = next(c for c in audit(stripped_meshes)['checks'] if c['check'] == 'pedestal_foot_inner')
    controls.append({'check': 'removed_foot_horizontal_faces',
                     'pass': not vertical_hits and bounds(stripped)==bounds(meshes[part]) and not stripped_check['pass'],
                     'mutated_pass': stripped_check['pass'],
                     'note': 'same AABB; removed horizontal surfaces must fail vertical support audit'})
    for part, label in [('roof_left','roof_gable_left_front'), ('trough_bottom','cross_bottom')]:
        changed = dict(meshes)
        changed[part] = [tuple((p[0],p[1],p[2]+.5) for p in t) for t in meshes[part]]
        result = next(c for c in audit(changed)['checks'] if c['check'] == label)
        controls.append({'check':'raised_'+part, 'pass':not result['pass'], 'mutated_pass':result['pass']})
    return {'pass': all(c['pass'] for c in controls), 'controls': controls}


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    do_test = '--self-test' in args
    args = [a for a in args if a != '--self-test']
    if len(args) not in (1, 2):
        raise SystemExit('Usage: support_checks.py -- INPUT.glb [REPORT.json] [--self-test]')
    import bpy
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(args[0]))
    graph = bpy.context.evaluated_depsgraph_get(); meshes = {}
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH': continue
        obj = ob.evaluated_get(graph); mesh = obj.to_mesh()
        try:
            mesh.calc_loop_triangles(); matrix = obj.matrix_world
            tris = [tuple(tuple(matrix @ mesh.vertices[i].co) for i in tri.vertices) for tri in mesh.loop_triangles]
            if not all(math.isfinite(x) for tri in tris for p in tri for x in p):
                raise ValueError('non-finite geometry: '+ob.name)
            meshes[ob.name] = tris
        finally: obj.to_mesh_clear()
    report = audit(meshes)
    if do_test:
        report['self_test'] = self_test(meshes)
    with open(args[0], 'rb') as f: report['input_sha256'] = hashlib.sha256(f.read()).hexdigest()
    report['input'] = os.path.abspath(args[0]); report['mesh_labels'] = sorted(meshes)
    text = json.dumps(report, indent=2, allow_nan=False); print(text)
    if len(args) == 2:
        with open(args[1], 'w', encoding='utf8') as f: f.write(text+'\n')
    if not report['pass'] or (do_test and not report['self_test']['pass']): raise SystemExit(1)


if __name__ == '__main__': main()
