"""Wheel-only triangle audit in Mixar, Z-up metres.

API: audit(meshes, tolerance=0.005), where meshes maps names to world-space
triangle triples. CLI: mixar -b --python wheel_checks.py -- INPUT.glb [--self-test]
Output is JSON; nonzero exit means audit or requested controls failed.
"""
import json
import math
import os
import re
import sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_point_tri

TOL = .005


def tree(tris):
    points = [Vector(p) for t in tris for p in t]
    return BVHTree.FromPolygons(points, [(i, i+1, i+2) for i in range(0, len(points), 3)], all_triangles=True)


def segment_distance(p, q, r, s):
    # Closest points on two finite line segments (including parallel cases).
    u, v, w = q-p, s-r, p-r
    a, b, c, d, e = u.dot(u), u.dot(v), v.dot(v), u.dot(w), v.dot(w)
    D = a*c-b*b
    if a < 1e-20 and c < 1e-20: return (p-r).length
    if a < 1e-20: return (p-(r+v*max(0., min(1., e/c)))).length
    if c < 1e-20: return ((p+u*max(0., min(1., -d/a)))-r).length
    sn, sd, tn, td = (0., 1., e, c) if D < 1e-20 else (b*e-c*d, D, a*e-b*d, D)
    if sn < 0: sn, tn, td = 0., e, c
    elif sn > sd: sn, tn, td = sd, e+b, c
    if tn < 0:
        tn = 0.; sn, sd = max(0., min(a, -d)), a
    elif tn > td:
        tn = td; sn, sd = max(0., min(a, b-d)), a
    return (w + u*(sn/sd) - v*(tn/td)).length


def contact(a, b, tolerance=TOL):
    """Surface intersection or separation <= tolerance, using actual triangles.

    BVH overlap plus vertex-to-surface and edge-to-edge distances; containment
    without surface contact is intentionally not accepted.
    """
    if not a or not b: return False
    ta, tb = tree(a), tree(b)
    if ta.overlap(tb): return True
    for tris, other in ((a, tb), (b, ta)):
        for tri in tris:
            for p in tri:
                hit = other.find_nearest(Vector(p), tolerance)
                if hit[0] is not None and hit[3] <= tolerance: return True
    # Edge-edge closest approach catches interior edge proximity missed by vertices.
    av = [[Vector(p) for p in t] for t in a]
    bv = [[Vector(p) for p in t] for t in b]
    for x in av:
        for y in bv:
            if any(max(p[k] for p in x)+tolerance < min(p[k] for p in y) or
                   max(p[k] for p in y)+tolerance < min(p[k] for p in x) for k in range(3)):
                continue
            for i in range(3):
                for j in range(3):
                    if segment_distance(x[i], x[(i+1)%3], y[j], y[(j+1)%3]) <= tolerance:
                        return True
    return False


