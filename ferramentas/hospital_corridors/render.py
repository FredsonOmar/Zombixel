"""Reimport GLBs and render Cycles previews; no effects on import."""
from pathlib import Path
import sys, hashlib, json
ROOT=Path(__file__).resolve().parents[2]
def main():
 import bpy
 from mathutils import Vector
 args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['straight']
 key=args[0]; glb=ROOT/f'assets/environment_3d/hospital_corridors/corridor_{key}.glb'; out=ROOT/'output/hospital-corridors'; out.mkdir(parents=True,exist_ok=True)
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(glb))
 meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert meshes
 scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=16; scene.cycles.use_denoising=True; scene.render.resolution_x=1000; scene.render.resolution_y=800; scene.render.resolution_percentage=100; scene.render.image_settings.file_format='PNG'; scene.world.color=(.35,.35,.35)
 ld=bpy.data.lights.new('inspection','AREA'); ld.energy=1700; ld.shape='DISK'; ld.size=9; light=bpy.data.objects.new('inspection',ld); scene.collection.objects.link(light); light.location=(1,-3,10)
 camd=bpy.data.cameras.new('camera'); camd.type='ORTHO'; cam=bpy.data.objects.new('camera',camd); scene.collection.objects.link(cam); scene.camera=cam
 for view,loc,target,scale in [('complete',(12,-16,17),(0,0,1),12),('opposite',(-12,16,17),(0,0,1),12),('close',(4,-8,7),(0,0,1),7)]:
  cam.location=loc; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); camd.ortho_scale=scale
  scene.render.filepath=str(out/f'{key}_{view}.png'); result=bpy.ops.render.render(write_still=True); print('RENDER',result,scene.render.filepath,flush=True)
  if 'FINISHED' not in result or not Path(scene.render.filepath).is_file(): raise RuntimeError('Render failed: '+str(result))
if __name__=='__main__': main()
