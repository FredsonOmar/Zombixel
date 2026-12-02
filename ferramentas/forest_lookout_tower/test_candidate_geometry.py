"""Mutation controls on the imported candidate triangles; never modifies GLB."""
import bpy,sys,os,json,hashlib,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent)); import geometry as g
args=sys.argv[sys.argv.index('--')+1:]; path=os.path.abspath(args[0]); report=args[1]
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=path)
deps=bpy.context.evaluated_depsgraph_get(); meshes={}
for o in bpy.context.scene.objects:
 if o.type!='MESH': continue
 e=o.evaluated_get(deps); m=e.to_mesh(); m.calc_loop_triangles(); meshes[o.name]=[tuple(tuple(e.matrix_world @ m.vertices[i].co) for i in t.vertices) for t in m.loop_triangles]; e.to_mesh_clear()
def moved(tris,axis,value): return [tuple(tuple(c+(value if j==axis else 0) for j,c in enumerate(p)) for p in t) for t in tris]
def failed(m,prefix): return any(not c['pass'] and c['check'].startswith(prefix) for c in g.audit(m)['checks'])
def box(x0,x1,y0,y1,z0,z1):
 v=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]; f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]; return [tuple(v[i] for i in q) for q in f]
controls={}; baseline=g.audit(meshes); assert baseline['pass']
def run(name,prefix,fn):
 m=copy.deepcopy(meshes); fn(m); controls[name]=failed(m,prefix)
run('raised_footing_leg','contact',lambda m:m.__setitem__('Leg_0',moved(m['Leg_0'],2,.3)))
run('raised_roof','cabin_roof_',lambda m:m.__setitem__('Roof_Solid',moved(m['Roof_Solid'],2,.3)))
run('raised_deck_post','deck_post_',lambda m:m.__setitem__('DeckPost_front',moved(m['DeckPost_front'],2,.3)))
run('raised_tread','contact',lambda m:m.__setitem__('Tread_05',moved(m['Tread_05'],2,.3)))
run('raised_stringer_ground','ground_stringer_',lambda m:m.__setitem__('StairStringer_L',moved(m['StairStringer_L'],2,.3)))
run('separated_last_tread','stair_deck_horizontal',lambda m:m.__setitem__('Tread_15',moved(m['Tread_15'],1,-.3)))
run('blocked_arrival','arrival_clearance',lambda m:m.__setitem__('Guardrail_blocked',box(-.6,.6,-1.7,-1.6,3.1,3.9)))
run('filled_window','aperture',lambda m:m.__setitem__('CabinWall_blocked',box(-.4,.4,.88,1,3.9,4.6)))
out={'input_sha256':hashlib.sha256(Path(path).read_bytes()).hexdigest(),'baseline_pass':baseline['pass'],'controls':controls,'pass':all(controls.values())}; Path(report).write_text(json.dumps(out,indent=2)); print(json.dumps(out,indent=2)); assert out['pass']
