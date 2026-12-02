from pathlib import Path
import bpy, hashlib, json
from mathutils import Vector
R=Path('C:/Projects/jogo godot 2'); A=R/'assets/environment_3d/structure_completion_batch/architecture'; O=R/'output/structure-completion-batch/architecture'
cases=[('facades','hospital_facade_window',1.55,True),('partitions','hospital_partition_observation',1.65,True),('partitions','hospital_partition_doorway',1.0,False)]
results=[]
for group,ident,height,glass in cases:
 p=A/group/(ident+'__intact.glb'); bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(p)); bpy.context.view_layer.update()
 def hits(x):
  origin=Vector((x,-2,height)); direction=Vector((0,1,0)); found=[]
  for ob in bpy.context.scene.objects:
   if ob.type!='MESH': continue
   inv=ob.matrix_world.inverted(); start=inv@origin; dr=(inv.to_3x3()@direction).normalized(); hit,loc,n,face=ob.ray_cast(start,dr,distance=5)
   if hit: found.append({'mesh':ob.name,'materials':[m.name for m in ob.data.materials]})
  return found
 opening=hits(.30 if ident=='hospital_facade_window' else 0); solid=hits(1.1)
 assert solid, (ident,'no solid control'); assert not [h for h in opening if not any('pane' in m.lower() or 'glaz' in m.lower() or 'translucent' in m.lower() for m in h['materials'])], (ident,opening)
 assert bool(opening)==glass,(ident,opening)
 results.append({'id':ident,'model_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'opening_hits':opening,'solid_control_hits':solid,'passed':True,'method':'single central exported geometry ray, glass included and classified separately; not exhaustive aperture coverage'})
p=O/'facades/inner_geometry.json'; corner=json.loads(p.read_text()); model=A/'facades/hospital_facade_inner_corner__intact.glb'; assert corner['model_sha256']==hashlib.sha256(model.read_bytes()).hexdigest(); assert all(x['nonmanifold_edges']==0 and x['signed_volume']>0 for x in corner['meshes']); results.append({'id':'hospital_facade_inner_corner','model_sha256':corner['model_sha256'],'passed':True,'method':corner['checks']})
(O/'opening-checks.json').write_text(json.dumps(results,indent=2),encoding='utf-8'); print('OPENING_CHECKS_PASSED',len(results))
