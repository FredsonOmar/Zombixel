"""Reimport each delivered GLB in Mixar and render inspection images."""
import bpy, math, json, hashlib, sys
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[2]; out=R/'output/urban-street-kit'; out.mkdir(parents=True,exist_ok=True)
manifest_path=out/'render_manifest.json'
manifest=json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
selected=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['straight','corner','crossroads','alley','joint']
for name in selected:
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    path=R/'assets/environment_3d/urban_street_kit'/('straight' if name=='joint' else name)/'model.glb'
    bpy.ops.import_scene.gltf(filepath=str(path))
    if name=='joint':
        bpy.ops.import_scene.gltf(filepath=str(path))
        for obj in bpy.context.selected_objects: obj.location.x+=10
    scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.samples=12
    scene.world.color=(.24,.24,.24)
    scene.render.resolution_x=800; scene.render.resolution_y=800; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'; scene.render.film_transparent=False
    bpy.ops.object.light_add(type='AREA',location=(1,-4,13)); light=bpy.context.object; light.data.energy=1800; light.data.shape='DISK'; light.data.size=9
    bpy.ops.object.camera_add(); camera=bpy.context.object; scene.camera=camera; camera.data.type='ORTHO'; camera.data.ortho_scale=15.7
    camera.location=(12,-15,16); camera.rotation_euler=(Vector((0,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
    for view in (('detail',) if name=='joint' else ('oblique','top')):
        if view=='top': camera.location=(0,0,18); camera.rotation_euler=(0,0,0); camera.data.ortho_scale=15
        elif view=='detail':
            camera.location=(7,-6,3.5);camera.rotation_euler=(Vector((5,-3.5,.12))-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=4.3
        target=out/(name+'_'+view+'.png'); scene.render.filepath=str(target); bpy.ops.render.render(write_still=True)
        assert target.exists() and target.stat().st_size>1000
    manifest[name]={'model_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'renderer':'Mixar Cycles; reimported GLB','views':([name+'_detail.png'] if name=='joint' else [name+'_oblique.png',name+'_top.png'])}
    manifest_path.write_text(json.dumps(manifest,indent=2))
