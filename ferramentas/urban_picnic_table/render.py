"""Renderiza o GLB em staging sem alterar ou exportar o modelo.

Executar a partir da raiz do projeto:
"C:/Program Files/Mixar/mixar.exe" -b --factory-startup -t 4 --python-exit-code 5 --python ferramentas/urban_picnic_table/render.py
"""
import hashlib
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / 'output/urban-picnic-table/staging/final-b.glb'
STAGING = MODEL.parent
RENDERS = ROOT / 'output/urban-picnic-table/renders'
MANIFEST = STAGING / 'render-manifest.json'
SCRIPT = Path(__file__).resolve()
RESOLUTION = 1050


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def checkpoint(manifest):
    MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def main():
    if not MODEL.is_file():
        raise FileNotFoundError('GLB em staging inexistente: ' + str(MODEL))
    model_hash, script_hash = sha(MODEL), sha(SCRIPT)
    manifest = {'status': 'in_progress', 'model_sha256': model_hash,
                'script_sha256': script_hash, 'images': []}
    checkpoint(manifest)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(MODEL))
    if sha(MODEL) != model_hash:
        raise RuntimeError('GLB mudou durante a importação')
    bpy.context.view_layer.update()
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    if not meshes:
        raise RuntimeError('GLB não contém malhas')
    points = [obj.matrix_world @ Vector(corner) for obj in meshes for corner in obj.bound_box]
    lo = Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi = Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center, span = (lo + hi) / 2, hi - lo
    size = max(span)
    if not all(math.isfinite(v) and v > 1e-6 for v in span):
        raise RuntimeError('Limites do modelo inválidos')

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = 4
    scene.render.resolution_x = scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.world = bpy.data.worlds.new('Mundo de render')
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes['Background']
    background.inputs['Color'].default_value = (0.16, 0.19, 0.23, 1)
    background.inputs['Strength'].default_value = 0.7
    try:
        scene.view_settings.view_transform = 'AgX'
    except TypeError:
        pass
    for name, direction, strength, width in [
        ('Principal', (4, -6, 8), 2200, 5),
        ('Preenchimento', (-5, -2, 4), 1400, 5),
        ('Recorte', (2, 6, 7), 2600, 4),
    ]:
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = strength * size * size / 25
        data.shape = 'DISK'
        data.size = width * size / 5
        obj = bpy.data.objects.new(name, data)
        scene.collection.objects.link(obj)
        obj.location = center + Vector(direction).normalized() * size * 2
        aim(obj, center)

    camera_data = bpy.data.cameras.new('Câmera de render')
    camera_data.type = 'ORTHO'
    camera = bpy.data.objects.new('Câmera de render', camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    RENDERS.mkdir(parents=True, exist_ok=True)
    # A mesa é longitudinal em X; mirar a junção na extremidade positiva,
    # abaixo do tampo, para mostrar o cavalete sem cortar o contato.
    joint = Vector((center.x + span.x * 0.38,
                    center.y - span.y * 0.15,
                    lo.z + span.z * 0.87))
    views = [
        ('hero', 'Vista principal', (1.5, -2.3, 1.2), center),
        ('reverse', 'Vista reversa', (-1.5, 2.3, 1.0), center),
        ('roof', 'Vista superior', (0.7, -0.9, 3.2), center),
        ('detail', 'Detalhe da junção cavalete e tampo', (1.7, -1.8, -0.2), joint),
    ]
    for view, caption, direction, target in views:
        if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
            raise RuntimeError('Modelo ou script mudou antes de ' + view)
        camera.location = target + Vector(direction).normalized() * size * 4
        aim(camera, target)
        bpy.context.view_layer.update()
        inv = camera.matrix_world.inverted()
        projected = [inv @ p for p in points]
        half = max(max(abs(p.x) for p in projected), max(abs(p.y) for p in projected))
        camera_data.ortho_scale = size * 0.62 if view == 'detail' else max(half * 2 * 1.15, 1e-4)
        camera_data.clip_end = size * 20
        image_path = RENDERS / (view + '.png')
        scene.render.filepath = str(image_path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(image_path), check_existing=False)
        try:
            if tuple(image.size) != (RESOLUTION, RESOLUTION) or len(image.pixels[:]) != RESOLUTION * RESOLUTION * 4:
                raise RuntimeError('Dimensões da imagem decodificada inválidas: ' + view)
        finally:
            bpy.data.images.remove(image)
        if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
            raise RuntimeError('Modelo ou script mudou durante ' + view)
        manifest['images'].append({'view': view, 'file': image_path.relative_to(ROOT).as_posix(),
                                   'sha256': sha(image_path)})
        checkpoint(manifest)
        print('PONTO DE CONTROLE:', caption, flush=True)
    if sha(MODEL) != model_hash or sha(SCRIPT) != script_hash:
        raise RuntimeError('Modelo ou script mudou antes da conclusão')
    manifest['status'] = 'complete'
    checkpoint(manifest)
    print('CONCLUÍDO:', str(MANIFEST), flush=True)


if __name__ == '__main__':
    main()
