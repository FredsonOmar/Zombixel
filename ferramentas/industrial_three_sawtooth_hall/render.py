"""Render an existing industrial sawtooth hall GLB in a fresh asset-local directory.

Run with ordinary Python, not Mixar: python render.py --model PATH --output PATH.
The wrapper launches Mixar, preserves its combined output and propagates its exit code.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSET = ROOT / 'output' / 'industrial-three-sawtooth-hall'
RENDERS = ASSET / 'renders'
MIXAR = Path('C:/Program Files/Mixar/mixar.exe')
SCRIPT = Path(__file__).resolve()
SIZE = 1100


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def inside(path, root):
    return path == root or root in path.parents


def validate(model, output):
    model, output = model.resolve(), output.resolve()
    asset, renders = ASSET.resolve(), RENDERS.resolve()
    if model != (asset / 'raw-build' / 'hall_a.glb').resolve() or not model.is_file():
        raise ValueError('Model must be the existing raw-build/hall_a.glb inside ' + str(asset))
    if not inside(output, renders):
        raise ValueError('Output must be renders or a descendant of ' + str(renders))
    if inside(model, output):
        raise ValueError('Model cannot be inside the render destination')
    return model, output


def worker(model, output):
    import bpy
    from mathutils import Vector

    model, output = validate(model, output)
    if not output.is_dir():
        raise ValueError('Worker requires an allocated output directory')
    model_hash, script_hash = sha256(model), sha256(SCRIPT)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(model))
    if 'FINISHED' not in result:
        raise RuntimeError('GLB import failed: ' + repr(result))
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('Imported GLB contains no meshes')
    corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if not all(math.isfinite(v) for p in corners for v in p):
        raise ValueError('Non-finite bounds')
    lo = Vector(tuple(min(p[i] for p in corners) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in corners) for i in range(3)))
    center, extent = (lo + hi) * 0.5, hi - lo
    span = max(extent)
    if span <= 1e-8:
        raise ValueError('Degenerate bounds')

    def point_at(obj, target):
        obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()

    scene = bpy.context.scene
    engines = {item.identifier for item in scene.render.bl_rna.properties['engine'].enum_items}
    if 'BLENDER_EEVEE_NEXT' in engines:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    elif 'BLENDER_EEVEE' in engines:
        scene.render.engine = 'BLENDER_EEVEE'
    else:
        raise RuntimeError('No supported Eevee renderer')
    scene.render.resolution_x = scene.render.resolution_y = SIZE
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    world = bpy.data.worlds.new('Inspection world')
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (0.17, 0.19, 0.22, 1)
    bg.inputs['Strength'].default_value = 0.7
    for name, direction, energy, size in [
        ('Key', (4, -6, 7), 1200, 4),
        ('Fill', (-5, -2, 3), 850, 5),
        ('Rim', (2, 5, 5), 1400, 3),
    ]:
        data = bpy.data.lights.new(name, 'AREA')
        data.energy, data.shape, data.size = energy * span**2 * 0.3, 'DISK', size * span
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction) * span
        point_at(obj, center)
    data = bpy.data.cameras.new('Inspection camera')
    camera = bpy.data.objects.new('Inspection camera', data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    data.type = 'ORTHO'
    data.clip_start, data.clip_end = span * 0.001, span * 50
    views = [
        ('whole', (5, -6, 4.5), center, True),
        ('opposite', (-5, 6, 3.7), center, True),
        ('top', (0, 0, 1), center, True),
        ('roof_oblique', (6, 5, 4), Vector((center.x, center.y, hi.z - extent.z * 0.20)), False),
    ]
    images = {}
    for name, direction, target, fit_all in views:
        camera.location = target + Vector(direction).normalized() * span * 8
        point_at(camera, target)
        bpy.context.view_layer.update()
        projected = [camera.matrix_world.inverted() @ p for p in corners]
        data.ortho_scale = (max(max(abs(p.x), abs(p.y)) for p in projected) * 2.3
                            if fit_all else span * 0.72)
        path = output / (name + '.png')
        if path.exists():
            raise FileExistsError(str(path))
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != (SIZE, SIZE) or image.channels < 3:
                raise RuntimeError('Invalid PNG: ' + str(path))
            pixels, channels = image.pixels[:], image.channels
            samples = [pixels[i:i + 3] for i in range(0, len(pixels), channels * 97)]
            if not samples or max(max(p[c] for p in samples) - min(p[c] for p in samples) for c in range(3)) < 0.01:
                raise RuntimeError('PNG appears uniform: ' + str(path))
        finally:
            bpy.data.images.remove(image)
        images[name] = {'file': path.name, 'sha256': sha256(path), 'width': SIZE,
                        'height': SIZE, 'camera_location': list(camera.location),
                        'camera_target': list(target), 'ortho_scale': data.ortho_scale}
        print('Rendered', path, flush=True)
    if sha256(model) != model_hash or sha256(SCRIPT) != script_hash:
        raise RuntimeError('Model or script changed during rendering')
    receipt = {'model': str(model), 'model_sha256': model_hash, 'script': str(SCRIPT),
               'script_sha256': script_hash, 'import': 'bpy.ops.import_scene.gltf',
               'engine': scene.render.engine, 'imported_mesh_objects': len(meshes),
               'bounds_min': list(lo), 'bounds_max': list(hi),
               'view_note': 'Whole, opposite and top show the complete model; roof_oblique intentionally crops the lower building to inspect the roof and junction.',
               'images': images}
    with (output / 'worker-receipt.json').open('x', encoding='utf-8') as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
        stream.write('\n')


def main():
    worker_mode = '--' in sys.argv and '--worker' in sys.argv[sys.argv.index('--') + 1:]
    argv = sys.argv[sys.argv.index('--') + 1:] if worker_mode else sys.argv[1:]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, default=ASSET / 'raw-build' / 'hall_a.glb')
    parser.add_argument('--output', type=Path, default=RENDERS / 'capture-01')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.worker:
        if not worker_mode:
            raise ValueError('Worker must be launched by Mixar')
        worker(args.model, args.output)
        return 0
    model, output = validate(args.model, args.output)
    if output.exists():
        raise FileExistsError('Fresh output directory required: ' + str(output))
    if not MIXAR.is_file():
        raise FileNotFoundError('Mixar executable not found: ' + str(MIXAR))
    model_hash, script_hash = sha256(model), sha256(SCRIPT)
    output.mkdir(parents=True, exist_ok=False)
    command = [str(MIXAR), '-b', '--factory-startup', '--python-exit-code', '5',
               '--python', str(SCRIPT), '--', '--worker', '--model', str(model), '--output', str(output)]
    log = output / 'mixar.log'
    with log.open('xb') as stream:
        try:
            completed = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=False)
        except OSError as exc:
            stream.write(('Failed to launch Mixar: ' + str(exc) + '\n').encode('utf-8'))
            print('Mixar launch failed; log:', log, file=sys.stderr)
            return 1
    print('Mixar exit code:', completed.returncode, 'log:', log, flush=True)
    if completed.returncode != 0:
        return completed.returncode if completed.returncode > 0 else 1
    receipt_path = output / 'worker-receipt.json'
    with receipt_path.open(encoding='utf-8') as stream:
        receipt = json.load(stream)
    if (receipt['model_sha256'] != model_hash or sha256(model) != model_hash or
            receipt['script_sha256'] != script_hash or sha256(SCRIPT) != script_hash):
        raise RuntimeError('Model or script changed during execution')
    if set(receipt['images']) != {'whole', 'opposite', 'top', 'roof_oblique'}:
        raise RuntimeError('Incomplete image set')
    for item in receipt['images'].values():
        path = output / item['file']
        if path.parent != output or sha256(path) != item['sha256']:
            raise RuntimeError('Image hash mismatch: ' + str(path))
    receipt['execution'] = {'command': command, 'exit_code': completed.returncode,
                            'log': log.name, 'log_sha256': sha256(log),
                            'worker_receipt': receipt_path.name,
                            'worker_receipt_sha256': sha256(receipt_path)}
    manifest = output / 'manifest.json'
    with manifest.open('x', encoding='utf-8') as stream:
        json.dump(receipt, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write('\n')
    print('Manifest:', manifest, flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
