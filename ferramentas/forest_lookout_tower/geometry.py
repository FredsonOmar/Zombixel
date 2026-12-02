"""Sampled geometry audit of the exported GLB, in Blender's Z-up coordinates.

Run: mixar.exe -b --python-exit-code 1 --python geometry.py -- INPUT.glb [REPORT.json]
Imports only INPUT; never saves or changes it. JSON report is optional. Exit 0 on
pass, nonzero on failure. Tolerances are metres; this is not a physics proof.
"""
import hashlib
import json
import math
import os
import sys

CONTACT_TOL = 0.10
APERTURE_DEPTH = 0.25
GRID = (0.15, 0.325, 0.5, 0.675, 0.85)
WINDOW_GRID = (0.2, 0.5, 0.8)


def bounds(tris):
    points = [p for tri in tris for p in tri]
    if not points:
        raise ValueError('empty triangle mesh')
    return tuple((min(p[i] for p in points), max(p[i] for p in points)) for i in range(3))


def ray_triangle(origin, direction, tri):
    # Moller-Trumbore; double sided, finite ray distance is filtered by caller.
    def sub(a, b): return tuple(x-y for x, y in zip(a, b))
    def cross(a, b): return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
    def dot(a, b): return sum(x*y for x, y in zip(a, b))
    a, b, c = tri
    e1, e2 = sub(b, a), sub(c, a)
    h = cross(direction, e2)
    det = dot(e1, h)
    if abs(det) < 1e-10: return None
    f = 1.0 / det
    s = sub(origin, a)
    u = f * dot(s, h)
    if u < -1e-9 or u > 1+1e-9: return None
    q = cross(s, e1)
    v = f * dot(direction, q)
    if v < -1e-9 or u+v > 1+1e-9: return None
    t = f * dot(e2, q)
    return t if t >= -1e-9 else None


def hits(tris, origin, direction, max_distance):
    return sorted(t for tri in tris if (t := ray_triangle(origin, direction, tri)) is not None and t <= max_distance + 1e-9)


def contact(lower, upper, tolerance=CONTACT_TOL):
    """Compare actual top/bottom triangle hits over overlapping XY footprints."""
    a, b = bounds(lower), bounds(upper)
    lo = [max(a[i][0], b[i][0]) for i in (0, 1)]
    hi = [min(a[i][1], b[i][1]) for i in (0, 1)]
    if any(hi[i]-lo[i] <= 1e-6 for i in (0, 1)):
        return {'pass': False, 'reason': 'no XY overlap', 'contact_samples': 0, 'samples': 25}
    z0 = min(a[2][0], b[2][0])-1
    distance = max(a[2][1], b[2][1])-z0+1
    gaps = []
    valid = 0
    for u in GRID:
        for v in GRID:
            xy = (lo[0]+u*(hi[0]-lo[0]), lo[1]+v*(hi[1]-lo[1]))
            ha = hits(lower, (*xy, z0), (0, 0, 1), distance)
            hb = hits(upper, (*xy, z0), (0, 0, 1), distance)
            if ha and hb:
                valid += 1
                gaps.append(min(hb)-max(ha))
    accepted = sum(-tolerance <= g <= tolerance for g in gaps)
    return {'pass': accepted >= 3, 'contact_samples': accepted, 'samples': 25,
            'both_hit_samples': valid, 'gap_range_m': [min(gaps), max(gaps)] if gaps else None,
            'tolerance_m': tolerance}


def aperture(opening, walls, depth=APERTURE_DEPTH):
    """3x3 finite rays through interior bounding rectangle and nearby wall triangles.

    Thin horizontal axis determines normal. Opening surface itself is not tested;
    only samples actually hitting opening triangles are eligible.
    """
    b = bounds(opening)
    normal = min((0, 1), key=lambda i: b[i][1]-b[i][0])
    across = 1-normal
    center = (b[normal][0]+b[normal][1])/2
    half = (b[normal][1]-b[normal][0])/2+depth
    eligible = blocked = 0
    for u in WINDOW_GRID:
        for v in WINDOW_GRID:
            p = [0.0, 0.0, 0.0]
            p[normal] = center-half
            p[across] = b[across][0]+u*(b[across][1]-b[across][0])
            p[2] = b[2][0]+v*(b[2][1]-b[2][0])
            d = [0, 0, 0]; d[normal] = 1
            if hits(opening, p, d, 2*half):
                eligible += 1
                if hits(walls, p, d, 2*half): blocked += 1
    return {'pass': eligible >= 5 and blocked == 0, 'eligible_samples': eligible,
            'blocked_samples': blocked, 'samples': 9, 'normal_axis': 'XY'[normal],
            'wall_search_half_depth_m': half}


