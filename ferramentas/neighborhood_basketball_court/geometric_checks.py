"""Independent read-only triangle checks on the complete imported court GLB.
Run: mixar --background --python-exit-code 1 --python geometric_checks.py
Writes only geometric-report.json. Never modifies or exports the model.
"""
from pathlib import Path
import hashlib, json, math, os, traceback
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/neighborhood_basketball_court/quadra_basquete.glb'
OUT = ROOT / 'output/neighborhood-basketball-court/geometric-report.json'
# Explicit opt-in to a particular staging artifact, with separately labelled evidence.
if os.environ.get('COURT_GEOMETRIC_STAGING') == 'run4':
    MODEL = ROOT / 'output/neighborhood-basketball-court/run4/court-corrected.glb'
    OUT = ROOT / 'output/neighborhood-basketball-court/geometric-staging-report.json'
report = {'model': str(MODEL), 'passed': False, 'checks': [],
          'scope': 'Imported evaluated world-space triangles, Mixar Z-up metres; finite samples and two specified opening volumes only. No physics, structural, collision, renderer or gameplay certification.'}

def check(label, ok, **data):
    report['checks'].append(dict(label=label, passed=bool(ok), **data))

def main():
    if not MODEL.is_file():
        raise FileNotFoundError(str(MODEL))
    digest = hashlib.sha256(MODEL.read_bytes()).hexdigest()
    report['model_sha256'] = digest
    report['script_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    bpy.context.view_layer.update()
    dep = bpy.context.evaluated_depsgraph_get()
    objects = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        ev = o.evaluated_get(dep)
        mesh = ev.to_mesh()
        verts = [o.matrix_world @ v.co for v in mesh.vertices]
        polys = [list(p.vertices) for p in mesh.polygons]
        if verts and polys:
            lo = Vector([min(v[i] for v in verts) for i in range(3)])
            hi = Vector([max(v[i] for v in verts) for i in range(3)])
            objects.append({'name': o.name, 'vertices': verts, 'tree': BVHTree.FromPolygons(verts, polys), 'lo': lo, 'hi': hi, 'polygons': len(polys)})
        ev.to_mesh_clear()
    report['imported_meshes'] = len(objects)
    report['imported_polygons'] = sum(o['polygons'] for o in objects)
    report['inventory'] = [{'name': o['name'], 'min': list(o['lo']), 'max': list(o['hi'])} for o in objects]
    check('complete scene imported', bool(objects), mesh_count=len(objects))
    def named(prefix):
        return [o for o in objects if o['name'].lower().startswith(prefix.lower())]
    def one(name):
        found = [o for o in objects if o['name'] == name]
        check('required object '+name, len(found) == 1, count=len(found))
        return found[0] if len(found) == 1 else None
    def ray(origin, direction, length, targets):
        hits = []
        for o in targets:
            p, n, idx, d = o['tree'].ray_cast(Vector(origin), Vector(direction), length)
            if p is not None:
                hits.append({'object': o['name'], 'distance': float(d), 'point': list(p)})
        return sorted(hits, key=lambda x: x['distance'])
    def surface_contact(a, b, label, tolerance=.016):
        if not a or not b:
            check(label, False, error='required object missing')
            return
        candidates = []
        for src, dst in ((a,b),(b,a)):
            for v in src['vertices']:
                p, n, idx, d = dst['tree'].find_nearest(v)
                if p is not None: candidates.append((float(d), list(v), list(p)))
        best = min(candidates, default=(float('inf'), None, None), key=lambda v:v[0])
        overlaps = a['tree'].overlap(b['tree'])
        check(label, bool(overlaps) or best[0] <= tolerance, triangle_intersections=len(overlaps), sampled_vertex_to_triangle_distance_m=best[0], tolerance_m=tolerance, source_point=best[1], target_point=best[2])
    slab = one('Court slab')
    posts = named('Fence post ')
    check('all 14 fence posts present', len(posts)==14, count=len(posts))
    for post in posts:
        # Rays start above contact, hit ONLY the independent support surface.
        lo, hi = post['lo'], post['hi']
        x,y=(lo.x+hi.x)/2,(lo.y+hi.y)/2
        hits=ray((x,y,lo.z+.02),(0,0,-1),.05,[slab] if slab else [])
        gap=hits[0]['distance']-.02 if hits else None
        check('grounded '+post['name'], gap is not None and abs(gap)<=.006, origin=[x,y,lo.z+.02], support_hits=hits, gap_m=gap, tolerance_m=.006)
    for side in ('-1','1'):
        foundation=one('Hoop foundation '+side); upright=one('Hoop upright '+side)
        arm=one('Hoop cantilever '+side); diag=one('Hoop diagonal '+side)
        board=one('Backboard '+side); rim=one('Open rim '+side); bracket=one('Rim bracket '+side)
        if foundation:
            lo,hi=foundation['lo'],foundation['hi']
            for fx in (.25,.5,.75):
                for fy in (.25,.5,.75):
                    x=lo.x+(hi.x-lo.x)*fx; y=lo.y+(hi.y-lo.y)*fy
                    hits=ray((x,y,lo.z+.02),(0,0,-1),.05,[slab] if slab else [])
                    gap=hits[0]['distance']-.02 if hits else None
                    check('foundation slab '+side, gap is not None and abs(gap)<=.006, sample=[fx,fy], support_hits=hits, gap_m=gap, tolerance_m=.006)
        if upright and foundation:
            lo,hi=upright['lo'],upright['hi']; x=(lo.x+hi.x)/2; y=(lo.y+hi.y)/2
            hits=ray((x,y,lo.z+.02),(0,0,-1),.05,[foundation]); gap=hits[0]['distance']-.02 if hits else None
            check('upright grounded '+side, gap is not None and abs(gap)<=.006, support_hits=hits, gap_m=gap, tolerance_m=.006)
        for a,b,label in ((upright,arm,'upright to cantilever'),(upright,diag,'upright to diagonal'),(arm,board,'cantilever to backboard'),(diag,board,'diagonal to backboard'),(board,bracket,'board to rim bracket'),(bracket,rim,'bracket to rim')):
            surface_contact(a,b,label+' '+side)
        if rim:
            lo,hi=rim['lo'],rim['hi']; cx=(lo.x+hi.x)/2; cy=(lo.y+hi.y)/2; z=(lo.z+hi.z)/2
            radius=((hi.x-lo.x)+(hi.y-lo.y))/4
            check('rim dimensions '+side, .15 < radius < .4 and hi.z-lo.z < .15, center=[cx,cy,z], measured_outer_radius_m=radius)
            # Center and 8 inner offsets against every imported mesh, not just the rim.
            samples=[(0,0)]+[(.45*radius*math.cos(i*math.pi/4),.45*radius*math.sin(i*math.pi/4)) for i in range(8)]
            for dx,dy in samples:
                hits=ray((cx+dx,cy+dy,z+.12),(0,0,-1),.24,objects)
                check('rim void complete scene '+side, not hits, offset=[dx,dy], hits=hits, ray_interval_m=[z-.12,z+.12])
            # Midline of torus tube from inner/outer dimensions: tube is .018 m by design.
            r=radius-.018
            for i in range(8):
                angle=i*math.pi/4; origin=(cx+r*math.cos(angle),cy+r*math.sin(angle),z+.12)
                hits=ray(origin,(0,0,-1),.24,objects)
                check('positive rim ray '+side, any(h['object']==rim['name'] for h in hits), origin=list(origin), hits=hits)
            # Inject a triangle disk ONLY into the in-memory observer; no geometry is written.
            verts=[Vector((cx,cy,z))]+[Vector((cx+radius*.8*math.cos(i*math.pi/8),cy+radius*.8*math.sin(i*math.pi/8),z)) for i in range(16)]
            cap={'name':'SYNTHETIC_CAP_NOT_IN_MODEL','tree':BVHTree.FromPolygons(verts,[(0,1+i,1+(i+1)%16) for i in range(16)])}
            hits=ray((cx,cy,z+.12),(0,0,-1),.24,objects+[cap])
            check('synthetic cap RED '+side, any(h['object']==cap['name'] for h in hits), observed_void_pass=not bool(hits), hits=hits)
    # Two 1.2m wide by 2m tall openings straddling the two long edges, complete scene.
    def box_obstacles(lo, hi):
        v=[Vector((x,y,z)) for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])]
        faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        box=BVHTree.FromPolygons(v,faces)
        return [o['name'] for o in objects if box.overlap(o['tree']) or any(all(lo[i]<p[i]<hi[i] for i in range(3)) for p in o['vertices'])]
    for sign in (-1,1):
        lo=[-.6,sign*8-.4,.05]; hi=[.6,sign*8+.4,2.05]
        obstacles=box_obstacles(lo,hi)
        check('side access clear '+str(sign), not obstacles, min=lo, max=hi, obstacles=obstacles)
    check('model unchanged during audit', hashlib.sha256(MODEL.read_bytes()).hexdigest()==digest)
    report['passed']=all(c['passed'] for c in report['checks'])

try:
    main()
except Exception:
    report['error'] = traceback.format_exc()
finally:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf8')
    print('GEOMETRIC_REPORT', str(OUT), 'PASS', report['passed'], 'CHECKS', len(report['checks']), 'FAILED', sum(not c['passed'] for c in report['checks']), flush=True)
if not report['passed']:
    raise SystemExit(1)
