"""Measure static gate contacts and clearances from reimported exported triangles."""
import bpy, json, hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4]
p=R/'assets/environment_3d/structure_completion_batch/shelter/fence/rural_timber_fence_gate_closed.glb'
out=R/'output/structure-completion-batch/shelter/fence/gate_geometry.json'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(p)); bpy.context.view_layer.update()
objs=[x for x in bpy.context.scene.objects if x.type=='MESH']
def tree(o):
 m=o.data; m.calc_loop_triangles(); vs=[o.matrix_world@v.co for v in m.vertices]; fs=[tuple(t.vertices) for t in m.loop_triangles]; return BVHTree.FromPolygons(vs,fs,all_triangles=True),vs
items={o.name:(o,*tree(o)) for o in objs}
def names(prefix): return sorted(n for n in items if n.startswith(prefix))
def overlap(a,b): return len(items[a][1].overlap(items[b][1]))
rails=names('gate_horizontal'); stiles=names('gate_stile'); posts=names('grounded_post'); hinges=names('hinge'); latch=names('latch'); brace=names('diagonal_brace')
checks={'rail_stile':{a:{b:overlap(a,b) for b in stiles} for a in rails},'hinge_stile':{a:{b:overlap(a,b) for b in stiles} for a in hinges},'hinge_post':{a:{b:overlap(a,b) for b in posts} for a in hinges},'brace_stile':{a:{b:overlap(a,b) for b in stiles} for a in brace},'latch_stile':{a:{b:overlap(a,b) for b in stiles} for a in latch}}
# Ground clearance calculated directly from every vertex in each gate component.
clearances={a:min(v.z for v in items[a][2]) for a in rails+stiles+brace+hinges+latch}
report={'model_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'method':'Mixar glTF reimport, world-transformed triangle BVH overlap and vertex elevations relative to z=0','triangle_overlap_pairs':checks,'min_vertex_z_m':clearances,'post_min_vertex_z_m':{n:min(v.z for v in items[n][2]) for n in posts},'limitations':['Triangle surface intersection is not a structural load test; contained volumes may have no intersecting surface.','Static closed position only; no swept motion, collision, or runtime.']}
out.write_text(json.dumps(report,indent=2),encoding='utf8'); print('GATE_GEOMETRY',json.dumps(report))
