"""Render four inspection views of the staged GLB with Mixar/Blender."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/urban-parcel-locker-bank'
MODEL = OUT / 'locker_a.glb'


def main():
    import bpy
    from mathutils import Vector

    claim = json.loads((ROOT / 'ferramentas/urban_parcel_locker_bank/ownership.json').read_text(encoding='utf-8'))
    if claim.get('id') != 'urban_parcel_locker_bank' or claim.get('owner') != 'fountain-follow-on-parcel-lockers':
        raise RuntimeError('Ownership mismatch')
    digest = hashlib.sha256(MODEL.read_bytes()).hexdigest()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('Imported candidate contains no meshes')
    points = [o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center = (lo + hi) / 2
    size = hi - lo
    print('MODEL SHA256', digest, 'BOUNDS', tuple(lo), tuple(hi), flush=True)

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.55, 0.59, 0.64, 1)
    background.inputs['Strength'].default_value = 0.5

    def light(name, position, energy, width):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = energy
        data.shape = 'DISK'
        data.size = width
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(position)
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light('inspection_key', (4, -6, 7), 950, 5)
    light('inspection_fill', (-5, -2, 4), 650, 5)
    light('inspection_back', (1, 5, 6), 1000, 5)
    camera_data = bpy.data.cameras.new('inspection_camera')
    camera_data.type = 'ORTHO'
    camera = bpy.data.objects.new('inspection_camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    span = max(size.x, size.y, size.z)
    detail_target = Vector((center.x, lo.y, center.z))
    views = [
        ('whole.png', center, (4, -6, 3), span * 1.65),
        ('opposite.png', center, (-4, 6, 3), span * 1.65),
        ('top.png', center, (0, 0.001, 8), span * 1.35),
        ('detail.png', detail_target, (0.35, -6, 0.5), span * 0.55),
    ]
    records = []
    script_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for filename, target, direction, scale in views:
        camera.location = target + Vector(direction)
        camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
        camera_data.ortho_scale = scale
        path = OUT / filename
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError('Render missing: ' + str(path))
        print('RENDERED', path, flush=True)
        records.append({'view':path.stem,'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'source_sha256':digest,'camera':list(camera.location),'target':list(target),'ortho_scale':scale})
    if hashlib.sha256(MODEL.read_bytes()).hexdigest() != digest:
        raise RuntimeError('Candidate changed during rendering; images may be inconsistent')
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest() != script_hash:
        raise RuntimeError('Render script changed during capture')
    report={'status':'complete','source_sha256':digest,'script_sha256':script_hash,'images':{v['view']:v['sha256'] for v in records},'view_records':{v['view']:v for v in records},'resolution':[1100,1100],'samples':32,'imported_meshes':len(meshes)}
    (OUT/'render-report.json').write_text(json.dumps(report,indent=2),encoding='utf8')


if __name__ == '__main__':
    main()