def audit(meshes, tolerance=TOL):
    if not math.isfinite(tolerance) or tolerance < 0: raise ValueError('invalid tolerance')
    mapped, checks = {}, []
    def add(kind, ok, **details): checks.append(dict(check=kind, **details, **{'pass': bool(ok)}))
    for name, tris in meshes.items():
        key = re.sub(r'\.\d{3}$', '', name.lower())
        if key != 'axle' and not key.startswith('wheel_'):
            continue
        if key in mapped:
            add('duplicate_label', False, label=key)
        else: mapped[key] = tris
    def valid(ts):
        return bool(ts) and all(len(t)==3 and all(len(p)==3 and all(math.isfinite(float(v)) for v in p) for p in t) for t in ts)
    for name, tris in mapped.items():
        if name == 'axle' or name.startswith('wheel_'):
            if not valid(tris): add('invalid_mesh', False, label=name)
    mapped = {k:v for k,v in mapped.items() if valid(v)}
    def group(part, side=None):
        pat = r'wheel_' + part + '_' + ((side+'_') if side else '') + r'(\d+)$'
        return {int(m.group(1)):n for n in mapped if (m := re.fullmatch(pat,n))}
    rims = {s:group('rim',s) for s in ('left','right')}
    spokes = {s:group('spoke',s) for s in ('left','right')}
    blades = group('blade')
    axle = mapped.get('axle')
    add('required_axle', bool(axle))
    for side in ('left','right'):
        for label, g in [('rim',rims[side]),('spoke',spokes[side])]:
            expected = 12 if label == 'rim' else 8
            add('component_indices', set(g)==set(range(expected)), part=label, side=side, indices=sorted(g), expected=expected)
    add('component_indices', set(blades)==set(range(12)), part='blade', indices=sorted(blades), expected=12)
    add('rim_blade_correspondence', set(rims['left'])==set(rims['right'])==set(blades) and len(blades)>=3)
    def pair(kind, a, b, **kw):
        add(kind, bool(a and b) and contact(mapped[a], mapped[b], tolerance), parts=[a,b], **kw)
    for side in ('left','right'):
        rr = rims[side]
        for i, name in sorted(rr.items()):
            pair('adjacent_rims', name, rr.get((i+1)%len(rr)), side=side)
        for i, name in sorted(spokes[side].items()):
            pair('spoke_hub', name, 'axle' if axle else None, side=side)
            matches = [r for r in rr.values() if contact(mapped[name], mapped[r], tolerance)]
            add('spoke_rim', bool(matches), side=side, spoke=name, contacting_rims=matches)
        for i, name in sorted(blades.items()):
            if rr:
                for ri in ((i-1)%len(rr), i):
                    pair('blade_rim', name, rr.get(ri), side=side, rim_index=ri)
            else: add('blade_rim', False, side=side, parts=[name,None])
    # Probe each angular gap on both spoke layouts, through every wheel component
    # and axle over the full X extent. A finite sample cannot prove an open sector.
    wheel = [t for n, ts in mapped.items() if n=='axle' or n.startswith('wheel_') for t in ts]
    if axle and wheel and rims['left'] and rims['right']:
        ap = [p for t in axle for p in t]
        cy, cz = [(min(p[k] for p in ap)+max(p[k] for p in ap))/2 for k in (1,2)]
        rp = [p for side in rims.values() for n in side.values() for t in mapped[n] for p in t]
        radius = max(math.hypot(p[1]-cy,p[2]-cz) for p in rp)
        xs = [p[0] for n,ts in mapped.items() if n.startswith('wheel_') for t in ts for p in t]; start = min(xs)-tolerance-.01; length=max(xs)-start+tolerance+.01
        assembly = [t for ts in meshes.values() for t in ts]
        bvh = tree(assembly)
        for side in ('left','right'):
            angles=[]
            for n in spokes[side].values():
                pts=[p for t in mapped[n] for p in t]
                y=sum(p[1] for p in pts)/len(pts)-cy; z=sum(p[2] for p in pts)/len(pts)-cz
                angles.append(math.atan2(z,y)%(2*math.pi))
            angles.sort()
            for i, a in enumerate(angles):
                gap=(angles[(i+1)%len(angles)]-a)%(2*math.pi)
                samples=[]
                for frac in (.4,.5,.6):
                    angle=a+gap*frac
                    for r in (.35,.55,.75):
                        p=Vector((start,cy+radius*r*math.cos(angle),cz+radius*r*math.sin(angle)))
                        hit=bvh.ray_cast(p,Vector((1,0,0)),length)
                        samples.append(hit[0] is None)
                surrounding=[]
                for boundary in (a, a+gap):
                    p=Vector((start,cy+radius*.55*math.cos(boundary),cz+radius*.55*math.sin(boundary)))
                    surrounding.append(bvh.ray_cast(p,Vector((1,0,0)),length)[0] is not None)
                add('open_sector', gap>1e-6 and all(samples) and all(surrounding), side=side, sector=i, open_samples=sum(samples), samples=len(samples), surrounding_hits=surrounding, gap_radians=gap)
    else: add('open_sector_prerequisites', False)
    return {'pass':bool(checks) and all(c['pass'] for c in checks), 'tolerance':tolerance, 'checks':checks,
            'limitations':'Surface contact only; no solid containment test. Sector openness is nine finite axial triangle rays per spoke gap, clipped to wheel axial extent, against every scene mesh; not continuous proof. Assumes X axle, Z-up and sequential rim/blade indices. Cosmetic intersections are allowed. Not structural, collision, render or animation validation.'}


