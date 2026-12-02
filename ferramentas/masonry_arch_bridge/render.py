"""Reimport the staging bridge GLB and render inspection views in Mixar.

Run only after the builder has finished:
"C:/Program Files/Mixar/mixar.exe" -b --factory-startup --threads 4 --python-exit-code 1 --python ferramentas/masonry_arch_bridge/render.py
"""
from array import array
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/masonry-arch-bridge/staging'
SOURCE = OUT / 'final-b.glb'
SCRIPT = Path(__file__).resolve()
REPORT = OUT / 'render-manifest.json'
NAMES = ('hero', 'reverse', 'roof', 'detail')
WIDTH, HEIGHT = 1000, 650


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            h.update(block)
    return h.hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError('Staging GLB missing: ' + str(SOURCE))
    model_hash, script_hash = sha256(SOURCE), sha256(SCRIPT)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    if 'FINISHED' not in result:
        raise RuntimeError('GLB import failed: ' + str(result))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    if not meshes:
        raise RuntimeError('Reimported GLB contains no mesh objects')
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    if not all(math.isfinite(v) for point in points for v in point):
        raise RuntimeError('Non-finite imported bounds')
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center, extent = (lo + hi) / 2, hi - lo
    span = max(extent)
    if span <= 0:
        raise RuntimeError('Empty model bounds')
    # General views fit the complete bridge. The detail separately frames
    # the left spring/grounded abutment instead of relabelling a full view.
    long_axis = Vector((1, 0, 0)) if extent.x >= extent.y else Vector((0, 1, 0))
    side_axis = Vector((-long_axis.y, long_axis.x, 0))
    up = Vector((0, 0, 1))
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.32, 0.35, 0.39, 1)
    background.inputs['Strength'].default_value = 0.7

    def light(offset, energy, scale):
        data = bpy.data.lights.new('Inspection light', 'AREA')
        data.energy = energy * span * span
        data.shape = 'DISK'
        data.size = span * scale
        obj = bpy.data.objects.new('Inspection light', data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset) * span
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light((1, -2, 3), 90, 2)
    light((-2, -0.5, 2), 45, 2)
    light((0, 2, 3), 65, 1.5)
    camera_data = bpy.data.cameras.new('Inspection camera')
    camera = bpy.data.objects.new('Inspection camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.type = 'ORTHO'
    camera_data.clip_end = span * 20 + 100
    OUT.mkdir(parents=True, exist_ok=True)
    report = {'status': 'partial', 'model': relative(SOURCE), 'model_sha256': model_hash,
              'script': relative(SCRIPT), 'script_sha256': script_hash,
              'renderer': 'Mixar / BLENDER_EEVEE', 'samples': 32,
              'resolution': [WIDTH, HEIGHT], 'bounds_min': list(lo), 'bounds_max': list(hi),
              'mesh_objects': len(meshes), 'profile_assumption': 'Longest horizontal bounds axis is bridge length; detail looks perpendicular to it.',
              'images': []}

    def checkpoint():
        if sha256(SOURCE) != model_hash or sha256(SCRIPT) != script_hash:
            raise RuntimeError('Model or script changed during rendering; checkpoint not updated')
        temp = REPORT.with_suffix('.json.tmp')
        temp.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        temp.replace(REPORT)

    def decode_png(path, size):
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != size or image.channels != 4:
                raise RuntimeError('Unexpected PNG dimensions/channels: ' + str(path))
            pixels = array('f', [0.0]) * (size[0] * size[1] * 4)
            image.pixels.foreach_get(pixels)
        finally:
            bpy.data.images.remove(image)

    checkpoint()
    directions = (long_axis * 0.8 - side_axis * 2 + up * 0.8,
                  -long_axis * 0.8 + side_axis * 2 + up * 0.8,
                  long_axis * 0.5 - side_axis * 0.7 + up * 2.8,
                  -side_axis)
    for name, direction in zip(NAMES, directions):
        direction.normalize()
        target = Vector((-2.7,-2.42,1.2)) if name=='detail' else center
        camera.location = target + direction * span * 4
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        inverse = camera.rotation_euler.to_matrix().transposed()
        projected = [inverse @ (point - target) for point in points]
        camera_data.ortho_scale = max(2 * max(abs(p.x) for p in projected),
                                      2 * max(abs(p.y) for p in projected) * WIDTH / HEIGHT) * 1.15
        if name=='detail':camera_data.ortho_scale=3.9
        path = OUT / (name + '.png')
        # Delete stale output so a failed render cannot be mistaken for a new one.
        path.unlink(missing_ok=True)
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in result or not path.is_file():
            raise RuntimeError('Render failed: ' + str(path))
        decode_png(path, (WIDTH, HEIGHT))
        report['images'].append({'view': name, 'file': relative(path), 'sha256': sha256(path)})
        checkpoint()
        print('RENDERED', name, flush=True)

    board = bpy.data.images.new('Render board', width=WIDTH * 2, height=HEIGHT * 2, alpha=True)
    pixels = array('f', [0.0]) * (WIDTH * HEIGHT * 16)
    for index, name in enumerate(NAMES):
        image = bpy.data.images.load(str(OUT / (name + '.png')), check_existing=False)
        try:
            if tuple(image.size) != (WIDTH, HEIGHT):
                raise RuntimeError('Unexpected image size: ' + name)
            source = array('f', [0.0]) * (WIDTH * HEIGHT * 4)
            image.pixels.foreach_get(source)
            x, y = (index % 2) * WIDTH, (1 - index // 2) * HEIGHT
            for row in range(HEIGHT):
                start = ((y + row) * WIDTH * 2 + x) * 4
                pixels[start:start + WIDTH * 4] = source[row * WIDTH * 4:(row + 1) * WIDTH * 4]
        finally:
            bpy.data.images.remove(image)
    board.pixels.foreach_set(pixels)
    board_path = OUT / 'board.png'
    board.filepath_raw = str(board_path)
    board.file_format = 'PNG'
    board.save()
    bpy.data.images.remove(board)
    decode_png(board_path, (WIDTH * 2, HEIGHT * 2))
    report['board'] = {'file': relative(board_path), 'sha256': sha256(board_path),
                       'layout': [['hero', 'reverse'], ['roof', 'detail']]}
    if len(report['images']) != 4 or {row['view'] for row in report['images']} != set(NAMES):
        raise RuntimeError('Four distinct views required')
    report['status'] = 'complete'
    checkpoint()
    print('RENDER_REPORT', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
