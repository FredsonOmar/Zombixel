"""Reimport final GLB into Mixar and capture three inspection views."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];MODEL=ROOT/'assets/environment_3d/rural_masonry_oven/forno_alvenaria.glb';OUT=ROOT/'output/rural-masonry-oven/renders'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 import bpy
 from mathutils import Vector
 h=sha(MODEL);audit=json.loads((OUT.parent/'final-audit.json').read_text());assert not audit['errors'] and audit['stats']['sha256']==h
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(MODEL));bpy.context.view_layer.update();meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];pts=[o.matrix_world@Vector(p) for o in meshes for p in o.bound_box];c=Vector([(min(p[i] for p in pts)+max(p[i] for p in pts))/2 for i in range(3)]);size=max(max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3))
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.render.threads_mode='FIXED';scene.render.threads=4;scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.62,.7,.8,1);bg.inputs['Strength'].default_value=.55
 for name,d,energy in [('Key',(1,-1,1.5),900),('Fill',(-1,-.3,.8),500)]:
  light=bpy.data.lights.new(name,'AREA');light.energy=energy;light.shape='DISK';light.size=size;o=bpy.data.objects.new(name,light);scene.collection.objects.link(o);o.location=c+Vector(d)*size;o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=20,location=(0,0,-.015));bpy.context.object.name='inspection_ground_not_in_glb'
 camdata=bpy.data.cameras.new('inspection');cam=bpy.data.objects.new('inspection',camdata);scene.collection.objects.link(cam);scene.camera=cam;camdata.type='ORTHO';OUT.mkdir(parents=True,exist_ok=True);records=[]
 for name,target,d,scale in [('geral',c,(1.4,-2,1.25),1.65),('tras_topo',c,(-1.5,2,2.2),1.65),('detalhe_boca',Vector((0,-.80,1.32)),(.45,-2,.45),.65)]:
  cam.location=target+Vector(d).normalized()*size*4;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camdata.ortho_scale=size*scale;path=OUT/(name+'.png');scene.render.filepath=str(path);assert 'FINISHED' in bpy.ops.render.render(write_still=True);records.append({'view':name,'path':str(path.relative_to(ROOT)),'sha256':sha(path)})
 (OUT/'manifest.json').write_text(json.dumps({'model_sha256':h,'renderer':'Mixar Cycles reimported GLB','images':records},indent=2),encoding='utf-8')
if __name__=='__main__':main()
