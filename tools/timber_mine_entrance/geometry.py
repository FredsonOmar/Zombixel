"""Sampled imported-triangle audit; Z up, X across portal, Y depth.

Run Mixar: -b --factory-startup --threads 4 --python-exit-code 5 --python
  ABS/geometry.py -- INPUT.glb [REPORT.json]
Nothing is saved to the GLB. Distances are in metres. Finite samples are not a
structural, collision, visual, or continuous-coverage certification.
"""
import hashlib
import json
import math
import os
import re
import sys

# Reuse the read-only lookout audit's triangle intersection and vertical contact.
import importlib.util
_spec = importlib.util.spec_from_file_location('lookout_geometry', os.path.join(os.path.dirname(__file__), '..', 'forest_lookout_tower', 'geometry.py'))
_lookout = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_lookout)
bounds, hits, contact = _lookout.bounds, _lookout.hits, _lookout.contact

TOL = .10
GRID = (.2, .5, .8)


def normalized(name):
    # Blender may add numeric duplicate suffixes; don't silently combine them.
    return re.sub(r'\.\d{3}$', '', name).lower().replace('-', '_')


def solid(tris):
    """Weld coincident positions for render-split meshes; test closed oriented edges."""
    edges = {}
    degenerate = 0
    for tri in tris:
        p = [tuple(round(x, 5) for x in v) for v in tri]
        a, b, c = p
        cross = ((b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]),
                 (b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2]),
                 (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
        if sum(x*x for x in cross) < 1e-16:
            degenerate += 1
        for u, v in ((a,b), (b,c), (c,a)):
            key = tuple(sorted((u,v)))
            edges.setdefault(key, []).append((u,v))
    boundary = sum(len(v) != 2 for v in edges.values())
    winding = sum(len(v) == 2 and v[0] != v[1][::-1] for v in edges.values())
    return {'pass': bool(tris) and not (boundary or winding or degenerate),
            'triangles': len(tris), 'non_two_sided_edges': boundary,
            'inconsistent_edges': winding, 'degenerate_triangles': degenerate,
            'note': 'Weld 1e-5 m; tests closure and consistent winding, not outward normals or self-intersections.'}


def multi_contact(a, b):
    # Inspect actual triangle crossings on all three projected planes, in both
    # directions. Either ordering permits end-to-side joints of diagonal braces.
    candidates = []
    for axis in range(3):
        order = [i for i in range(3) if i != axis] + [axis]
        def permute(ts): return [tuple(tuple(p[i] for i in order) for p in t) for t in ts]
        aa, bb = permute(a), permute(b)
        for low, high in ((aa,bb),(bb,aa)):
            r = contact(low, high, TOL)
            r['axis'] = 'XYZ'[axis]
            candidates.append(r)
    good = [r for r in candidates if r['pass']]
    return {'pass': bool(good), 'best': max(good or candidates, key=lambda x:x['contact_samples']),
            'method': '5x5 projected triangle rays; >=3 gaps within +/-0.10m, any axis/order'}


def audit(meshes):
    mapped = {}
    checks = []
    for name, ts in meshes.items():
        key = normalized(name)
        if key in mapped:
            checks.append({'check':'duplicate_label', 'label':key, 'pass':False})
        else: mapped[key] = ts
    def get(name):
        ts = mapped.get(name, [])
        if not ts: checks.append({'check':'required_label', 'label':name, 'pass':False})
        return ts
    def pair(label, a, b, vertical=False):
        aa, bb = get(a), get(b)
        if aa and bb:
            result = contact(aa, bb, TOL) if vertical else multi_contact(aa, bb)
            checks.append({'check':label, 'parts':[a,b], **result})
    for i in range(3):
        for side in ('left','right'):
            pair('jamb_shoe', f'shoe_{i}_{side}', f'jamb_{i}_{side}', True)
            pair('shoe_floor', 'floor', f'shoe_{i}_{side}', True)
            pair('lintel_jamb', f'jamb_{i}_{side}', f'lintel_{i}', True)
    for side in ('left','right'):
        pair('brace_jamb', f'brace_{side}', f'jamb_0_{side}')
        pair('brace_lintel', f'brace_{side}', 'lintel_0')
    for name, ts in sorted(mapped.items()):
        if re.match(r'^(jamb_\d+_(left|right)|lintel_\d+|shoe_\d+_(left|right)|brace_(left|right))$', name):
            checks.append({'check':'solid_topology', 'label':name, **solid(ts)})
    # Sample between inner jamb faces and under the lowest lintel, from first
    # frame through last frame. Exclude rear rock from clearance but test it
    # separately beyond the innermost frame.
    required = [get(f'jamb_{i}_{s}') for i in range(3) for s in ('left','right')]
    lintels = [get(f'lintel_{i}') for i in range(3)]
    rocks = [get('rock_'+s) for s in ('left','right','ceiling','rear')]
    floor = get('floor')
    if all(required + lintels + rocks + [floor]):
        jb = [bounds(t) for t in required]
        xlo = max(jb[2*i][0][1] for i in range(3))
        xhi = min(jb[2*i+1][0][0] for i in range(3))
        # Permit left/right naming independent of X direction.
        if xlo >= xhi:
            xlo = max(jb[2*i+1][0][1] for i in range(3))
            xhi = min(jb[2*i][0][0] for i in range(3))
        zlo = bounds(floor)[2][1] + .05
        zhi = min(bounds(t)[2][0] for t in lintels) - .05
        frame_y = [sum(bounds(t)[1])/2 for t in lintels]
        front, back = frame_y[0], frame_y[2]
        direction = 1 if back > front else -1
        start = front - direction*.05
        end = back + direction*.05
        rearb = bounds(rocks[3])[1]
        rear_near = rearb[0] if direction > 0 else rearb[1]
        dist = (rear_near-start)*direction + .1
        geometry = [t for n,ts in mapped.items() if n != 'rock_rear' for t in ts]
        clear = rear = 0
        if xhi > xlo and zhi > zlo and dist > 0 and (rear_near-end)*direction >= 0:
            for u in GRID:
                for v in GRID:
                    x = xlo+u*(xhi-xlo); z = zlo+v*(zhi-zlo)
                    clear += not bool(hits(geometry, (x,start,z), (0,direction,0), abs(end-start)))
                    rear += bool(hits(rocks[3], (x,start,z), (0,direction,0), dist))
        checks.append({'check':'gallery_aperture', 'pass':clear == 9, 'clear_samples':clear, 'samples':9,
                       'interval_y_m':[start,end], 'interior_xz_m':[[xlo,xhi],[zlo,zhi]]})
        checks.append({'check':'rear_closed', 'pass':rear == 9, 'hit_samples':rear, 'samples':9})
        # At each of three depths, sample from centre outward/up toward each
        # surround; finite rays prove material exists at each sampled station.
        for label, rock, vec in [('left',rocks[0],(-1,0,0)),('right',rocks[1],(1,0,0)),('ceiling',rocks[2],(0,0,1))]:
            rb = bounds(rock); count = 0
            for u in GRID:
                y = front + u*(back-front)
                x = (xlo+xhi)/2; z = (zlo+zhi)/2
                # Named sides may be swapped; aim at actual rock centre.
                if label != 'ceiling': vec = (1 if sum(rb[0])/2 > x else -1,0,0)
                count += bool(hits(rock,(x,y,z),vec, max(rb[0][1]-rb[0][0],rb[2][1]-rb[2][0], xhi-xlo,zhi-zlo)*4+1))
            checks.append({'check':'surround_'+label, 'pass':count == 3, 'hit_samples':count, 'samples':3})
    return {'pass': bool(checks) and all(c['pass'] for c in checks), 'checks':checks,
            'limitations':'Finite samples, 0.10m joint tolerance, X-across/Y-depth/Z-up assumed. Closure/winding does not prove outward normals or physical integrity. Braces expected at frame 0. No Godot or visual validation.'}


def main():
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args) not in (1,2): raise SystemExit('Usage: geometry.py -- INPUT.glb [REPORT.json]')
    import bpy
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(args[0]))
    graph = bpy.context.evaluated_depsgraph_get(); meshes = {}
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH': continue
        obj = ob.evaluated_get(graph); mesh = obj.to_mesh()
        try:
            mesh.calc_loop_triangles(); matrix = obj.matrix_world
            tris = [tuple(tuple(matrix @ mesh.vertices[i].co) for i in t.vertices) for t in mesh.loop_triangles]
            if not all(math.isfinite(x) for t in tris for p in t for x in p): raise ValueError('non-finite '+ob.name)
            meshes[ob.name] = tris
        finally: obj.to_mesh_clear()
    report = audit(meshes)
    with open(args[0], 'rb') as f: report['input_sha256'] = hashlib.sha256(f.read()).hexdigest()
    report['input'] = os.path.abspath(args[0]); report['mesh_labels'] = sorted(meshes)
    text = json.dumps(report, indent=2, allow_nan=False); print(text)
    if len(args) == 2:
        with open(args[1], 'w', encoding='utf-8') as f: f.write(text+'\n')
    if not report['pass']: raise SystemExit(1)


if __name__ == '__main__': main()
