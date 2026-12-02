"""Measure targeted supports and genuine openings in reimported support GLBs.
Run in Mixar; named-part measurements are not a universal collision test.
"""
from pathlib import Path
import hashlib,json
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/structure-completion-batch/support'
ASSETS=ROOT/'assets/environment_3d/structure_completion_batch/support'
checks=[]


def load(name):
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    p=ASSETS/(name+'.glb');bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
    return [o for o in bpy.context.scene.objects if o.type=='MESH'],hashlib.sha256(p.read_bytes()).hexdigest()


def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
def select(objects,prefix):return [o for o in objects if o.name.startswith(prefix)]
def bvh(objects):
    points=[];faces=[]
    for o in objects:
        start=len(points);points.extend(verts(o));faces.extend(tuple(start+i for i in f.vertices) for f in o.data.polygons)
    assert points and faces
    return BVHTree.FromPolygons(points,faces)

def record(name,sha,label,passed,**values):
    checks.append(dict(asset=name,sha256=sha,check=label,passed=bool(passed),**values))


name='staff_bench_intact';objects,sha=load(name)
rail=select(objects,'Long stretcher');supports=select(objects,'Foot cross support')
tree=bvh(supports)
for i,o in enumerate(rail):
    # Cross-brace endpoints must meet the transverse supports, not float above them.
    points=verts(o);ends=[p for p in points if abs(p.x)>.575]
    distances=[tree.find_nearest(p)[3] for p in ends]
    record(name,sha,'longitudinal brace touches cross supports',min(distances)<.001,minimum_surface_distance_m=min(distances))

name='cleaning_cabinet_open';objects,sha=load(name)
bucket=select(objects,'Open bucket');assert len(bucket)==1
bottom=min(p.z for p in verts(bucket[0]));record(name,sha,'bucket rests on 25mm cabinet base',abs(bottom-.025)<.001,bottom_z_m=bottom)
strands=select(objects,'Mop strands');assert len(strands)==9
bottom=min(p.z for o in strands for p in verts(o));record(name,sha,'mop reaches cabinet base',abs(bottom-.025)<.008,bottom_z_m=bottom,tolerance_m=.008)
tree=bvh(bucket);hit=tree.ray_cast(Vector((-.20,-.015,.5)),Vector((0,0,-1)),.6)
record(name,sha,'bucket mouth open; center ray reaches inner floor',hit[0] is not None and .035<hit[0].z<.055,center_hit_z_m=hit[0].z if hit[0] is not None else None)

name='medical_loot_container_open_empty';objects,sha=load(name);tree=bvh(objects)
for x in (-.2,0,.2):
    hit=tree.ray_cast(Vector((x,0,1)),Vector((0,0,-1)),1.1)
    record(name,sha,'empty mouth downward ray x='+str(x),hit[0] is not None and .06<hit[0].z<.08,hit_z_m=hit[0].z if hit[0] is not None else None)

name='staff_locker_closed';objects,sha=load(name);doors=[o for o in objects if o.name.startswith(('Locker door stile','Locker door vent rail','Locker door upper rail'))];tree=bvh(doors)
for x in (-.225,.225):
    for z in (.25,.30,.35,1.47,1.52,1.57):
        hit=tree.ray_cast(Vector((x,-.4,z)),Vector((0,1,0)),.2)
        record(name,sha,'vent aperture '+str((x,z)),hit[0] is None)

name='patient_transport_stretcher_intact';objects,sha=load(name);tires=select(objects,'Wheel tire');record(name,sha,'four tire contacts at floor',len(tires)==4 and all(abs(min(p.z for p in verts(o)))<.001 for o in tires),contacts_z_m=[min(p.z for p in verts(o)) for o in tires])

for suffix in ('a','b','c'):
    name='hospital_supply_stack_stack_'+suffix;objects,sha=load(name);cartons=select(objects,'Carton');tree=bvh(cartons)
    elevated=[]
    for o in cartons:
        ps=verts(o);lo=min(p.z for p in ps)
        if lo<.01:continue
        left,right=min(p.x for p in ps),max(p.x for p in ps)
        front,rear=min(p.y for p in ps),max(p.y for p in ps)
        below=[other for other in cartons if other!=o];tree=bvh(below);gaps=[]
        # Sample across the footprint: a seam at its center is not lack of support.
        # Begin above the contact plane, not inside a touching lower carton.
        for u in (.2,.5,.8):
            for v in (.2,.5,.8):
                hit=tree.ray_cast(Vector((left+(right-left)*u,front+(rear-front)*v,lo+.01)),Vector((0,0,-1)),2)
                gaps.append(lo-hit[0].z if hit[0] is not None else None)
        elevated.append({'supported_samples':sum(g is not None and abs(g)<.002 for g in gaps),'gaps_m':gaps})
    record(name,sha,'elevated cartons have sampled footprint support',bool(elevated) and all(r['supported_samples']>=6 for r in elevated),footprint_samples=elevated,minimum_supported_of_nine=6)

report={'passed':all(r['passed'] for r in checks),'checks':checks,'limitations':['Targeted named-part rays and distances only; no physics or exhaustive collision certification','No gameplay/collision/animation integration']}
(OUT/'geometry-checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'passed':report['passed'],'checks':len(checks),'failed':[r for r in checks if not r['passed']]}))
if not report['passed']:raise RuntimeError('Support geometry failed')
