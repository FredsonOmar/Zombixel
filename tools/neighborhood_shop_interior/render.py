"""Reimport the strictly validated GLB and render three inspection angles."""
from pathlib import Path
import bpy, json, hashlib
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]; ASSET=ROOT/'assets/environment_3d/neighborhood_shop_interior/neighborhood_shop_interior.glb'; OUT=ROOT/'output/neighborhood-shop-interior'
def main():
 report=json.loads((OUT/'validation.json').read_text()); assert report['status']=='pass' and report['sha256']==hashlib.sha256(ASSET.read_bytes()).hexdigest()
 bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False); bpy.ops.import_scene.gltf(filepath=str(ASSET)); assert len([o for o in bpy.context.scene.objects if o.type=='MESH'])==json.loads(ASSET.with_suffix('.asset.json').read_text(encoding='utf-8'))['meshes']
 scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=32; scene.render.resolution_x=1200; scene.render.resolution_y=900; scene.render.resolution_percentage=100
 scene.world.color=(.32,.32,.32)
 def area(loc,power,size):
  bpy.ops.object.light_add(type='AREA',location=loc); o=bpy.context.object; o.data.energy=power; o.data.shape='DISK'; o.data.size=size; o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler()
 area((1,-4,9),1600,7); area((5,4,8),1100,6); area((-5,-1,7),700,5)
 bpy.ops.object.camera_add(); cam=bpy.context.object; scene.camera=cam; cam.data.type='ORTHO'
 views=[('geral',(10,-13,11),(0,0,1),13.5),('outro_lado',(-3,-9,7),(0,.1,1),12.8),('detalhe',(5,-6,4),(1.1,-.65,.65),7)]
 hashes={}
 for name,loc,target,scale in views:
  cam.location=loc; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.ortho_scale=scale
  candidate=OUT/(name+'_novo.png'); candidate.unlink(missing_ok=True); scene.render.filepath=str(candidate)
  status=bpy.ops.render.render(write_still=True)
  if status != {'FINISHED'} or not candidate.is_file(): raise RuntimeError(f'Render {name} failed: {status}; no fresh output')
  candidate.replace(OUT/(name+'.png')); hashes[name+'.png']=hashlib.sha256((OUT/(name+'.png')).read_bytes()).hexdigest()
 (OUT/'render_hashes.json').write_text(json.dumps({'glb_sha256':report['sha256'],'png_sha256':hashes},indent=2)+'\n')
if __name__=='__main__': main()