def load(path):
    import bpy
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    graph=bpy.context.evaluated_depsgraph_get(); meshes={}
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH': continue
        obj=ob.evaluated_get(graph); mesh=obj.to_mesh()
        try:
            mesh.calc_loop_triangles()
            meshes[ob.name]=[tuple(tuple(obj.matrix_world @ mesh.vertices[i].co) for i in t.vertices) for t in mesh.loop_triangles]
        finally: obj.to_mesh_clear()
    return meshes


def self_test(meshes):
    """Mutation controls on the imported world-space geometry; no files modified."""
    baseline=audit(meshes)
    controls={}
    def mutation(label, update, expected):
        m=dict(meshes); update(m); result=audit(m)
        failed=[c['check'] for c in result['checks'] if not c['pass']]
        controls[label]={'pass': not result['pass'] and expected in failed, 'failed_checks':sorted(set(failed))}
    def remove(m): m.pop(next(n for n in m if n.lower()=='wheel_spoke_left_0'))
    def move(m):
        n=next(n for n in m if n.lower()=='wheel_blade_0')
        m[n]=[tuple((p[0],p[1]+2,p[2]) for p in t) for t in m[n]]
    def missing_rim(m): m.pop(next(n for n in m if n.lower()=='wheel_rim_right_0'))
    def shifted(part, dy):
        def edit(m):
            n=next(n for n in m if n.lower()==part)
            m[n]=[tuple((p[0],p[1]+dy,p[2]) for p in t) for t in m[n]]
        return edit
    def blocker(m):
        # Plane spans the wheel disk in YZ and lies inside the wheel's X extent.
        pts=[p for n,ts in m.items() if n.lower()=='axle' for t in ts for p in t]
        x=(min(p[0] for p in pts)+max(p[0] for p in pts))/2
        y=(min(p[1] for p in pts)+max(p[1] for p in pts))/2
        z=(min(p[2] for p in pts)+max(p[2] for p in pts))/2
        a=(x,y-2,z-2); b=(x,y+2,z-2); c=(x,y+2,z+2); d=(x,y-2,z+2)
        m['unrelated_filled_cap']=[(a,b,c),(a,c,d)]
    mutation('missing_spoke',remove,'component_indices')
    mutation('displaced_blade',move,'blade_rim')
    mutation('missing_rim',missing_rim,'component_indices')
    mutation('detached_spoke',shifted('wheel_spoke_left_0',2),'spoke_hub')
    mutation('detached_rim',shifted('wheel_rim_right_0',2),'adjacent_rims')
    mutation('blocked_sectors',blocker,'open_sector')
    return {'baseline_pass':baseline['pass'], 'controls':controls, 'pass':baseline['pass'] and all(c['pass'] for c in controls.values())}


def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if not args or len(args)>2 or (len(args)==2 and args[1]!='--self-test'):
        raise SystemExit('Usage: wheel_checks.py -- INPUT.glb [--self-test]')
    meshes=load(args[0]); result=audit(meshes)
    if len(args)==2: result['self_test']=self_test(meshes)
    print('WHEEL_AUDIT_JSON '+json.dumps(result,allow_nan=False))
    if not result['pass'] or (len(args)==2 and not result['self_test']['pass']): raise SystemExit(1)


if __name__=='__main__': main()
