"""Reimport the greenhouse GLB for inspection renders (run with Mixar -b -P).

Optional arguments after --: --model PATH --output PATH, useful for isolated tests.
The default cameras use the author's Z-up coordinates after glTF import.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = ROOT / 'assets/environment_3d/rural_greenhouse/estufa_rural.glb'
DEFAULT_OUTPUT = ROOT / 'output/rural-greenhouse'


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    import bpy
    from mathutils import Vector

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, default=DEFAULT_MODEL)
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    model = args.model.resolve()
    output = args.output.resolve()
    if not model.is_file():
        raise FileNotFoundError(f'GLB not found: {model}')
    model_hash = sha256(model)

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(model))
    if 'FINISHED' not in result:
        raise RuntimeError(f'GLB import failed: {result}')
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    if not meshes:
        raise RuntimeError('Imported GLB has no mesh objects')
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    bounds = [[min(p[i] for p in points) for i in range(3)],
              [max(p[i] for p in points) for i in range(3)]]

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'AgX'
    scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.65, 0.72, 0.8, 1)
    background.inputs['Strength'].default_value = 0.45

    def add_light(name, location, energy, size):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = energy
        data.shape = 'DISK'
        data.size = size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = location
        obj.rotation_euler = (Vector((0, 0, 1.5)) - obj.location).to_track_quat('-Z', 'Y').to_euler()

    add_light('Inspection key', (5, -8, 11), 2000, 8)
    add_light('Inspection fill', (-7, -2, 8), 1300, 8)
    add_light('Inspection back', (2, 8, 10), 1800, 7)
    camera_data = bpy.data.cameras.new('Inspection camera')
    camera_data.type = 'ORTHO'
    camera = bpy.data.objects.new('Inspection camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    # Front is y=-4; opposite view is elevated to show the roof.
    views = [
        ('exterior', (12, -15, 10), (0, 0, 1.6), 12.5),
        ('opposite', (-12, 15, 14), (0, 0, 1.7), 12.5),
        ('detail', (5, -12, 6), (0, -3.8, 1.7), 6.6),
    ]
    output.mkdir(parents=True, exist_ok=True)
    images = []
    for name, position, target, scale in views:
        camera.location = position
        camera.rotation_euler = (Vector(target) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        camera_data.ortho_scale = scale
        path = output / f'{name}.png'
        scene.render.filepath = str(path)
        previous_mtime = path.stat().st_mtime_ns if path.exists() else None
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if ('FINISHED' not in result or not path.is_file() or path.stat().st_size == 0
                or (previous_mtime is not None and path.stat().st_mtime_ns == previous_mtime)):
            raise RuntimeError(f'Render failed: {path}: {result}')
        images.append({'view': name, 'path': path.name, 'sha256': sha256(path),
                       'camera_position': position, 'camera_target': target, 'ortho_scale': scale})
    if sha256(model) != model_hash:
        raise RuntimeError('GLB changed during rendering; manifest not written')
    manifest = {'model': str(model), 'model_sha256': model_hash,
                'renderer': 'Mixar Cycles, reimported GLB', 'bounds_z_up': bounds,
                'resolution': [scene.render.resolution_x, scene.render.resolution_y],
                'images': images}
    (output / 'render-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print('RENDER_OK', json.dumps(manifest))


if __name__ == '__main__':
    main()
