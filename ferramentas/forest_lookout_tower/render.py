"""Render the staged GLB after a clean reimport in Mixar.

Run: mixar --background --python-exit-code 1 --python ferramentas/bicycle_parking_shelter/render.py
Existing views are reused only when the source, this script, and image hashes match.
"""
import hashlib
import json
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'output' / 'forest-lookout-tower' / 'candidate.glb'
OUT = SOURCE.parent
REPORT = OUT / 'render-report.json'
NAMES = ('entire', 'opposite', 'top', 'detail')


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError('Candidate GLB not found: ' + str(SOURCE))
    source_hash = sha256(SOURCE)
    script_hash = sha256(Path(__file__))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE))
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    if not meshes:
        raise RuntimeError('Reimported GLB contains no mesh objects')
    bpy.context.view_layer.update()
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center = (lo + hi) / 2
    span = max(hi - lo)
    if span <= 0:
        raise RuntimeError('Reimported GLB has empty bounds')

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.render.resolution_x = scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('Preview World')
    scene.world.color = (0.25, 0.25, 0.25)

    bpy.ops.mesh.primitive_plane_add(size=span * 20, location=(center.x, center.y, lo.z - span * 0.003))
    floor = bpy.context.object
    floor.name = 'Presentation floor'
    material = bpy.data.materials.new('Presentation floor')
    material.diffuse_color = (0.32, 0.32, 0.32, 1)
    floor.data.materials.append(material)

    def area(offset, energy, size):
        data = bpy.data.lights.new('Preview light', 'AREA')
        data.energy = energy * span * span
        data.shape = 'DISK'
        data.size = span * size
        obj = bpy.data.objects.new('Preview light', data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset) * span
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    area((1, -2, 3), 90, 2)
    area((-2, -0.5, 2), 45, 2)
    area((0, 2, 3), 65, 1.5)
    camera_data = bpy.data.cameras.new('Preview camera')
    camera = bpy.data.objects.new('Preview camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.type = 'ORTHO'

    previous = {}
    if REPORT.is_file():
        try:
            previous = json.loads(REPORT.read_text(encoding='utf-8'))
        except (ValueError, OSError):
            pass
    if previous.get('source_sha256') != source_hash or previous.get('script_sha256') != script_hash:
        previous = {}
    images = {}
    for name, image_hash in previous.get('images', {}).items():
        path = OUT / (name + '.png')
        if name in NAMES and isinstance(image_hash, str) and path.is_file() and sha256(path) == image_hash:
            images[name] = image_hash

    report = {'source': str(SOURCE), 'source_sha256': source_hash,
              'script_sha256': script_hash, 'bounds_min': list(lo),
              'bounds_max': list(hi), 'mesh_objects': len(meshes), 'images': images}

    def save_report():
        if sha256(SOURCE) != source_hash:
            raise RuntimeError('Candidate GLB changed during rendering; report not updated')
        temp = REPORT.with_suffix('.json.tmp')
        temp.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        temp.replace(REPORT)

    # Orthographic scale is derived from projected bounds, not assumed dimensions.
    def render(name, direction, detail=False):
        if name in images:
            print('REUSE', name, flush=True)
            return
        direction = Vector(direction).normalized()
        camera.location = center + direction * span * 4
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        rotation = camera.rotation_euler.to_matrix().transposed()
        projected = [rotation @ (point - center) for point in points]
        width = max(p.x for p in projected) - min(p.x for p in projected)
        height = max(p.y for p in projected) - min(p.y for p in projected)
        offset = Vector(((max(p.x for p in projected)+min(p.x for p in projected))/2, (max(p.y for p in projected)+min(p.y for p in projected))/2, 0))
        camera.location += rotation.transposed() @ offset
        camera_data.ortho_scale = max(width, height) * (0.62 if detail else 1.18)
        scene.render.filepath = str(OUT / (name + '.png'))
        print('RENDER CALL', repr(bpy.ops.render.render), scene.render.engine, scene.name, scene.render.filepath, flush=True)
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        print('RENDER RETURN', repr(result), flush=True)
        if 'FINISHED' not in result:
            raise RuntimeError('Render operator failed: ' + repr(result))
        if sha256(SOURCE) != source_hash:
            raise RuntimeError('Candidate GLB changed during rendering')
        images[name] = sha256(OUT / (name + '.png'))
        save_report()
        print('RENDERED', name, images[name], flush=True)

    # Write a current partial manifest even if a later render is interrupted.
    save_report()
    render('entire', (1, -2, 1.25))
    render('opposite', (-1, 2, 1.25))
    render('top', (0, 0, 1))
    render('detail', (1, -1.5, 2), detail=True)
    print('RENDER_REPORT', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
