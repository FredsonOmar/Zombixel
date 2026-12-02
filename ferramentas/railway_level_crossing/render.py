"""Reimport the GLB for inspection. Run from the repository root:

"C:/Program Files/Mixar/mixar.exe" -b --factory-startup --threads 4 --python-exit-code 1 --python ferramentas/railway_level_crossing/render.py
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'output/railway-level-crossing/round-a/passagem_nivel.glb'
OUTPUT = ROOT / 'output/railway-level-crossing'
OUT = OUTPUT / 'renders'
WIDTH, HEIGHT = 1200, 820


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def mesh_corners(objects):
    return [obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box]


def main():
    if not MODEL.is_file():
        raise FileNotFoundError('Missing model: ' + str(MODEL))
    model_hash, script_hash = sha256(MODEL), sha256(Path(__file__))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.import_scene.gltf(filepath=str(MODEL))
    if 'FINISHED' not in result:
        raise RuntimeError('GLB import failed: ' + str(result))
    bpy.context.view_layer.update()
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    points = mesh_corners(meshes)
    if not points or not all(math.isfinite(v) for p in points for v in p):
        raise RuntimeError('Empty or non-finite mesh bounds')
    lo = Vector([min(p[i] for p in points) for i in range(3)])
    hi = Vector([max(p[i] for p in points) for i in range(3)])
    center, size = (lo + hi) / 2, hi - lo
    span = max(size)
    if span <= 0 or size.z <= 0:
        raise RuntimeError('Degenerate model bounds')

    scene = bpy.context.scene
    try:
        scene.render.engine = 'BLENDER_EEVEE'
    except TypeError:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    if not hasattr(scene, 'eevee') or not hasattr(scene.eevee, 'taa_render_samples'):
        raise RuntimeError('Cannot set EEVEE render samples on this Blender version')
    scene.eevee.taa_render_samples = 32
    if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'use_gtao'):
        scene.eevee.use_gtao = True
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    for transform in ('AgX', 'Filmic'):
        try:
            scene.view_settings.view_transform = transform
            break
        except TypeError:
            continue
    scene.view_settings.exposure = 0.5
    scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get('Background')
    background.inputs['Color'].default_value = (0.55, 0.60, 0.66, 1)
    background.inputs['Strength'].default_value = 0.65

    bpy.ops.mesh.primitive_plane_add(size=span * 40, location=(center.x, center.y, lo.z - span * 0.003))
    ground = bpy.data.materials.new('Inspection ground')
    ground.diffuse_color = (0.65, 0.66, 0.65, 1)
    bpy.context.object.data.materials.append(ground)

    def light(direction, energy, light_size):
        data = bpy.data.lights.new('Inspection light', 'AREA')
        data.energy = energy * span * span
        data.shape = 'DISK'
        data.size = light_size * span
        obj = bpy.data.objects.new('Inspection light', data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction) * span
        obj.rotation_euler = (center - obj.location).to_track_quat('-Z', 'Y').to_euler()

    light((-1, -1.5, 2), 100, 1.5)
    light((1.5, 0.3, 1.5), 70, 1.2)
    light((-0.3, 1.5, 2), 80, 1.3)
    camera_data = bpy.data.cameras.new('Inspection camera')
    camera_data.type = 'ORTHO'
    camera_data.clip_end = max(200, span * 30)
    camera = bpy.data.objects.new('Inspection camera', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera

    # Opposing oblique views and a near-vertical view of the whole crossing.
    front = Vector((1.0, -1.2, 0.95))
    # Unequal opposing angle reveals depth rather than duplicating the
    # composition's 180-degree rotational symmetry.
    rear = Vector((-1.1, 0.6, 0.65))
    # Prefer explicitly named rail joints; a central crossing fallback is
    # disclosed, since naming alone cannot prove that a joint is visible.
    words = ('joint', 'junta', 'emenda', 'splice', 'fishplate', 'tala')
    candidates = [o for o in meshes if any(w in (o.name + ' ' + o.data.name).lower() for w in words)]
    if candidates:
        def score(obj):
            p = sum(mesh_corners([obj]), Vector()) / 8
            return (p - center).length
        selected = min(candidates, key=score)
        detail_target = sum(mesh_corners([selected]), Vector()) / 8
        detail_method = 'named joint candidate: ' + selected.name
    else:
        detail_target = Vector((center.x, center.y, lo.z + size.z * 0.08))
        detail_method = 'central crossing fallback; joint visibility requires visual review'
    # Freeze a lower joint envelope containing gate B footing/post, adjacent
    # rail, paving and flangeway. Do not aim at the whole model's centre,
    # where the raised arm can occlude the inspection region.
    detail_points = [Vector((x,y,z)) for x in (.5,3.4) for y in (-2.7,-.85) for z in (.15,1.42)]
    detail_target = Vector((1.95,-1.775,.785))
    detail_method = 'lower gate B footing/post and adjacent right rail/paving/gap; fixed authored Z-up envelope'
    views = [('front', front, center, points), ('rear', rear, center, points),
             ('top', Vector((0.12, -0.18, 1)), center, points),
             ('detail', Vector((1, -1, 1.2)), detail_target, detail_points)]
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = OUTPUT / 'render-manifest.json'
    report = {'status': 'partial', 'model': relative(MODEL), 'model_sha256': model_hash,
              'render_script': relative(Path(__file__)), 'render_script_sha256': script_hash,
              'renderer': 'Mixar / ' + scene.render.engine, 'resolution': [WIDTH, HEIGHT],
              'detail_target_method': detail_method,
              'view_convention': 'opposing oblique views, elevated top, and joint candidate closeup',
              'threads': scene.render.threads, 'samples': scene.eevee.taa_render_samples, 'images': []}

    def checkpoint():
        manifest.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    checkpoint()
    for name, direction, target, framed_points in views:
        direction.normalize()
        camera.location = target + direction * max(span * 4, 20)
        camera.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
        if framed_points is not None:
            inverse = camera.rotation_euler.to_matrix().transposed()
            projected = [inverse @ (p - target) for p in framed_points]
            camera_data.ortho_scale = max(2 * max(abs(p.x) for p in projected),
                                          2 * max(abs(p.y) for p in projected) * WIDTH / HEIGHT) * 1.18
        else:
            camera_data.ortho_scale = max(size.z * 0.55, span * 0.22)
        camera_data.ortho_scale = max(camera_data.ortho_scale, span * 0.01)
        path = OUT / (name + '.png')
        path.unlink(missing_ok=True)
        scene.render.filepath = str(path)
        result = bpy.ops.render.render(write_still=True, scene=scene.name)
        if 'FINISHED' not in result or not path.is_file():
            raise RuntimeError('Render failed: ' + name)
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            if tuple(image.size) != (WIDTH, HEIGHT) or len(image.pixels[:]) != WIDTH * HEIGHT * 4:
                raise RuntimeError('Image decode/dimensions failed: ' + name)
        finally:
            bpy.data.images.remove(image)
        if sha256(MODEL) != model_hash or sha256(Path(__file__)) != script_hash:
            raise RuntimeError('Model or render script changed during rendering')
        report['images'].append({'view': name, 'file': relative(path), 'sha256': sha256(path)})
        checkpoint()
    report['status'] = 'complete'
    checkpoint()
    print('RENDER_OK', model_hash, scene.render.engine, flush=True)


if __name__ == '__main__':
    main()
