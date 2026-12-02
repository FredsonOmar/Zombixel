"""Render an explicitly selected staging GLB; never writes the model or canonical asset.

Run: mixar.exe -b --factory-startup --python-exit-code 5 --python render.py -- <candidate.glb> <render-new-directory>
Output must be a new render* directory under output/industrial-cylinder-storage-cage.
"""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
REBUILDS = (ROOT / 'output/industrial-cylinder-storage-cage/rebuilds').resolve()
OUTPUT = (ROOT / 'output/industrial-cylinder-storage-cage').resolve()

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    if '--' not in sys.argv or len(sys.argv[sys.argv.index('--') + 1:]) != 2:
        raise ValueError('Provide explicit candidate GLB and new render* output directory after --')
    model, out = [Path(p).resolve() for p in sys.argv[sys.argv.index('--') + 1:]]
    if not model.is_relative_to(REBUILDS) or model.suffix.lower() != '.glb' or not model.is_file():
        raise ValueError('Candidate must be an existing GLB inside rebuilds: ' + str(model))
    if out.parent != OUTPUT or not out.name.startswith('render') or out.exists():
        raise ValueError('Output must be a new render* directory directly inside asset output')
    import bpy
    from mathutils import Vector
    claim = json.loads((ROOT / 'ferramentas/industrial_cylinder_storage_cage/ownership.json').read_text(encoding='utf8'))
    if claim.get('asset_id') != 'industrial_cylinder_storage_cage' or claim.get('owner') != 'workshop-shed-continuous-cylinder-cage':
        raise ValueError('Claim identity mismatch')
    digest = sha(model)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(model))
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not objects:
        raise ValueError('Imported model has no meshes')
    points = [o.matrix_world @ Vector(corner) for o in objects for corner in o.bound_box]
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center = (lo + hi) / 2
    extent = hi - lo
    span = max(extent)
    if span <= 0:
        raise ValueError('Empty bounding box')
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = True
    scene.world.color = (0.22, 0.22, 0.22)
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (0.32, 0.32, 0.32, 1)
    scene.world.node_tree.nodes.get('Background').inputs['Strength'].default_value = 0.7
    def aim(obj, point):
        obj.rotation_euler = (point - obj.location).to_track_quat('-Z', 'Y').to_euler()
    def area(name, direction, energy, size):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = energy
        data.shape = 'DISK'
        data.size = span * size
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction).normalized() * span * 2
        aim(obj, center)
    area('Key', (2, -3, 5), 100 * span * span, 3)
    area('Fill', (-3, -2, 2), 50 * span * span, 3)
    area('Rim', (1, 3, 4), 65 * span * span, 3)
    data = bpy.data.cameras.new('Inspection camera')
    camera = bpy.data.objects.new('Inspection camera', data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    data.type = 'ORTHO'
    # Close-ups are spatial proposals, not claims of detected semantic components.
    views = [
        ('geral', (2, -3, 2), center, span * 1.85),
        ('reverso', (-3, 2, 1.5), center, span * 1.85),
        ('cobertura', (1, -1, 4), center + Vector((0, 0, extent.z * .25)), span * 1.65),
        ('detalhe_grade', (1.2, -3, .45), center + Vector((0, -extent.y * .35, 0)), span * .85),
        ('apoio', (2, -3, 1), Vector((lo.x + extent.x * .2, lo.y + extent.y * .2, lo.z + extent.z * .12)), span * .65),
    ]
    out.mkdir(parents=True, exist_ok=False)
    images = []
    for name, direction, target, scale in views:
        camera.location = target + Vector(direction).normalized() * span * 4
        aim(camera, target)
        data.ortho_scale = scale
        scene.render.filepath = str(out / (name + '.png'))
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(scene.render.filepath, check_existing=False)
        pixels = image.pixels[:]
        alpha = pixels[3::4]
        occupied = sum(a > .01 for a in alpha)
        if occupied == 0:
            raise RuntimeError('Empty transparent render: ' + name)
        images.append({'name': name, 'file': name + '.png', 'sha256': sha(out / (name + '.png')), 'nontransparent_pixels': occupied, 'target': list(target), 'direction': list(direction), 'orthographic_scale': scale})
        bpy.data.images.remove(image)
    if sha(model) != digest:
        raise RuntimeError('Candidate changed during render; outputs invalid')
    report = {'model': str(model), 'model_sha256': digest, 'render_script_sha256': sha(Path(__file__)), 'bounds_min': list(lo), 'bounds_max': list(hi), 'renderer': bpy.app.version_string, 'images': images, 'note': 'Pixel occupancy checked; visual inspection of every view remains mandatory.'}
    (out / 'render-manifest.json').write_text(json.dumps(report, indent=2), encoding='utf8')
    print('RENDER_MANIFEST', out / 'render-manifest.json')

if __name__ == '__main__':
    main()
