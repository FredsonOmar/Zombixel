"""Reimport the delivered GLB and render matched real inspection views."""
from pathlib import Path
import hashlib
import json
ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/bus_shelter/ponto_onibus.glb'
OUT = ROOT / 'output/bus-shelter'


def main():
    import bpy
    from mathutils import Vector
    OUT.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(MODEL.read_bytes()).hexdigest()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1200, 820
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (.55,.60,.66,1)
    scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = .65
    scene.view_settings.view_transform = 'AgX'
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.015))
    stage = bpy.context.object
    stage.name = 'Inspection only ground'
    mat = bpy.data.materials.new('Inspection ground')
    mat.diffuse_color = (.24,.26,.25,1)
    stage.data.materials.append(mat)
    lightdata = bpy.data.lights.new('Inspection key', 'AREA')
    lightdata.energy, lightdata.size = 1200, 7
    light = bpy.data.objects.new('Inspection key', lightdata)
    scene.collection.objects.link(light)
    light.location = (-3,-5,8)
    light.rotation_euler = (Vector((0,0,1))-light.location).to_track_quat('-Z','Y').to_euler()
    data = bpy.data.cameras.new('Inspection camera')
    data.type = 'ORTHO'
    camera = bpy.data.objects.new('Inspection camera',data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    views = [('front',(8,-12,7),(0,0,1.35),8.8),('rear',(-8,12,7),(0,0,1.35),8.8),('detail',(4,-6,3.3),(1,.5,1.4),4.8)]
    manifest = []
    for name, position, target, scale in views:
        camera.location = position
        camera.rotation_euler = (Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
        data.ortho_scale = scale
        path = OUT / (name+'.png')
        before = path.stat().st_mtime_ns if path.exists() else 0
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in result or not path.is_file() or path.stat().st_mtime_ns <= before:
            raise RuntimeError('Render missing or stale: '+str(path))
        manifest.append({'file':str(path.relative_to(ROOT)), 'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    if hashlib.sha256(MODEL.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Asset changed during rendering')
    (OUT/'render-manifest.json').write_text(json.dumps({'model_sha256':digest,'renderer':'Mixar / Cycles','images':manifest},indent=2),encoding='utf-8')


if __name__ == '__main__':
    main()
