from pathlib import Path
import bpy,bmesh,json,hashlib
from mathutils import Vector
R=Path('C:/Projects/jogo godot 2')
p=R/'assets/environment_3d/structure_completion_batch/architecture/facades/hospital_facade_inner_corner__intact.glb'
out=R/'output/structure-completion-batch/architecture/facades/inner_geometry.json'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(p))
results=[]; end_planes={}; bottoms={}
for o in [x for x in bpy.context.scene.objects if x.type=='MESH']:
 bm=bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6); bm.normal_update()
 nonmanifold=sum(not e.is_manifold for e in bm.edges); volume=bm.calc_volume(signed=True)
 coords=[v.co.copy() for v in bm.verts]; end_planes[o.name]=min(v.y for v in coords); bottoms[o.name]=min(v.z for v in coords)
 results.append({'mesh':o.name,'vertices_welded':len(bm.verts),'faces':len(bm.faces),'nonmanifold_edges':nonmanifold,'signed_volume':volume,'min_y':end_planes[o.name],'min_z':bottoms[o.name]}); assert not nonmanifold and volume>0
 bm.free()
wall=next(x for x in results if 'wall' in x['mesh'].lower()); plinth=next(x for x in results if 'plinth' in x['mesh'].lower()); coping=next(x for x in results if 'coping' in x['mesh'].lower())
assert wall['min_y']-plinth['min_y']>.002 and wall['min_y']-coping['min_y']>.002
assert wall['min_z']-plinth['min_z']>.0009
record={'model_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'checks':'welded imported GLB topology, outward signed volume and clearance at return end and bottom; not a global intersection test','meshes':results}
out.write_text(json.dumps(record,indent=2),encoding='utf-8'); print(json.dumps(record,indent=2))
