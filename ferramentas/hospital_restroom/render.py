"""Mixar inspection of the audited exported GLB; never edits the model.

Run from the project root:
"C:/Program Files/Mixar/mixar.exe" -b --factory-startup --python-exit-code 5 --python ferramentas/hospital_restroom/render.py

Requires output/hospital-restroom/validation.json from test_assets.py with
status PASS for the exact current model hash and path. Inspect every image:
these automatically framed cameras do not prove visibility or aesthetic quality.
"""
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'assets/environment_3d/hospital_restroom/hospital_restroom.glb'
REPORT = ROOT / 'output/hospital-restroom/validation.json'
OUT = ROOT / 'output/hospital-restroom/renders'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit_gate():
    if not MODEL.is_file() or not REPORT.is_file():
        raise RuntimeError('Render blocked: final GLB and validation.json with PASS are required')
    report = json.loads(REPORT.read_text(encoding='utf-8'))
    digest = sha(MODEL)
    if report.get('status') != 'PASS' or report.get('sha256') != digest:
        raise RuntimeError('Render blocked: audit is not PASS for current GLB SHA-256')
    if Path(report.get('asset', '')).resolve() != MODEL.resolve():
        raise RuntimeError('Render blocked: audit does not identify the final GLB path')
    checks = report.get('checks')
    if not checks or not all(c.get('passed') is True for c in checks):
        raise RuntimeError('Render blocked: missing or failing audit checks')
    return digest, sha(REPORT)


def main():
    digest, audit_hash = audit_gate()  # Never start import or render without final audit.
    import bpy
    from mathutils import Vector

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('Imported GLB has no mesh objects')
    bpy.context.view_layer.update()

    def bounds(objects):
        points = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
        lo = Vector([min(p[i] for p in points) for i in range(3)])
        hi = Vector([max(p[i] for p in points) for i in range(3)])
        return lo, hi, points

    lo, hi, points = bounds(meshes)
    center = (lo + hi) / 2
    extent = max(hi - lo)
    if not math.isfinite(extent) or extent <= 0:
        raise RuntimeError('Invalid imported bounds')

    def select(terms):
        return [o for o in meshes if any(t in o.name.casefold() for t in terms)]

    sinks = select(('sink bowl', 'sink_bowl', 'lavatório bacia', 'lavatorio bacia', 'bacia lavatorio', 'bacia lavatório', 'cuba', 'lavatorio bowl'))
    toilets = select(('toilet bowl', 'toilet_bowl', 'vaso bacia', 'bacia vaso', 'vaso_bacia', 'bacia_vaso', 'vaso bowl'))
    if len(sinks) != 2 or len(toilets) != 2:
        raise RuntimeError('Cannot identify two sink bowls and two toilet bowls by imported name')

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1400
    scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.57, .65, .74, 1)
    bg.inputs['Strength'].default_value = .45
    scene.view_settings.view_transform = 'AgX'

    def light(name, direction, energy, size):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = energy
        data.shape = 'DISK'
        data.size = size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction) * extent
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light('inspection key', (0, -1.1, 1.6), 1100, extent * 1.2)
    light('inspection fill', (-1, -.3, 1.2), 450, extent)
    cd = bpy.data.cameras.new('inspection camera')
    cam = bpy.data.objects.new('inspection camera', cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cd.type = 'ORTHO'
    aspect = scene.render.resolution_x / scene.render.resolution_y

    def setup(target, direction, framed_points, margin):
        cam.location = target + Vector(direction).normalized() * extent * 3
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        inv = cam.rotation_euler.to_quaternion().inverted()
        projected = [inv @ (p - target) for p in framed_points]
        cd.ortho_scale = max(2 * max(abs(p.x) for p in projected),
                             2 * aspect * max(abs(p.y) for p in projected)) * margin
        cd.clip_end = extent * 20

    slo, shi, sp = bounds(sinks)
    sink_assembly = select(('sink bowl', 'countertop', 'faucet', 'mirror', 'dispenser', 'counter leg', 'sink waste'))
    alo, ahi, ap = bounds(sink_assembly)
    tlo, thi, tp = bounds(toilets)
    # Focus the open stall's actual bowl and cistern, not both stalls combined.
    open_fixture = [o for o in meshes if o.name.casefold().startswith(('toilet bowl 2', 'toilet_2_cistern'))]
    if len(open_fixture) < 3:
        raise RuntimeError('Cannot identify the open stall bowl and cistern')
    olo, ohi, op = bounds(open_fixture)
    # Elevated frontal camera stays outside the room; pixels still require inspection.
    views = [
        ('conjunto', center, (1.2, -1.7, 1.3), points, 1.15),
        ('angulo_aberto', center, (-1.2, -1.8, 1.05), points, 1.15),
        ('lavatorios', (alo + ahi) / 2, (0.6, -1.7, 1.0), ap, 1.12),
        ('cabine', (olo + ohi) / 2, (0, -1.0, 2.5), op, 2.4),
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    for name, target, direction, framed_points, margin in views:
        if sha(MODEL) != digest or sha(REPORT) != audit_hash:
            raise RuntimeError('Model or audit changed during render; results are not valid')
        setup(target, direction, framed_points, margin)
        path = OUT / (name + '.png')
        scene.render.filepath = str(path)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True) or not path.is_file():
            raise RuntimeError('Render failed: ' + name)
        records.append({'view': name, 'file': path.relative_to(ROOT).as_posix(),
                        'sha256': sha(path), 'camera_xyz': list(cam.location),
                        'target_xyz': list(target), 'ortho_scale': cd.ortho_scale})
    if sha(MODEL) != digest or sha(REPORT) != audit_hash:
        raise RuntimeError('Model or audit changed during render; manifest not written')
    manifest = {'model': MODEL.relative_to(ROOT).as_posix(), 'model_sha256': digest,
                'validation': REPORT.relative_to(ROOT).as_posix(), 'validation_sha256': audit_hash,
                'renderer': 'Mixar / Cycles', 'imported_meshes': len(meshes),
                'bounds_mixar_xyz': [list(lo), list(hi)], 'images': records,
                'visual_inspection': 'pending; verify framing and wall occlusion for each view'}
    (OUT / 'render-manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('RENDER COMPLETE', digest, flush=True)


if __name__ == '__main__':
    main()
