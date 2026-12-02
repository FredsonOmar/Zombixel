"""Reimport staging GLB and render four EEVEE views plus a contact board.

After the build has fully stopped and staging/final-b.glb is ready:
  "C:/Program Files/Mixar/mixar.exe" -b --factory-startup --threads 4 --python-exit-code 1 --python ferramentas/truck_weighbridge/render.py
Do not run concurrently with the builder. The report is checkpointed per image.
"""
import hashlib
import json
from pathlib import Path
from array import array

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output' / 'truck-weighbridge' / 'staging'
SOURCE = OUT / 'final-b.glb'
REPORT = OUT / 'render-manifest.json'
NAMES = ('hero', 'reverse', 'roof', 'detail')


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
    model_hash = sha256(SOURCE)
    script_hash = sha256(Path(__file__))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('Reimported GLB contains no meshes')
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center = (lo + hi) / 2
    span = max(hi - lo)
    if span <= 0:
        raise RuntimeError('Empty bounds')
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 650
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.world = bpy.data.worlds.new('Preview world')
    scene.world.color = (0.25, 0.25, 0.25)
    bpy.ops.mesh.primitive_plane_add(size=span * 20, location=(center.x, center.y, lo.z - span * 0.003))
    floor = bpy.context.object
    material = bpy.data.materials.new('Preview floor')
    material.diffuse_color = (0.32, 0.32, 0.32, 1)
    floor.data.materials.append(material)

    def light(offset, energy, size):
        data = bpy.data.lights.new('Preview light', 'AREA')
        data.energy = energy * span * span
        data.shape = 'DISK'
        data.size = span * size
        obj = bpy.data.objects.new('Preview light', data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset) * span
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light((1, -2, 3), 90, 2)
    light((-2, -0.5, 2), 45, 2)
    light((0, 2, 3), 65, 1.5)
    camera_data = bpy.data.cameras.new('Preview camera')
    camera = bpy.data.objects.new('Preview camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.type = 'ORTHO'
    report = {'status': 'partial', 'model': relative(SOURCE), 'model_sha256': model_hash,
              'script_sha256': script_hash, 'bounds_min': list(lo), 'bounds_max': list(hi),
              'mesh_objects': len(meshes), 'images': []}

    def checkpoint():
        if sha256(SOURCE) != model_hash or sha256(Path(__file__)) != script_hash:
            raise RuntimeError('Model or script changed during rendering; report not updated')
        temp = REPORT.with_suffix('.json.tmp')
        temp.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        temp.replace(REPORT)

    def decode_png(path, expected_size):
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != expected_size or image.channels != 4:
                raise RuntimeError('Unexpected PNG dimensions/channels: ' + str(path))
            decoded = array('f', [0.0]) * (expected_size[0] * expected_size[1] * 4)
            image.pixels.foreach_get(decoded)
        finally:
            bpy.data.images.remove(image)

    checkpoint()
    def render(name, direction, target=None, scale_factor=1.16, fixed_scale=None):
        target = center if target is None else target
        direction = Vector(direction).normalized()
        camera.location = target + direction * span * 4
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        rotation = camera.rotation_euler.to_matrix().transposed()
        projected = [rotation @ (p - target) for p in points]
        width = 2 * max(abs(p.x) for p in projected)
        height = 2 * max(abs(p.y) for p in projected)
        # Blender ortho_scale is width for this landscape frame.
        camera_data.ortho_scale = (max(width, height * 1000 / 650) * scale_factor
                                   if fixed_scale is None else fixed_scale)
        path = OUT / (name + '.png')
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        decode_png(path, (1000, 650))
        report['images'].append({'view': name, 'file': relative(path), 'sha256': sha256(path)})
        checkpoint()
        print('RENDERED', name, flush=True)

    render('hero', (1, -2, 1.25))
    render('reverse', (-1, 2, 1.25))
    render('roof', (0, 0, 1))
    # Negative-X ramp/deck junction and the adjacent longitudinal supports.
    ramps = [o for o in meshes if o.name.startswith('Rampa_')]
    decks = [o for o in meshes if o.name.startswith('Placa_pesagem_')]
    supports = [o for o in meshes if o.name.startswith('Apoio_concreto_')]
    if len(ramps) < 2 or not decks or not supports:
        raise RuntimeError('Cannot locate ramp, deck and supports for detail view')
    def object_points(obj):
        return [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    ramp = min(ramps, key=lambda o: sum(p.x for p in object_points(o)) / 8)
    deck = min(decks, key=lambda o: sum(p.x for p in object_points(o)) / 8)
    rp, dp = object_points(ramp), object_points(deck)
    junction_x = (max(p.x for p in rp) + min(p.x for p in dp)) / 2
    deck_width = max(p.y for p in dp) - min(p.y for p in dp)
    target = Vector((junction_x + deck_width * 0.22,
                     (min(p.y for p in dp) + max(p.y for p in dp)) / 2,
                     (min(p.z for p in rp) + max(p.z for p in dp)) / 2))
    render('detail', (-0.7, -2, 0.55), target, fixed_scale=deck_width * 1.9)

    # Create a 2x2 board directly from the rendered PNGs, without extra packages.
    board = bpy.data.images.new('Render board', width=2000, height=1300, alpha=True)
    pixels = array('f', [0.0]) * (2000 * 1300 * 4)
    for index, name in enumerate(NAMES):
        image = bpy.data.images.load(str(OUT / (name + '.png')), check_existing=False)
        if tuple(image.size) != (1000, 650):
            raise RuntimeError('Unexpected image size: ' + name)
        source_pixels = array('f', [0.0]) * (1000 * 650 * 4)
        image.pixels.foreach_get(source_pixels)
        x = (index % 2) * 1000
        y = (1 - index // 2) * 650
        for row in range(650):
            start = ((y + row) * 2000 + x) * 4
            pixels[start:start + 4000] = source_pixels[row * 4000:(row + 1) * 4000]
        bpy.data.images.remove(image)
    board.pixels.foreach_set(pixels)
    board.filepath_raw = str(OUT / 'board.png')
    board.file_format = 'PNG'
    board.save()
    decode_png(OUT / 'board.png', (2000, 1300))
    report['board'] = {'file': relative(OUT / 'board.png'), 'sha256': sha256(OUT / 'board.png'),
                       'layout': [['hero', 'reverse'], ['roof', 'detail']]}
    if len(report['images']) != 4 or {item['view'] for item in report['images']} != set(NAMES):
        raise RuntimeError('Cannot complete manifest without all four views')
    report['status'] = 'complete'
    checkpoint()
    print('RENDER_REPORT', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
