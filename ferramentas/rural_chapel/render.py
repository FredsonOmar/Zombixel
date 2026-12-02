"""Reimport the final, audited chapel GLB; inspection lighting is not game lighting."""
from pathlib import Path
import json,hashlib,math
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/rural_chapel/capela_rural.glb'
OUT=ROOT/'output/rural-chapel/renders'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 import bpy
 from mathutils import Vector
 audit=json.loads((ROOT/'output/rural-chapel/final-audit.json').read_text());geometry=json.loads((ROOT/'output/rural-chapel/geometry.json').read_text());h=sha(MODEL)
 assert audit['stats']['sha256']==geometry['sha256']==h and not audit['errors'] and geometry['status']=='PASS'
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(MODEL));bpy.context.view_layer.update()
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
 def points(objs):return [o.matrix_world@Vector(c) for o in objs for c in o.bound_box]
 def center(pts):return Vector([(min(p[i] for p in pts)+max(p[i] for p in pts))/2 for i in range(3)])
 pts=points(meshes);c=center(pts);size=max(max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3))
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.render.threads_mode='FIXED';scene.render.threads=4
 scene.render.resolution_x=1400;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.world.use_nodes=True
 bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.62,.7,.8,1);bg.inputs['Strength'].default_value=.4
 scene.view_settings.view_transform='AgX';scene.view_settings.exposure=0
 for name,d,energy,scale in [('Key',(1,-1,1.5),2200,1),('Fill',(-1,-.3,.8),900,.8)]:
  data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.shape='DISK';data.size=size*scale;o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=c+Vector(d)*size;o.rotation_euler=(c-o.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.mesh.primitive_plane_add(size=size*10,location=(0,0,-.015));ground=bpy.context.object;ground.name='inspection_ground_NOT_IN_GLB';mat=bpy.data.materials.new('inspection grey');mat.diffuse_color=(.22,.23,.22,1);ground.data.materials.append(mat)
 data=bpy.data.cameras.new('inspection');cam=bpy.data.objects.new('inspection',data);scene.collection.objects.link(cam);scene.camera=cam;data.type='ORTHO';data.clip_end=size*30
 facade=[o for o in meshes if o.name.startswith(('sineira','sino','portal','porta_dupla','soleira','degrau'))];fp=points(facade)
 roof=[o for o in meshes if o.name.startswith(('agua_telhado','cumeeira','sineira'))];rp=points(roof)
 views=[('geral',pts,c,(1.2,-1.8,.95)),('oposto',pts,c,(-1.3,1.7,.95)),('fachada',fp,center(fp),(.35,-1.8,.45)),('cobertura',rp,center(rp),(1,-1.4,2))]
 OUT.mkdir(parents=True,exist_ok=True);records=[];aspect=scene.render.resolution_x/scene.render.resolution_y
 for name,framed,target,d in views:
  assert sha(MODEL)==h
  cam.location=target+Vector(d).normalized()*size*4;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();inv=cam.rotation_euler.to_quaternion().inverted();pr=[inv@(p-target) for p in framed]
  data.ortho_scale=max(2*max(abs(p.x) for p in pr),2*aspect*max(abs(p.y) for p in pr))*1.14
  path=OUT/(name+'.png');scene.render.filepath=str(path);assert 'FINISHED' in bpy.ops.render.render(write_still=True)
  records.append({'view':name,'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'camera':list(cam.location),'ortho_scale':data.ortho_scale})
 (OUT/'manifest.json').write_text(json.dumps({'model':MODEL.relative_to(ROOT).as_posix(),'sha256':h,'renderer':'Mixar/Cycles; reimported final GLB','images':records},ensure_ascii=False,indent=2),encoding='utf-8')
 print('RENDER_COMPLETE',h)
if __name__=='__main__':main()