def audit(meshes):
    checks = []
    def require(label):
        if label not in meshes or not meshes[label]:
            checks.append({'check': 'required_label', 'label': label, 'pass': False})
            return False
        return True
    def pair(lower, upper):
        if require(lower) and require(upper):
            checks.append({'check': 'contact', 'lower': lower, 'upper': upper, **contact(meshes[lower], meshes[upper])})
    for i in range(4):
        pair('Footing_%d' % i, 'Leg_%d' % i)
        pair('Leg_%d' % i, 'Deck')
    for i in range(16):
        for side in ('L', 'R'):
            pair('StairStringer_'+side, 'Tread_%02d' % i)
    walls = [t for name, tris in meshes.items() if name.startswith('CabinWall_') for t in tris]
    openings = sorted(name for name in meshes if name.startswith('Glass_'))
    if not walls: checks.append({'check': 'required_prefix', 'label': 'CabinWall_*', 'pass': False})
    if not openings: checks.append({'check': 'required_prefix', 'label': 'Glass_*', 'pass': False})
    if require('Door'): openings.append('Door')
    if walls:
        for name in openings:
            if require(name): checks.append({'check': 'aperture', 'label': name, **aperture(meshes[name], walls)})
    # Supplemental checks on actual imported triangles: slab/post, roof/wall,
    # stair/deck connection, ground footprint, and clear arrival corridor.
    walls_by_name = {n:t for n,t in meshes.items() if n.startswith('CabinWall_')}
    lowwalls = [t for n,ts in walls_by_name.items() if bounds(ts)[2][0] < 3.001 for t in ts]
    highwalls = [t for n,ts in walls_by_name.items() if bounds(ts)[2][1] > 5.049 for t in ts]
    def combined_contact(label, lower, upper):
        checks.append({'check':label, **contact(lower,upper)} if lower and upper else {'check':label,'pass':False,'reason':'missing geometry'})
    if require('Deck') and require('Roof_Solid'):
        for n,ts in walls_by_name.items():
            if bounds(ts)[2][0] < 3.001: combined_contact('deck_cabin_'+n,meshes['Deck'],ts)
            if bounds(ts)[2][1] > 5.049: combined_contact('cabin_roof_'+n,ts,meshes['Roof_Solid'])
    treads=[t for n,ts in meshes.items() if n.startswith('Tread_') for t in ts]
    for n,ts in sorted(meshes.items()):
        if n.startswith('DeckPost_'): combined_contact('deck_post_'+n,meshes['Deck'],ts)
        if n.startswith('StairPost_'): combined_contact('tread_post_'+n,treads,ts)
    def permute(ts): return [tuple((p[0],p[2],p[1]) for p in tri) for tri in ts]
    if require('Tread_15') and require('Deck'):
        combined_contact('stair_deck_horizontal',permute(meshes['Tread_15']),permute(meshes['Deck']))
        for side in ('L','R'):
            if require('StairStringer_'+side): combined_contact('stringer_deck_'+side,permute(meshes['StairStringer_'+side]),permute(meshes['Deck']))
    for i in range(15):
        a='Tread_%02d'%i; b='Tread_%02d'%(i+1)
        if require(a) and require(b):
            ba,bb=bounds(meshes[a]),bounds(meshes[b]); overlap=ba[1][1]-bb[1][0]
            checks.append({'check':'tread_nonoverlap_%02d'%i,'pass':overlap<1e-5 and bb[2][1]>ba[2][1],'overlap_y_m':overlap})
    for side in ('L','R'):
        n='StairStringer_'+side
        if require(n):
            b=bounds(meshes[n]); x=(b[0][0]+b[0][1])/2; y=b[1][0]+.1
            h=hits(meshes[n],(x,y,-.01),(0,0,1),.03)
            checks.append({'check':'ground_stringer_'+side,'pass':bool(h),'hits':len(h),'sample':[x,y,-.01]})
    guards=[t for n,ts in meshes.items() if n.startswith(('Guardrail_','DeckPost_')) for t in ts]
    blocked=0
    for x in (-.35,0,.35):
        for z in (3.2,3.5,3.8):
            blocked += bool(hits(guards,(x,-1.9,z),(0,1,0),.45))
    checks.append({'check':'arrival_clearance','pass':bool(guards) and blocked==0,'blocked_samples':blocked,'samples':9})
    return {'pass': all(c['pass'] for c in checks), 'checks': checks,
            'coverage': '5x5 overlap XY rays per support pair, >=3 gaps within +/-0.10m; 3x3 aperture interior rays, >=5 hit opening and none hit CabinWall_* within opening thickness plus 0.25m each side. Finite samples only.',
            'limitations': 'Not continuous contact, collision, structural safety, watertightness, roof, guardrails, posts or full access/path clearance. Aperture axis inferred from thinnest horizontal opening dimension. Tread/stringer checks assume vertically supported treads. Names must be exact.'}


def main():
    if '--' not in sys.argv or len(sys.argv[sys.argv.index('--')+1:]) not in (1, 2):
        raise SystemExit('Usage: mixar -b --python geometry.py -- INPUT.glb [REPORT.json]')
    args = sys.argv[sys.argv.index('--')+1:]
    import bpy
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(args[0]))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    meshes = {}
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH': continue
        evaluated = ob.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            matrix = evaluated.matrix_world
            tris = [tuple(tuple(matrix @ mesh.vertices[index].co) for index in tri.vertices) for tri in mesh.loop_triangles]
            if not all(math.isfinite(c) for tri in tris for p in tri for c in p):
                raise ValueError('non-finite coordinates: '+ob.name)
            meshes[ob.name] = tris
        finally:
            evaluated.to_mesh_clear()
    result = audit(meshes)
    with open(args[0], 'rb') as stream: result['input_sha256'] = hashlib.sha256(stream.read()).hexdigest()
    result['input'] = os.path.abspath(args[0]); result['mesh_labels'] = sorted(meshes)
    text = json.dumps(result, indent=2, allow_nan=False)
    print(text)
    if len(args) == 2:
        with open(args[1], 'w', encoding='utf-8') as stream: stream.write(text+'\n')
    if not result['pass']: raise SystemExit(1)


if __name__ == '__main__': main()
