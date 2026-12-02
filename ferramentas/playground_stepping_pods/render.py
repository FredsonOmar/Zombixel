"""Reimport staged GLB and render inspection views in Mixar/Blender."""
from pathlib import Path
import hashlib
import json
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'output/playground-stepping-pods'
GLB = OUT / 'corrected.glb'
RENDERS = OUT / 'renders'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    digest = sha(GLB)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(GLB))
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    assert objs, 'GLB imported without meshes'
    bpy.context.view_layer.update()
    points = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center = (lo + hi) / 2
    extent = max(hi - lo)
    print('IMPORTED_MESHES', [(o.name, tuple(round(v, 3) for v in o.matrix_world.translation)) for o in objs], flush=True)
    scene = bpy.context.scene
    try:
        scene.render.engine = 'BLENDER_EEVEE'
    except TypeError:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples'):
        scene.eevee.taa_render_samples = 32
    elif hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_samples'):
        scene.eevee.taa_samples = 32
    else:
        raise RuntimeError('Cannot set EEVEE samples to 32')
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
    views = [('geral', (6, -8, 6)), ('oposto', (-7, 8, 3)), ('elevado', (3, -4, 10))]
    RENDERS.mkdir(parents=True, exist_ok=True)
    records = []
    def render(name, direction, framed):
        assert sha(GLB) == digest, 'candidate changed during render'
        local_lo = Vector(tuple(min(p[i] for p in framed) for i in range(3)))
        local_hi = Vector(tuple(max(p[i] for p in framed) for i in range(3)))
        target = (local_lo + local_hi) / 2
        cam.location = target + Vector(direction).normalized() * max(extent * 3, 5)
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        projected = [cam.matrix_world.inverted() @ p for p in framed]
        minx, maxx = min(p.x for p in projected), max(p.x for p in projected)
        miny, maxy = min(p.y for p in projected), max(p.y for p in projected)
        # Shift the camera parallel to its image plane for exact projected centering.
        cam.location += cam.rotation_euler.to_matrix() @ Vector(((minx + maxx)/2, (miny + maxy)/2, 0))
        cam.data.ortho_scale = max(maxx - minx, maxy - miny) * 1.20
        path = RENDERS / (name + '.png')
        scene.render.filepath = str(path)
        assert bpy.ops.render.render(write_still=True, scene=scene.name) == {'FINISHED'}
        image = bpy.data.images.load(str(path), check_existing=False)
        assert tuple(image.size) == (1000, 1000) and len(image.pixels) > 0
        bpy.data.images.remove(image)
        records.append({'view': name, 'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path), 'glb_sha256': digest, 'render_script_sha256': sha(Path(__file__)), 'renderer': 'Mixar ' + scene.render.engine, 'samples': 32, 'resolution': [1000, 1000], 'camera': {'position': list(cam.location), 'target_before_framing': list(target), 'direction': list(direction), 'ortho_scale': cam.data.ortho_scale}, 'inspection_only': True})
        (RENDERS / 'renders.json').write_text(json.dumps(records, indent=2) + '\n', encoding='utf-8')
    for name, direction in views:
        render(name, direction, points)
    # Select one pod by the horizontal position of the first top/platform mesh;
    # include all meshes centered around it, so top, stem and pad are visible.
    tops = [o for o in objs if any(k in o.name.lower() for k in ('top', 'pod', 'platform', 'step', 'plataforma'))]
    assert tops, 'No identifiable pod top; inspect imported names before choosing detail'
    def obj_center(o):
        corners = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return sum(corners, Vector()) / len(corners)
    chosen = tops[0]
    c = obj_center(chosen)
    top_points = [chosen.matrix_world @ Vector(x) for x in chosen.bound_box]
    radius = max(max(p.x for p in top_points)-min(p.x for p in top_points), max(p.y for p in top_points)-min(p.y for p in top_points)) * .8
    detail = [o for o in objs if (Vector((obj_center(o).x-c.x, obj_center(o).y-c.y, 0))).length <= radius]
    detail_points = [o.matrix_world @ Vector(x) for o in detail for x in o.bound_box]
    print('DETAIL_OBJECTS', [o.name for o in detail], flush=True)
    # Isolate this pod so its neighboring top cannot obscure the support joint.
    for ob in objs:
        ob.hide_render = ob not in detail
    render('junta', (3, -4, 2), detail_points)
    records[-1]['isolated_objects'] = [o.name for o in detail]
    records[-1]['other_imported_meshes_hidden'] = True
    (RENDERS / 'renders.json').write_text(json.dumps(records, indent=2) + '\n', encoding='utf-8')
    assert sha(GLB) == digest
    print('RENDER_OK', len(records), digest, scene.render.engine, flush=True)

if __name__ == '__main__':
    main()
