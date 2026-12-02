"""Reimport and render the workshop interior GLB with Mixar/Blender.

Run: "C:/Program Files/Mixar/mixar.exe" -b --python "ferramentas/workshop_interior/render.py"
Each invocation writes a new, uniquely named directory under output/workshop-interior.
The close view relies on imported object names containing bancada/workbench and
estante/shelf; failure to find both is reported rather than silently faking it.
"""
from pathlib import Path
import hashlib
import json
import math
import uuid
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / 'assets/environment_3d/workshop_interior/interior_oficina.glb'
OUT = ROOT / 'output/workshop-interior'
OWNER = ROOT / 'ferramentas/workshop_interior/ownership.json'


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    import bpy
    from mathutils import Vector

    owner = json.loads(OWNER.read_text(encoding='utf-8'))
    if (owner.get('asset_id') != 'workshop_interior' or
        owner.get('owner') != 'workshop-shed-approved-follow-on-interior' or
        owner.get('model') != GLB.relative_to(ROOT).as_posix() or
        owner.get('output') != OUT.relative_to(ROOT).as_posix()):
        raise RuntimeError('Unexpected ownership contract')
    if not GLB.is_file():
        raise FileNotFoundError('Build the GLB before rendering: ' + str(GLB))
    if not GLB.resolve().is_relative_to(ROOT.resolve()):
        raise RuntimeError('GLB resolves outside the project')
    if not OUT.resolve().is_relative_to(ROOT.resolve()):
        raise RuntimeError('Output resolves outside the project')
    model_hash = sha256(GLB)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(GLB))
    if 'FINISHED' not in result:
        raise RuntimeError('GLB import failed')
    bpy.context.view_layer.update()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('GLB imported without meshes')

    def bounds(objects):
        pts = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
        lo = Vector([min(p[i] for p in pts) for i in range(3)])
        hi = Vector([max(p[i] for p in pts) for i in range(3)])
        if not all(math.isfinite(v) for p in pts for v in p) or max(hi - lo) <= 0:
            raise RuntimeError('Invalid mesh bounds')
        return pts, lo, hi

    points, lo, hi = bounds(meshes)
    size = max(hi - lo)
    center = (hi + lo) / 2
    # Names are intentionally checked: a guessed crop cannot establish the
    # requested bench-and-shelf view. Match ancestors too for grouped imports.
    def full_name(obj):
        names = []
        while obj:
            names.append(obj.name.lower())
            obj = obj.parent
        return ' '.join(names)
    bench = [o for o in meshes if any(s in full_name(o) for s in ('bancada', 'workbench', 'bench'))]
    shelf = [o for o in meshes if any(s in full_name(o) for s in ('estante', 'shelf', 'shelving', 'prateleira'))]
    if not bench or not shelf:
        raise RuntimeError('Cannot identify both bench and shelf in imported names. '
                           'Bench=%s shelf=%s; mesh names=%s' %
                           (len(bench), len(shelf), [o.name for o in meshes]))
    detail_objects = list({o.name: o for o in bench + shelf}.values())
    detail_points, detail_lo, detail_hi = bounds(detail_objects)
    detail_center = (detail_lo + detail_hi) / 2
    vise = [o for o in meshes if 'morsa' in full_name(o)]
    if not vise:
        raise RuntimeError('Missing authored vise assembly')
    vise_points, vise_lo, vise_hi = bounds(vise)
    vise_center = (vise_lo + vise_hi) / 2

    # Unique per-run output: never overwrite a previous render or another worker.
    OUT.mkdir(parents=True, exist_ok=True)
    run = OUT / ('render-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:12])
    run.mkdir(exist_ok=False)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    if scene.world is None:
        scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.7, 0.75, 0.8, 1)
    bg.inputs['Strength'].default_value = 0.55
    scene.view_settings.view_transform = 'AgX'

    def area(name, offset, energy, width):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = energy * size * size
        data.shape = 'DISK'
        data.size = width * size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset) * size
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    area('Inspection key', (1, -1, 2), 30, 1.5)
    area('Inspection fill', (-1, 0.3, 1.5), 18, 1.5)
    camera_data = bpy.data.cameras.new('Inspection camera')
    camera_data.type = 'ORTHO'
    camera = bpy.data.objects.new('Inspection camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.clip_start = max(size * 0.001, 0.001)
    camera_data.clip_end = size * 30 + 10
    aspect = scene.render.resolution_x / scene.render.resolution_y
    records = []
    # Directions are provisional; inspect the pixels to confirm visibility.
    for name, target, pts, direction in (
        ('geral', center, points, (1, -1, 0.9)),
        ('interior', center, points, (0.05, -1, 0.6)),
        ('bancada_estante', detail_center, detail_points, (0.3, -1, 0.45)),
        ('morsa_detalhe', vise_center, vise_points, (0.6,-1,0.65)),
    ):
        camera.location = target + Vector(direction).normalized() * size * 4
        camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
        inverse = camera.rotation_euler.to_quaternion().inverted()
        projected = [inverse @ (p - target) for p in pts]
        camera_data.ortho_scale = max(2 * max(abs(p.x) for p in projected),
                                      2 * aspect * max(abs(p.y) for p in projected)) * 1.15
        path = run / (name + '.png')
        scene.render.filepath = str(path)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True) or not path.is_file():
            raise RuntimeError('Render failed: ' + str(path))
        records.append({'view': name, 'file': path.relative_to(ROOT).as_posix(),
                        'sha256': sha256(path), 'camera_location': list(camera.location),
                        'target': list(target), 'ortho_scale': camera_data.ortho_scale})
    if sha256(GLB) != model_hash:
        raise RuntimeError('GLB changed during reimport/render; discard these images')
    manifest = {'model': GLB.relative_to(ROOT).as_posix(), 'model_sha256': model_hash,
                'renderer_script': Path(__file__).resolve().relative_to(ROOT).as_posix(),
                'renderer_script_sha256': sha256(Path(__file__).resolve()),
                'renderer': 'Mixar / Cycles', 'application_api_version': bpy.app.version_string,
                'samples': scene.cycles.samples, 'resolution': [1400, 900],
                'bounds_min': list(lo), 'bounds_max': list(hi),
                'bench_objects': [o.name for o in bench],
                'shelf_objects': [o.name for o in shelf], 'images': records,
                'visual_inspection': 'pending; verify framing and visibility'}
    (run / 'render-manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('RENDER_MANIFEST', run / 'render-manifest.json')


if __name__ == '__main__':
    main()
