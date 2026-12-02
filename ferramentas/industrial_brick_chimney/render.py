"""Render the staged exported GLB in a clean Mixar session."""
import bpy,hashlib,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2];src=R/'output/industrial-brick-chimney/candidate.glb';out=src.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before=sha(src);bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(src))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert meshes
bpy.context.view_layer.update();pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box];lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=64;s.cycles.use_denoising=True;s.render.resolution_x=s.render.resolution_y=1100;s.render.resolution_percentage=100;s.world.color=(.25,.25,.25);s.render.image_settings.file_format='PNG'
bpy.ops.mesh.primitive_plane_add(size=span*20,location=(0,0,lo.z-.03));floor=bpy.context.object;mat=bpy.data.materials.new('presentation floor');mat.diffuse_color=(.32,.32,.32,1);floor.data.materials.append(mat)
def area(pos,energy,size):
 d=bpy.data.lights.new('light','AREA');d.energy=energy*span*span;d.shape='DISK';d.size=span*size;o=bpy.data.objects.new('light',d);s.collection.objects.link(o);o.location=center+Vector(pos)*span;o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
area((1,-2,3),90,2);area((-2,-.5,2),45,2);area((0,2,3),65,1.5)
d=bpy.data.cameras.new('camera');cam=bpy.data.objects.new('camera',d);s.collection.objects.link(cam);s.camera=cam;d.type='ORTHO'
def render(name,direction,target,scale):
 cam.location=target+Vector(direction).normalized()*span*4;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();d.ortho_scale=scale;s.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
import sys
resume='--detail-only' in sys.argv
if not resume:
 render('entire',(1,-2,1),center,span*1.32);render('opposite',(-1,2,1),center,span*1.32);render('top',(0,0,1),Vector((0,0,8)),4.3)
else:
 for name in ('entire','opposite','top'):
  p=out/(name+'.png');assert p.is_file() and p.stat().st_mtime>src.stat().st_mtime, 'missing current-revision view: '+name
render('detail',(1,-1,2),Vector((0,0,8.05)),3.0)
assert sha(src)==before
report={'source':str(src),'source_sha256':before,'bounds_min':list(lo),'bounds_max':list(hi),'mesh_objects':len(meshes),'images':{n:sha(out/(n+'.png')) for n in ('entire','opposite','top','detail')}};(out/'render-report.json').write_text(json.dumps(report,indent=2),encoding='utf8');print('RENDER_REPORT',json.dumps(report))
