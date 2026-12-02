"""Render only the independently audited staged GLB in Mixar."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/rural-poultry-coop';MODEL=OUT/'candidate.glb'
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 import bpy
 from mathutils import Vector
 audit=json.loads((OUT/'current-audit.json').read_text(encoding='utf8'))
 h=hashfile(MODEL)
 assert audit['status']=='PASS' and audit['sha256']==h
 assert json.loads((ROOT/'ferramentas/rural_poultry_coop/ownership.json').read_text(encoding='utf8'))['owner']=='water-tower-footbridge-continuous-structures'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(MODEL))
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert meshes
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.render.resolution_x=1200;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
 scene.world=bpy.data.worlds.new('World');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
 for name,loc,power in [('key',(5,-7,9),1100),('fill',(-5,-2,6),750),('back',(1,6,8),1000)]:
  d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=6;o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,1))-o.location).to_track_quat('-Z','Y').to_euler()
 d=bpy.data.cameras.new('Camera');d.type='ORTHO';cam=bpy.data.objects.new('Camera',d);scene.collection.objects.link(cam);scene.camera=cam
 views=[('general',(5,-7,4),(0,-.35,1.1),4.8),('opposite',(-5,6,6),(0,0,1.05),4.8),('access',(3,-7,3),(0,-1,1),3.35)]
 images=[]
 for name,position,target,scale in views:
  cam.location=position;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();d.ortho_scale=scale;p=OUT/(name+'.png');scene.render.filepath=str(p);assert 'FINISHED' in bpy.ops.render.render(write_still=True,scene=scene.name);assert p.stat().st_size>0;images.append({'view':name,'sha256':hashfile(p),'path':p.name})
 assert h==hashfile(MODEL)
 (OUT/'render-manifest.json').write_text(json.dumps({'model_sha256':h,'renderer':'Mixar Cycles reimported GLB','images':images},indent=2)+'\n',encoding='utf8')
 print('RENDER_OK',json.dumps(images))

if __name__ == "__main__":
 main()
