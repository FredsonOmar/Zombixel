"""Four exact staged pool GLB reimport renders; no terrain or asset edits."""
from pathlib import Path
import hashlib,json,sys,math
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/community-empty-swimming-pool'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def preflight():
 c=json.loads((ROOT/'ferramentas/community_empty_swimming_pool/ownership.json').read_text(encoding='utf8'))
 if c['id']!='community_empty_swimming_pool' or c['owner']!='fountain-follow-on-community-pool':raise ValueError('Claim mismatch')
 model=OUT/'pool_a.glb'
 for p in [model,OUT/'render-report.json']+[OUT/(v+'.png') for v in ('whole','opposite','top','detail')]:
  if p.is_symlink() or p.resolve().parent!=OUT.resolve():raise ValueError('Unsafe output')
 return model

def main():
 model=preflight();h=sha(model);script=sha(Path(__file__))
 geometry=json.loads((OUT/'exported-geometry.json').read_text());assert geometry['passed'] and geometry['sha256']==h
 import bpy
 from mathutils import Vector
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(model))
 scene=bpy.context.scene;objects=[o for o in scene.objects if o.type=='MESH'];assert len(objects)==12
 points=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box];lo=Vector([min(p[k] for p in points) for k in range(3)]);hi=Vector([max(p[k] for p in points) for k in range(3)]);center=(lo+hi)/2
 scene.render.engine='BLENDER_EEVEE';scene.eevee.taa_render_samples=32
 scene.render.resolution_x=scene.render.resolution_y=1100;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
 scene.world=bpy.data.worlds.new('Neutral pool inspection');scene.world.use_nodes=True
 bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.30,.32,.34,1);bg.inputs['Strength'].default_value=.65
 for name,position,power in [('key',(3,-6,11),2600),('fill',(-7,-2,7),1800),('rear',(2,7,8),2200)]:
  data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=8
  obj=bpy.data.objects.new(name,data);scene.collection.objects.link(obj);obj.location=position;obj.rotation_euler=(center-obj.location).to_track_quat('-Z','Y').to_euler()
 data=bpy.data.cameras.new('Pool inspection camera');data.type='ORTHO';data.clip_start=.1;data.clip_end=300
 camera=bpy.data.objects.new('Pool inspection camera',data);scene.collection.objects.link(camera);scene.camera=camera
 views=[('whole',(9,-11,10),(0,0,.65),12.6),('opposite',(-10,11,8),(0,0,.65),12.6),('top',(0,.001,15),(0,0,.7),10.5),('detail',(-.5,-5,5),(-3.,0.,.72),5.3)]
 records={}
 for name,position,target,scale in views:
  assert preflight()==model and sha(model)==h and sha(Path(__file__))==script
  camera.location=position;target=Vector(target);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();data.ortho_scale=scale
  p=OUT/(name+'.png');scene.render.filepath=str(p);assert 'FINISHED' in bpy.ops.render.render(write_still=True)
  records[name]={'file':p.name,'sha256':sha(p),'source_sha256':h,'camera':list(camera.location),'target':list(target),'ortho_scale':scale}
 assert sha(model)==h and sha(Path(__file__))==script
 (OUT/'render-report.json').write_text(json.dumps({'status':'complete','source_sha256':h,'script_sha256':script,'images':{v:r['sha256'] for v,r in records.items()},'view_records':records,'resolution':[1100,1100],'samples':32,'imported_meshes':len(objects)},indent=2),encoding='utf8')
if __name__=='__main__':main()
