"""Headless inspection renders of the staged GLB; never overwrites attempts.

Run: mixar.exe -b --factory-startup --python-exit-code 5 --python ferramentas/small_concrete_casemate/render.py
The input is fixed. Images and manifest are written under a fresh render-* folder.
"""
import hashlib
import json
import math
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'output' / 'small-concrete-casemate' / 'casemate_a.glb'
OUT = MODEL.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    # No creation or overwrite on missing model.
    if not MODEL.is_file():
        raise FileNotFoundError('Required staged GLB missing: ' + str(MODEL))
    import bpy
    from mathutils import Vector

    source_hash = sha(MODEL)
    attempt = OUT / ('render-' + uuid.uuid4().hex)
    attempt.mkdir(exist_ok=False)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not meshes:
        raise RuntimeError('Imported GLB contains no mesh objects')
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    size = hi - lo
    center = (lo + hi) / 2
    radius = max(size.length / 2, 0.01)
    scene = bpy.context.scene
    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    except TypeError:
        scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 1100
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = True
    scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.85, 1.0, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.8
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'

    def aim(obj, target):
        obj.rotation_euler = (target - obj.location).to_track_quat('-Z', 'Y').to_euler()

    def area(name, offset, power, width):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = power * radius * radius * 0.08
        data.shape = 'DISK'
        data.size = width * radius
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(offset) * radius
        aim(obj, center)

    area('Key front', (1, -3, 5), 850, 4)
    area('Fill rear', (-2, 3, 3), 650, 4)
    area('Fill front', (-3, -4, 2), 500, 4)
    cam_data = bpy.data.cameras.new('Inspection camera')
    cam = bpy.data.objects.new('Inspection camera', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = 'ORTHO'
    cam_data.clip_start = max(radius * 0.001, 0.001)
    cam_data.clip_end = radius * 50 + 10
    # Detail is a frontal close-up: includes the entire vertical envelope,
    # including floor and roof, while cropping the sides if necessary.
    views = {
        'whole': ((1.9, -3.5, 2.1), center, radius * 2.9),
        'opposite': ((-1.9, 3.5, 2.1), center, radius * 2.9),
        'top': ((0.9, -1.0, 5), center, max(size.x, size.y) * 1.42),
        'detail': ((0, -5, 0.15), center, max(size.z * 1.32, size.x * 0.60)),
    }
    images = {}
    for name, (direction, target, scale) in views.items():
        cam.location = target + Vector(direction).normalized() * radius * 6
        aim(cam, target)
        cam_data.ortho_scale = max(scale, 0.01)
        path = attempt / (name + '.png')
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        # Blender's decoder loads the complete raster, not only its header.
        image = bpy.data.images.load(str(path), check_existing=False)
        try:
            w, h = image.size
            pixels = list(image.pixels[:])
            if (w, h) != (1100, 1100) or len(pixels) != w * h * 4:
                raise RuntimeError('Incomplete PNG decode: ' + str(path))
            visible = 0
            min_rgb, max_rgb = 1.0, 0.0
            for i in range(0, len(pixels), 4):
                if pixels[i + 3] > 0.01:
                    visible += 1
                    min_rgb = min(min_rgb, *pixels[i:i+3])
                    max_rgb = max(max_rgb, *pixels[i:i+3])
            if visible < w * h * 0.001 or max_rgb - min_rgb < 0.03:
                raise RuntimeError('PNG is transparent or lacks visible variation: ' + str(path))
            images[name] = {'file': path.name, 'sha256': sha(path), 'width': w, 'height': h,
                            'visible_pixels': visible, 'rgb_min': min_rgb, 'rgb_max': max_rgb,
                            'camera_position': list(cam.location), 'target': list(target), 'ortho_scale': cam_data.ortho_scale}
        finally:
            bpy.data.images.remove(image)
    if sha(MODEL) != source_hash:
        raise RuntimeError('GLB changed during rendering; captures not valid')
    manifest = {'model': str(MODEL), 'model_sha256': source_hash, 'renderer_sha256': sha(Path(__file__)),
                'engine': scene.render.engine, 'bounds_min': list(lo), 'bounds_max': list(hi),
                'images': images, 'visual_inspection': 'pending human/agent review'}
    (attempt / 'manifest.json').write_text(json.dumps(manifest, indent=2, allow_nan=False), encoding='utf-8')
    print('RENDER_MANIFEST', attempt / 'manifest.json')


if __name__ == '__main__':
    main()
