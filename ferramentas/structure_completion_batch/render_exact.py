"""Fresh, unique-path renders of exact final GLBs, separately from builders.
Run Mixar --python render_exact.py -- GROUP; choose a slug after GROUP optionally.
"""
from pathlib import Path
from datetime import datetime,timezone
import bpy,json,hashlib,sys
from mathutils import Vector
R=Path(__file__).resolve().parents[2]
args=sys.argv[sys.argv.index('--')+1:];group=args[0];only=set(args[1:]);assert group in ('shelter','architecture')
scope=json.loads((R/'ferramentas/structure_completion_batch/manifest.json').read_text());result=json.loads((R/'output/structure-completion-batch'/group/'result.json').read_text());paths={(r['id'],r['state']):Path(r['glb']) for r in result['artifacts']}
O=R/'output/structure-completion-batch'/group/('exact_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));O.mkdir();records=[]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for item in scope['items']:
 if item['group']!=group:continue
 for state in item['states']:
  slug=item['id']+'--'+state
  if only and slug not in only:continue
  p=paths[(item['id'],state)];h=sha(p)
  bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(p));bpy.context.view_layer.update()
  meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box];lo=Vector([min(v[i] for v in pts) for i in range(3)]);hi=Vector([max(v[i] for v in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
  s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=True;s.render.resolution_x=850;s.render.resolution_y=750;s.render.resolution_percentage=100;s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.5,.52,.53,1);s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.7
  bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=span*1.55;s.camera=cam
  lights=[]
  for offset,energy in [((1,-2,3),500),((-2,1,2),200)]:
   bpy.ops.object.light_add(type='AREA');lamp=bpy.context.object;lamp.location=center+Vector(offset)*span;lamp.data.energy=energy*span*span;lamp.data.shape='DISK';lamp.data.size=span*4;lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler();lights.append(lamp)
  views=[('whole',(1.7,-2.8,1.9))]
  if item['id']=='rural_timber_fence':views+=[('back',(-1.5,2.8,1.7))]
  if item['id']=='hospital_floor_panel':views=[('whole',(1.6,-2.3,3.4)),('detail',(1.6,-2.3,3.4))]
  for view,offset in views:
   cam.location=center+Vector(offset)*span;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=span*(.9 if view=='detail' else 1.55)
   if view=='back':
    lights[0].location=center+Vector((-1,2,3))*span;lights[0].rotation_euler=(center-lights[0].location).to_track_quat('-Z','Y').to_euler()
   image=O/(slug+'--'+view+'.png');assert not image.exists();s.render.filepath=str(image);s.render.image_settings.file_format='PNG';status=bpy.ops.render.render(write_still=True)
   assert 'FINISHED' in status and image.is_file() and sha(p)==h,(slug,status)
   records.append({'id':item['id'],'state':state,'view':view,'path':str(image),'sha256':sha(image),'model_sha256':h})
   (O/'manifest.json').write_text(json.dumps({'status':'in_progress','renders':records},indent=2));print('RENDERED',slug,view,flush=True)
(O/'manifest.json').write_text(json.dumps({'status':'complete','renders':records},indent=2));print('RENDER_OUTPUT',O,flush=True)
