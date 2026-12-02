"""Render an explicit staged GLB in Mixar. Pass options after `--`."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output' / 'small-concrete-casemate' / 'parent-render'
VIEWS = ('whole', 'opposite', 'top', 'detail')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--glb', required=True, help='Exact staged GLB to reimport')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    model = Path(args.glb).resolve(strict=True)
    if model.suffix.lower() != '.glb' or not model.is_file():
        raise ValueError('Input must be an existing GLB file')
    if OUT.is_symlink() or OUT.resolve().parent != (ROOT / 'output' / 'small-concrete-casemate').resolve():
        raise ValueError('Unsafe output directory')
    paths = {name: OUT / ('render-' + name + '.png') for name in VIEWS}
    report = OUT / 'render-manifest.json'
    for path in list(paths.values()) + [report]:
        if path.is_symlink() or path.resolve().parent != OUT.resolve() or path.exists():
            raise FileExistsError('Unsafe or already existing output: ' + str(path))
    source_hash = sha(model)
    script_hash = sha(Path(__file__))

    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    if 'FINISHED' not in bpy.ops.import_scene.gltf(filepath=str(model)):
        raise RuntimeError('GLB import failed')
    scene = bpy.context.scene
    meshes = [obj for obj in scene.objects if obj.type == 'MESH']
    if not meshes:
        raise ValueError('GLB contains no imported meshes')
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    engines = [item.identifier for item in scene.render.bl_rna.properties['engine'].enum_items]
    if 'BLENDER_EEVEE' not in engines:
        raise RuntimeError('Mixar EEVEE unavailable: ' + repr(engines))
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    if hasattr(scene.eevee, 'use_gtao'):
        scene.eevee.use_gtao = True
        scene.eevee.gtao_distance = .25
        scene.eevee.gtao_factor = 1.1
    scene.render.resolution_x = scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'
    scene.world = bpy.data.worlds.new('Casemate inspection world')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.38, .40, .42, 1)
    bg.inputs['Strength'].default_value = .25
    center = Vector((0, 0, 1.1))
    lights = []
    for name, pos, power, size in [('key', (-5, -4, 6), 1600, 3), ('fill', (3, -4, 5), 400, 4), ('rear', (2, 5, 6), 1000, 3)]:
        data = bpy.data.lights.new(name, 'AREA')
        data.energy, data.shape, data.size = power, 'DISK', size
        data.use_shadow = True
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()
        lights.append(dict(name=name, position=pos, power=power, size=size, shadow=data.use_shadow))
    data = bpy.data.cameras.new('Casemate inspection')
    data.type = 'ORTHO'
    data.clip_start, data.clip_end = .01, 100
    camera = bpy.data.objects.new('Casemate inspection', data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    # Slit is at source Y=-1.5, rear entrance Y=+1.5. No model edits.
    views = [('whole', (6, -8, 4.2), (0, 0, 1.2), 6.8),
             ('opposite', (-6, 8, 4.0), (0, 0, 1.2), 6.8),
             ('top', (1, -1, 12), (0, 0, 1.2), 6.8),
             ('detail', (.4, -8, 2.1), (0, -1.2, 1.25), 4.8)]
    OUT.mkdir(parents=True, exist_ok=True)
    records = {}
    for name, pos, target, scale in views:
        if sha(model) != source_hash or sha(Path(__file__)) != script_hash:
            raise RuntimeError('Input or script changed during rendering')
        path = paths[name]
        if path.exists() or path.is_symlink():
            raise FileExistsError(str(path))
        camera.location = pos
        camera.rotation_euler = (Vector(target) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        data.ortho_scale = scale
        bpy.context.view_layer.update()
        projected = [world_to_camera_view(scene, camera, point) for point in points]
        bounds = {'min': [min(p[i] for p in projected) for i in (0, 1)],
                  'max': [max(p[i] for p in projected) for i in (0, 1)]}
        if name != 'detail' and not all(.02 <= p.x <= .98 and .02 <= p.y <= .98 and p.z > 0 for p in projected):
            raise ValueError('Assembly outside frame: ' + name + ' ' + repr(bounds))
        scene.render.filepath = str(path)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError('Render failed: ' + name)
        # Force full PNG decode and check opaque, nonuniform image content.
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            width, height = image.size
            pixels = list(image.pixels[:])
            if (width, height) != (1100, 1100) or len(pixels) != width * height * 4:
                raise ValueError('PNG decode/dimensions failed: ' + name)
            rgb = pixels[0::4] + pixels[1::4] + pixels[2::4]
            if max(pixels[3::4]) <= 0 or max(rgb) - min(rgb) < .02:
                raise ValueError('PNG is transparent or uniform: ' + name)
            pixel_range = [min(rgb), max(rgb)]
        finally:
            bpy.data.images.remove(image)
        records[name] = dict(file=path.name, sha256=sha(path), source_sha256=source_hash,
                             camera=pos, target=target, projection='ORTHO', ortho_scale=scale,
                             projected_assembly_bounds=bounds, decoded_size=[width, height],
                             decoded_rgb_range=pixel_range,
                             crop_intent='Frontal slit, supported front wall and whole roof/floor vertical extent; rear may be occluded' if name == 'detail' else 'complete assembly')
    if sha(model) != source_hash or sha(Path(__file__)) != script_hash:
        raise RuntimeError('Input or script changed during rendering')
    if report.exists() or report.is_symlink():
        raise FileExistsError(str(report))
    manifest = dict(status='complete', source=str(model), source_sha256=source_hash,
                    script_sha256=script_hash, engine=scene.render.engine,
                    mixar_version=bpy.app.version_string, imported_meshes=len(meshes),
                    resolution=[1100, 1100], samples=32, lights=lights,
                    world_strength=.25, views=records,
                    limitations='Unmodified reimport; detail visibility depends on actual entrance geometry. No visual approval or engine runtime validation implied.')
    report.write_text(json.dumps(manifest, indent=2, allow_nan=False), encoding='utf-8')
    print('Render manifest:', report)


if __name__ == '__main__':
    main()