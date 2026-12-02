"""Reimport one exact audited panel in Mixar; new owned render directory only."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OUT=ROOT/'output/industrial-louvered-screen'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 import bpy
 from mathutils import Vector
 args=sys.argv[sys.argv.index('--')+1:];model=Path(args[0]).resolve();out=Path(args[1]).resolve()
 if not model.is_relative_to((OUT/'rebuilds').resolve()) or not out.is_relative_to(OUT.resolve()) or out.exists():raise ValueError('Unowned/existing path')
 claim=json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))
 if claim['owner']!='workshop-shed-continuous-louvered-screen':raise ValueError('Foreign owner')
 digest=sha(model);bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(model));bpy.context.view_layer.update()
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
 if len(meshes)!=13:raise ValueError('Reimport inventory')
 scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True;scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
 scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.45,.48,.50,1);bg.inputs['Strength'].default_value=.55;scene.view_settings.view_transform='AgX'
 def cv(p):return Vector((p[0],-p[2],p[1]))
 for pos,energy,size in [((-3,4,4),900,4),((3,3,-3),700,4),((0,3,4),300,3)]:
  data=bpy.data.lights.new('InspectionFill','AREA');data.energy=energy;data.size=size;ob=bpy.data.objects.new('InspectionFill',data);scene.collection.objects.link(ob);ob.location=cv(pos);ob.rotation_euler=(cv((0,.9,0))-ob.location).to_track_quat('-Z','Y').to_euler()
 camdata=bpy.data.cameras.new('Inspection');camera=bpy.data.objects.new('Inspection',camdata);scene.collection.objects.link(camera);scene.camera=camera;camdata.type='ORTHO';camdata.clip_start=.001;camdata.clip_end=100
 views=[('geral',(-3,2.5,4),(0,.93,0),3.5),('verso',(3,2.3,-4),(0,.93,0),3.5),('encaixe',(-2,1.9,3),(-.80,1.18,0),.8)]
 out.mkdir(parents=True,exist_ok=False);images=[]
 for name,pos,target,scale in views:
  camera.location=cv(pos);camera.rotation_euler=(cv(target)-camera.location).to_track_quat('-Z','Y').to_euler();camdata.ortho_scale=scale;path=out/(name+'.png');scene.render.filepath=str(path);bpy.ops.render.render(write_still=True);images.append({'name':name,'file':path.relative_to(ROOT).as_posix(),'sha256':sha(path),'target':target,'camera':pos,'scale':scale})
 if sha(model)!=digest:raise RuntimeError('Source drift during render')
 (out/'manifest.json').write_text(json.dumps({'id':'industrial_louvered_screen','model':model.relative_to(ROOT).as_posix(),'sha256':digest,'renderer':'Mixar/Cycles','recipe_sha256':sha(Path(__file__)),'images':images},indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
