"""Render four inspection views of an explicitly supplied staged GLB in Mixar.

Run: mixar.exe -b --factory-startup --threads 4 --python-exit-code 5
     --python ferramentas/public_notice_board/render.py -- --glb PATH
The GLB and all outputs must be within output/public-notice-board.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = (ROOT / 'output/public-notice-board').resolve()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def within(path):
    path = path.resolve()
    if path != OUT and OUT not in path.parents:
        raise ValueError('Path must be inside ' + str(OUT) + ': ' + str(path))
    return path


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument('--glb', required=True, help='Staged candidate GLB')
    parser.add_argument('--qa', required=True, help='Passing QA JSON tied to the GLB SHA256')
    parser.add_argument('--renders', default=str(OUT / 'renders'), help='Owned output directory')
    opt = parser.parse_args(args)
    glb = within(Path(opt.glb))
    qa = within(Path(opt.qa))
    renders = within(Path(opt.renders))
    if glb.suffix.lower() != '.glb' or not glb.is_file():
        raise ValueError('Candidate GLB not found: ' + str(glb))
    if renders == OUT or renders == glb or renders.is_file():
        raise ValueError('Render directory must be a dedicated directory under ' + str(OUT))
    digest = sha(glb)
    script_digest = sha(Path(__file__))
    qa_digest = sha(qa)
    receipt = json.loads(qa.read_text(encoding='utf-8'))
    if receipt.get('passed') is not True or receipt.get('sha256') != digest:
        raise ValueError('QA must pass and identify this exact GLB SHA256')
    qa_script = ROOT / 'ferramentas/public_notice_board/test_geometry.py'
    if receipt.get('script_sha256') != sha(qa_script):
        raise ValueError('QA script changed since the report')
    dependencies = receipt.get('dependency_hashes')
    if not isinstance(dependencies, dict) or not dependencies:
        raise ValueError('QA dependency hashes missing')
    for name, expected in dependencies.items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file() or sha(path) != expected:
            raise ValueError('QA dependency changed: ' + name)
    if renders.exists() and any(renders.iterdir()):
        raise FileExistsError('Render directory must be empty')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    if not objs:
        raise RuntimeError('GLB imported without meshes')
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center = (lo + hi) / 2
    extent = max(hi - lo)
    if extent <= 0:
        raise RuntimeError('Degenerate model bounds')
    print('IMPORTED_BOUNDS', tuple(lo), tuple(hi), flush=True)
    print('IMPORTED_MESHES', [o.name for o in objs], flush=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x = scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.38, .40, .43, 1)
    bg.inputs['Strength'].default_value = .65
    bpy.ops.mesh.primitive_plane_add(size=max(100, extent * 20), location=(center.x, center.y, lo.z - .01))
    ground = bpy.context.object
    mat = bpy.data.materials.new('Inspection ground')
    mat.diffuse_color = (.31, .32, .33, 1)
    ground.data.materials.append(mat)

    def light(offset, power, size):
        bpy.ops.object.light_add(type='AREA', location=center + Vector(offset) * extent)
        ob = bpy.context.object
        ob.data.energy = power * max(extent * extent / 16, .25)
        ob.data.shape = 'DISK'
        ob.data.size = size * extent / 4
        ob.rotation_euler = (center - ob.location).to_track_quat('-Z', 'Y').to_euler()

    light((.5, -1.5, 2.2), 1500, 7)
    light((-1.5, .25, 1.5), 1100, 6)
    light((.75, 1.75, 1.75), 1500, 6)
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    scene.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.clip_end = max(200, extent * 20)
    renders.mkdir(parents=True, exist_ok=True)
    records = []

    def render(name, direction, framed):
        if sha(glb) != digest or sha(Path(__file__)) != script_digest or sha(qa) != qa_digest:
            raise RuntimeError('Candidate, QA or render recipe changed during capture')
        local_lo = Vector(tuple(min(p[i] for p in framed) for i in range(3)))
        local_hi = Vector(tuple(max(p[i] for p in framed) for i in range(3)))
        target = (local_lo + local_hi) / 2
        cam.location = target + Vector(direction).normalized() * max(extent * 3, 5)
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        projected = [cam.matrix_world.inverted() @ p for p in framed]
        minx, maxx = min(p.x for p in projected), max(p.x for p in projected)
        miny, maxy = min(p.y for p in projected), max(p.y for p in projected)
        cam.location += cam.rotation_euler.to_matrix() @ Vector(((minx + maxx)/2, (miny + maxy)/2, 0))
        cam.data.ortho_scale = max(maxx - minx, maxy - miny) * 1.20
        path = within(renders / (name + '.png'))
        scene.render.filepath = str(path)
        if bpy.ops.render.render(write_still=True, scene=scene.name) != {'FINISHED'}:
            raise RuntimeError('Render failed: ' + name)
        image = bpy.data.images.load(str(path), check_existing=False)
        if tuple(image.size) != (1000, 1000) or not len(image.pixels):
            raise RuntimeError('Invalid image: ' + str(path))
        pixels = list(image.pixels[::400])
        if not pixels or max(pixels) - min(pixels) < .01:
            raise RuntimeError('Image has no measurable color variation: ' + str(path))
        bpy.data.images.remove(image)
        records.append({'view': name, 'path': path.relative_to(ROOT).as_posix(),
                        'sha256': sha(path), 'glb_sha256': digest,
                        'render_script_sha256': script_digest,
                        'qa_sha256': qa_digest,
                        'renderer': 'Mixar ' + scene.render.engine, 'samples': 32,
                        'resolution': [1000, 1000], 'camera': {'position': list(cam.location),
                        'target_before_framing': list(target), 'direction': list(direction),
                        'ortho_scale': cam.data.ortho_scale}, 'inspection_only': True})

    for name, direction in [('geral', (2, -8, 3)), ('oposto', (-2, 8, 2)),
                            ('elevado', (3, -5, 7))]:
        render(name, direction, points)
    # Frame one lower corner, including leg, basin bottom and adjacent walls.
    span = hi - lo
    detail = [Vector((x, y, z)) for x in (lo.x, lo.x + span.x * .36)
              for y in (lo.y, lo.y + span.y * .48)
              for z in (lo.z + span.z * .30, lo.z + span.z * .60)]
    render('junta', (-6, -8, 4), detail)
    if sha(glb) != digest or sha(Path(__file__)) != script_digest or sha(qa) != qa_digest:
        raise RuntimeError('Candidate, QA or render recipe changed during capture')
    manifest = within(renders / 'renders.json')
    manifest.write_text(json.dumps(records, indent=2) + '\n', encoding='utf-8')
    print('RENDER_OK', len(records), digest, scene.render.engine, flush=True)


if __name__ == '__main__':
    main()
