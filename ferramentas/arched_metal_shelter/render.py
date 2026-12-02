"""Render immutable staged shelter with complete-model framing and real detail views."""
from pathlib import Path
import hashlib
import json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'output/arched-metal-shelter';MODEL=OUT/'round-a/abrigo_metalico_curvo.glb'


def main():
    import bpy
    from mathutils import Vector
    digest=hashlib.sha256(MODEL.read_bytes()).hexdigest();bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);bpy.ops.import_scene.gltf(filepath=str(MODEL));bpy.context.view_layer.update()
    points=[o.matrix_world@Vector(c) for o in bpy.context.scene.objects if o.type=='MESH' for c in o.bound_box];lo=Vector([min(p[i] for p in points) for i in range(3)]);hi=Vector([max(p[i] for p in points) for i in range(3)]);center=(lo+hi)/2
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True;scene.render.threads_mode='FIXED';scene.render.threads=4
    scene.render.resolution_x,scene.render.resolution_y=1200,820;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='AgX';scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(.55,.6,.66,1);bg.inputs['Strength'].default_value=.65
    bpy.ops.mesh.primitive_plane_add(size=150,location=(0,0,-.015));mat=bpy.data.materials.new('Inspection ground only');mat.diffuse_color=(.23,.25,.24,1);bpy.context.object.data.materials.append(mat)
    data=bpy.data.lights.new('Inspection key','AREA');data.energy=2300;data.size=10;o=bpy.data.objects.new('Inspection key',data);scene.collection.objects.link(o);o.location=(-4,-6,10);o.rotation_euler=(center-o.location).to_track_quat('-Z','Y').to_euler()
    data=bpy.data.cameras.new('Inspection camera');data.type='ORTHO';camera=bpy.data.objects.new('Inspection camera',data);scene.collection.objects.link(camera);scene.camera=camera
    record={'model_sha256':digest,'renderer':'Mixar / Cycles 16 samples','images':[]}
    for name,location,target,detail in [('front',(12,-17,9),tuple(center),None),('rear',(-12,17,8),tuple(center),None),('detail',(5,-10,4),(0,-4.8,1.6),7),('top',(11,-7,16),tuple(center),None)]:
        camera.location=location;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();q=camera.rotation_euler.to_quaternion().inverted();projected=[q@(p-Vector(target)) for p in points];data.ortho_scale=detail or max(2*max(abs(p.x) for p in projected),2*max(abs(p.y) for p in projected)*1200/820)*1.14
        p=OUT/(name+'.png');old=p.stat().st_mtime_ns if p.exists() else 0;scene.render.filepath=str(p);result=bpy.ops.render.render(write_still=True,scene=scene.name)
        if 'FINISHED' not in result or not p.exists() or p.stat().st_mtime_ns<=old:raise RuntimeError('Missing fresh view: '+name)
        if hashlib.sha256(MODEL.read_bytes()).hexdigest()!=digest:raise RuntimeError('Frozen candidate changed')
        record['images'].append({'view':name,'file':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'intentional_detail':detail is not None})
        (OUT/'render-manifest.json').write_text(json.dumps(record,indent=2),encoding='utf-8')


if __name__=='__main__':main()
