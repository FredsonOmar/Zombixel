"""Reimport and render each exact staged GLB, binding evidence by hash."""
from pathlib import Path
import bpy, json, hashlib
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'output/nature-props-02'
STAGE=OUT/'staging'; REND=OUT/'renders'; REND.mkdir(parents=True,exist_ok=True)
def clear():
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
 for d in (bpy.data.meshes,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
  for x in list(d):
   if x.users==0:d.remove(x)
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
records=[]
for filename,title,center,scale in [('fallen_log.glb','Fallen log',(0,0,.45),3.5),('tree_stump.glb','Weathered stump',(0,0,.65),3.0),('mushroom_cluster.glb','Woodland mushrooms',(0,0,.32),2.5)]:
 clear(); path=STAGE/filename; bpy.ops.import_scene.gltf(filepath=str(path)); meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
 # bounds from exact imported mesh object world-space corners
 corners=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
 lo=Vector(tuple(min(v[i] for v in corners) for i in range(3))); hi=Vector(tuple(max(v[i] for v in corners) for i in range(3))); center=(lo+hi)/2
 bpy.ops.mesh.primitive_plane_add(size=200,location=(center.x,center.y,0)); floor=bpy.context.object; floor.name='RenderOnlyGround'
 fm=bpy.data.materials.new('RenderOnlyGroundMat'); fm.diffuse_color=(.18,.205,.17,1); floor.data.materials.append(fm)
 sc=bpy.context.scene; sc.world=bpy.data.worlds.new('Nature render world'); sc.world.use_nodes=True; bg=sc.world.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value=(.43,.49,.54,1); bg.inputs['Strength'].default_value=.55
 for name,loc,power,size in [('Key',(3,-4,6),1100,4),('Fill',(-4,-2,3),650,4),('Rim',(1,4,5),1000,3)]:
  ld=bpy.data.lights.new(name,'AREA'); ld.energy=power; ld.shape='DISK'; ld.size=size; ob=bpy.data.objects.new(name,ld); sc.collection.objects.link(ob); ob.location=Vector(loc)+center; aim(ob,center)
 bpy.ops.object.camera_add(location=center+Vector((3.2,-5.1,3.4))); cam=bpy.context.object; aim(cam,center); cam.data.type='ORTHO'; cam.data.ortho_scale=scale; sc.camera=cam
 sc.render.engine='BLENDER_EEVEE'; sc.eevee.taa_render_samples=32; sc.render.resolution_x=1000; sc.render.resolution_y=800; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.filepath=str(REND/(path.stem+'.png')); sc.view_settings.view_transform='AgX'; bpy.ops.render.render(write_still=True)
 data=path.read_bytes(); img=(REND/(path.stem+'.png')).read_bytes(); records.append({'asset_id':path.stem,'title':title,'model':str(path.relative_to(ROOT)).replace('\\','/'),'model_sha256':hashlib.sha256(data).hexdigest(),'render':str((REND/(path.stem+'.png')).relative_to(ROOT)).replace('\\','/'),'render_sha256':hashlib.sha256(img).hexdigest(),'bounds_min':list(lo),'bounds_max':list(hi),'meshes':len(meshes),'triangles':sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons)})
 print('RENDERED',path.name,records[-1]['model_sha256'],len(meshes),records[-1]['triangles'])
(OUT/'render_manifest.json').write_text(json.dumps({'records':records},indent=2),encoding='utf-8')
