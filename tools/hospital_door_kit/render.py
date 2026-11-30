"""Render exported GLBs reimported into Mixar, with hash-linked evidence."""
from pathlib import Path
import bpy, math, hashlib, json
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]; ASSETS=ROOT/'assets/environment_3d/hospital_door_kit'; OUT=ROOT/'output/hospital-door-kit/renders'; OUT.mkdir(parents=True,exist_ok=True)
IDS=['room_closed','room_open','room_damaged','double_closed','double_open','fire_closed','fire_open']
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def render(id,view):
    glb=ASSETS/(id+'.glb'); modelhash=digest(glb)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(glb)); bpy.context.view_layer.update()
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']; assert meshes
    points=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo=Vector([min(p[i] for p in points) for i in range(3)]); hi=Vector([max(p[i] for p in points) for i in range(3)]); center=(lo+hi)/2; size=max(hi-lo)
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=16; s.cycles.use_denoising=True; s.render.resolution_x=800; s.render.resolution_y=800; s.render.resolution_percentage=100; s.render.image_settings.file_format='PNG'
    s.world.color=(.3,.3,.3)
    for pos,energy,scale in [((2,-4,5),650,4),((-3,3,4),450,4)]:
        d=bpy.data.lights.new('softbox','AREA'); d.energy=energy; d.shape='DISK'; d.size=scale; o=bpy.data.objects.new('softbox',d); s.collection.objects.link(o); o.location=center+Vector(pos); o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
    cd=bpy.data.cameras.new('camera'); cd.type='ORTHO'; cam=bpy.data.objects.new('camera',cd); s.collection.objects.link(cam); s.camera=cam
    direction=Vector((.5, -4, 1.0)) if view!='rear' else Vector((-.5,4,1.0)); target=center.copy()
    if view=='detail': target=Vector((0,-.03,.70 if id=='room_damaged' else 1.05))
    cam.location=target+direction.normalized()*size*4; cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cd.ortho_scale=size*1.38 if view!='detail' else 1.05
    path=OUT/(id+'_'+view+'.png'); before=path.stat().st_mtime_ns if path.is_file() else 0
    s.render.filepath=str(path); result=bpy.ops.render.render(write_still=True)
    assert 'FINISHED' in result and path.is_file() and path.stat().st_mtime_ns>before
    assert digest(glb)==modelhash
    return {'id':id,'view':view,'glb_sha256':modelhash,'image':path.relative_to(ROOT).as_posix(),'image_sha256':digest(path)}
def main():
    import sys
    if '--damage-detail-only' in sys.argv:
        record=render('room_damaged','detail')
        manifest=OUT/'render-manifest.json';data=json.loads(manifest.read_text(encoding='utf8'))
        data['records']=[record if r['id']==record['id'] and r['view']=='detail' else r for r in data['records']]
        manifest.write_text(json.dumps(data,indent=2),encoding='utf8')
        return
    records=[render(id,'front') for id in IDS]; records += [render('room_closed','rear'),render('fire_closed','detail'),render('room_damaged','detail')]
    (OUT/'render-manifest.json').write_text(json.dumps({'renderer':'Mixar Cycles; exported GLB reimported','records':records},indent=2),encoding='utf8')
if __name__=='__main__': main()
