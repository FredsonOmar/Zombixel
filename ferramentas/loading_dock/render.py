"""Reimport and render the actual loading platform GLB; no side effects on import."""
from pathlib import Path
import hashlib
import json
ROOT=Path(__file__).resolve().parents[2]
MODEL=ROOT/'assets/environment_3d/loading_dock/plataforma_carga.glb'
OUT=ROOT/'output/loading-dock'


def main():
    import bpy
    from mathutils import Vector
    OUT.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256(MODEL.read_bytes()).hexdigest()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=1200,820
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='AgX'
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.55,.60,.66,1)
    bg.inputs['Strength'].default_value=.65
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.015))
    mat=bpy.data.materials.new('Inspection stage only')
    mat.diffuse_color=(.23,.25,.24,1)
    bpy.context.object.data.materials.append(mat)
    lightdata=bpy.data.lights.new('Inspection key','AREA')
    lightdata.energy,lightdata.size=2100,9
    light=bpy.data.objects.new('Inspection key',lightdata)
    scene.collection.objects.link(light)
    light.location=(-3,-6,10)
    light.rotation_euler=(Vector((0,0,2))-light.location).to_track_quat('-Z','Y').to_euler()
    camera_data=bpy.data.cameras.new('Inspection camera')
    camera_data.type='ORTHO'
    camera=bpy.data.objects.new('Inspection camera',camera_data)
    scene.collection.objects.link(camera)
    scene.camera=camera
    records=[]
    for name,location,target,scale in [('front',(12,-16,10),(.7,0,2.3),15),('rear',(-12,16,9),(.7,0,2.3),15),('detail',(11,-10,5.4),(3.2,-.3,2.8),7.5),('structure',(.7,-14,4.1),(.7,0,2.5),13)]:
        camera.location=location
        camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
        camera_data.ortho_scale=scale
        image=OUT/(name+'.png')
        previous=image.stat().st_mtime_ns if image.exists() else 0
        scene.render.filepath=str(image)
        result=bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in result or not image.is_file() or image.stat().st_mtime_ns<=previous:
            raise RuntimeError('Render missing/stale: '+str(image))
        records.append({'view':name,'file':image.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(image.read_bytes()).hexdigest()})
    if digest!=hashlib.sha256(MODEL.read_bytes()).hexdigest():
        raise RuntimeError('Model changed during renders')
    (OUT/'render-manifest.json').write_text(json.dumps({'model_sha256':digest,'renderer':'Mixar / Cycles','images':records},indent=2),encoding='utf-8')


if __name__=='__main__':
    main()
