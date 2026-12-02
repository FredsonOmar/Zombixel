import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4]; state=sys.argv[sys.argv.index('--')+1]; O=R/'output/structure-completion-batch/shelter/fence'; p=R/'assets/environment_3d/structure_completion_batch/shelter/fence'/('rural_timber_fence_'+state+'.glb')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(p)); bpy.context.view_layer.update()
objects=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH':continue
 points=[o.matrix_world@Vector(v.co) for v in o.data.vertices]; lo=[min(p[i] for p in points) for i in range(3)]; hi=[max(p[i] for p in points) for i in range(3)]; objects.append({'name':o.name,'min':lo,'max':hi})
posts=[o for o in objects if o['name'].startswith('grounded_post')]; assert len(posts)==(3 if state=='corner' else 2); assert all(abs(o['min'][2])<1e-5 for o in posts)
def overlaps(a,b):return all(a['min'][i]<=b['max'][i]+1e-5 and b['min'][i]<=a['max'][i]+1e-5 for i in range(3))
rails=[o for o in objects if o['name'].startswith(('rail','intact_lower','broken_rail','gate_horizontal'))]
contacts={o['name']:[p['name'] for p in posts if overlaps(o,p)] for o in rails}
# Straight/corner rails meet both posts; damaged broken ends each meet one.
if state in ('straight','corner'): assert all(len(v)>=2 for v in contacts.values())
if state=='damaged': assert sorted(map(len,contacts.values()))==[1,1,2]
report={'model_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'grounded_post_count':len(posts),'all_post_min_z_near_zero':True,'rail_post_aabb_contacts':contacts,'objects_bounds_z_up':objects,'limitations':['AABB contacts are broad-phase only; do not prove exact surface contact for rotated pieces.','Static geometry only; no continuous sweep, animation, physics or engine import.']}
(O/(state+'_supports.json')).write_text(json.dumps(report,indent=2),encoding='utf-8'); print('SUPPORT',state,contacts)
