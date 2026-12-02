"""Reimport staged candidate; frame complete bounds, with separately labeled details."""
from pathlib import Path
import hashlib
import json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/industrial-gantry-crane';MODEL=OUT/'staging/guindaste_portico.glb'


def main():
    import bpy
    from mathutils import Vector
    digest=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(MODEL));bpy.context.view_layer.update()
    objects=[o for o in bpy.context.scene.objects if o.type=='MESH'];points=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box]
    lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)]);center=(lo+hi)/2
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=True;scene.render.threads_mode='FIXED';scene.render.threads=4
    scene.render.resolution_x,scene.render.resolution_y=1200,820;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX'
    scene.world.use_nodes=True;bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.55,.60,.66,1);bg.inputs['Strength'].default_value=.65
    bpy.ops.mesh.primitive_plane_add(size=150,location=(0,0,-.015));m=bpy.data.materials.new('Inspection stage only');m.diffuse_color=(.23,.25,.24,1);bpy.context.object.data.materials.append(m)
    data=bpy.data.lights.new('Inspection key','AREA');data.energy=2100;data.size=9;light=bpy.data.objects.new('Inspection key',data);scene.collection.objects.link(light);light.location=(-4,-6,11);light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    data=bpy.data.cameras.new('Inspection camera');data.type='ORTHO';camera=bpy.data.objects.new('Inspection camera',data);scene.collection.objects.link(camera);scene.camera=camera;record=[]
    for name,loc,target,detail_scale in [('front',(12,-17,10),tuple(center),None),('rear',(-12,16,9),tuple(center),None),('hook',(.55,-8,5.4),(.55,0,4.8),5.7),('wheels',(7,-5,3.0),(3.4,-.6,.85),4.2)]:
        camera.location=loc;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();q=camera.rotation_euler.to_quaternion().inverted();projected=[q@(p-Vector(target)) for p in points]
        aspect=1200/820;data.ortho_scale=detail_scale or max(max(abs(p.x) for p in projected)*2,max(abs(p.y) for p in projected)*2*aspect)*1.14
        path=OUT/(name+'.png');before=path.stat().st_mtime_ns if path.exists() else 0;scene.render.filepath=str(path)
        result=bpy.ops.render.render(write_still=True,scene=scene.name)
        if 'FINISHED' not in result or not path.is_file() or path.stat().st_mtime_ns<=before:raise RuntimeError('Missing fresh render: '+str(path))
        record.append({'view':name,'file':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'intentional_detail':detail_scale is not None})
    if hashlib.sha256(MODEL.read_bytes()).hexdigest()!=digest:raise RuntimeError('Model changed during renders')
    (OUT/'render-manifest.json').write_text(json.dumps({'model_sha256':digest,'renderer':'Mixar / Cycles','recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'images':record},indent=2),encoding='utf-8')


if __name__=='__main__':main()
