"""Reimport one owned staged GLB and produce four inspection images.

Run Mixar with --python-exit-code 1 --python this_file -- MODEL_FILENAME.glb.
The filename must be a plain filename directly in the owned staging directory.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output' / 'public-bicycle-repair-stand'
CLAIM = ROOT / 'ferramentas' / 'public_bicycle_repair_stand' / 'ownership.json'
NAMES = ('whole', 'opposite', 'top', 'detail')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preflight():
    claim = json.loads(CLAIM.read_text(encoding='utf-8'))
    if claim.get('id') != 'public_bicycle_repair_stand' or claim.get('owner') != 'fountain-follow-on-bicycle-repair':
        raise RuntimeError('Ownership mismatch')
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if len(args) != 1 or Path(args[0]).name != args[0] or not args[0].lower().endswith('.glb') or '/' in args[0] or '\\' in args[0]:
        raise RuntimeError('Expected one plain staged GLB filename after --')
    expected = ROOT.resolve() / 'output' / 'public-bicycle-repair-stand'
    if OUT.resolve() != expected or not OUT.is_dir():
        raise RuntimeError('Owned staging directory missing or redirected')
    model = OUT / args[0]
    if model.resolve().parent != expected or model.is_symlink() or not model.is_file():
        raise RuntimeError('Model missing or outside owned staging')
    outputs = [OUT / (name + '.png') for name in NAMES] + [OUT / 'render-report.json']
    for path in outputs:
        if path.resolve().parent != expected or path.is_symlink() or (path.exists() and not path.is_file()):
            raise RuntimeError('Output redirected or invalid: ' + str(path))
    return model


def main():
    model = preflight()
    import bpy
    from mathutils import Vector

    source_hash, script_hash = sha(model), sha(Path(__file__))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(model))
    if 'FINISHED' not in result:
        raise RuntimeError('GLB import failed')
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('Imported GLB contains no meshes')
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    if not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('Nonfinite model bounds')
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center, size = (lo + hi) / 2, hi - lo
    span = max(size)
    if span <= 0:
        raise RuntimeError('Empty model bounds')
    for obj in list(scene.objects):
        if obj.type in {'LIGHT', 'CAMERA'}:
            bpy.data.objects.remove(obj, do_unlink=True)
    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
        scene.eevee.taa_render_samples = 32
    except (TypeError, ValueError):
        scene.render.engine = 'BLENDER_EEVEE'
        scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.48, 0.48, 0.48, 1)
    bg.inputs['Strength'].default_value = 0.65

    def light(name, direction, energy):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = energy * span * span
        data.shape, data.size = 'DISK', span * 3
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction).normalized() * span * 3
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light('inspection_key', (3, -4, 5), 60)
    light('inspection_fill', (-4, -2, 2), 25)
    light('inspection_back', (1, 4, 4), 50)
    camera_data = bpy.data.cameras.new('inspection_camera')
    camera_data.type = 'ORTHO'
    camera = bpy.data.objects.new('inspection_camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    # Bounding sphere framing guarantees whole-model margin from any angle.
    whole_scale = size.length * 1.22
    top_scale = math.hypot(size.x, size.y) * 1.22
    # Upper assembly and tray region; intentional lower-column crop.
    detail_target = Vector((center.x, center.y, lo.z + size.z * 0.73))
    views = [
        ('whole', center, (4, -6, 3.2), whole_scale),
        ('opposite', center, (-4, 6, 2.0), whole_scale),
        ('top', center, (0, 0.001, 8), top_scale),
        ('detail', detail_target, (4, -6, 3), max(size.x, size.y, size.z * 0.55) * 1.45),
    ]
    records = {}
    for name, target, direction, scale in views:
        # Recheck ownership and all destinations before each write.
        if preflight() != model or sha(model) != source_hash or sha(Path(__file__)) != script_hash:
            raise RuntimeError('Inputs or ownership changed during capture')
        camera.location = target + Vector(direction).normalized() * span * 5
        camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
        camera_data.ortho_scale = scale
        camera_data.clip_start, camera_data.clip_end = span * 0.01, span * 20
        path = OUT / (name + '.png')
        scene.render.filepath = str(path)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True) or not path.is_file() or not path.stat().st_size:
            raise RuntimeError('Render failed: ' + str(path))
        records[name] = {'view': name, 'file': path.name, 'sha256': sha(path), 'source_sha256': source_hash,
                         'camera': list(camera.location), 'target': list(target), 'ortho_scale': scale}
    if preflight() != model or sha(model) != source_hash or sha(Path(__file__)) != script_hash:
        raise RuntimeError('Inputs or ownership changed during capture')
    report = {'status': 'complete', 'source_file': model.name, 'source_sha256': source_hash,
              'script_sha256': script_hash, 'images': {name: records[name]['sha256'] for name in NAMES},
              'view_records': records, 'resolution': [1100, 1100], 'samples': 32,
              'renderer': scene.render.engine, 'imported_meshes': len(meshes),
              'bounds': {'min': list(lo), 'max': list(hi)}}
    (OUT / 'render-report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
