"""Freestanding columbarium, authored locally with Mixar/bpy.

Run with Mixar in background: --python build.py -- round-a (or round-b).
Both rounds must be fresh; determinism.json is written once both exist.
"""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output' / 'cemetery-columbarium'
OWNER = 'bus-guardhouse-dock-gantry-continuous'
NAME = 'columbario_alvenaria.glb'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    claim = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
    if (claim.get('asset_id'), claim.get('owner')) != ('cemetery_columbarium', OWNER) or claim.get('status') not in ('reserved', 'delivered_pending_visual_review'):
        raise ValueError('Foreign, released or invalid claim')
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if len(args) != 1 or args[0] not in ('round-a', 'round-b'):
        raise ValueError('Expected -- round-a or -- round-b')
    import bpy
    import bmesh
    model = OUT / args[0] / NAME
    model.parent.mkdir(parents=True, exist_ok=True)
    if model.exists() or model.with_suffix('.asset.json').exists():
        raise FileExistsError('Round must be fresh: ' + str(model))
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    def mat(name, color, roughness):
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*color, 1)
        m.use_nodes = True
        p = m.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value = (*color, 1)
        p.inputs['Roughness'].default_value = roughness
        return m

    masonry = mat('Alvenaria clara', (.55, .53, .48), .9)
    trim = mat('Pedra de base e capeamento', (.43, .42, .39), .86)
    plaque = mat('Placa cega de pedra', (.66, .64, .58), .76)

    def box(name, loc, size, material):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        obj = bpy.context.object
        obj.name = name
        obj.dimensions = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        obj.data.materials.append(material)

    # Source is Z-up, front is negative Y. Back wall plus independent piers
    # and shelves enclose real cavities rather than dark facade rectangles.
    box('Base apoiada no solo', (0, 0, .09), (3.28, .84, .18), trim)
    box('Parede traseira', (0, .265, 1.39), (3.04, .13, 2.42), masonry)
    for i in range(5):
        box('Montante %02d' % (i + 1), (-1.46 + .73*i, -.055, 1.39), (.12, .51, 2.42), masonry)
    for j in range(4):
        for col in range(4):
            box('Prateleira %02d-%02d' % (j + 1, col + 1), (-1.095 + .73*col, -.055, .24 + .75*j), (.61, .51, .12), masonry)
    # Six closed units alternate with six actually open, empty recesses.
    # The plaques sit on the facade in front of the supporting pier/shelf grid.
    for row in range(3):
        for col in range(4):
            if (row + col) % 2 == 0:
                x = -1.095 + .73*col
                z = .615 + .75*row
                box('Placa lisa %d-%d' % (row + 1, col + 1), (x, -.323, z), (.69, .026, .63), plaque)
    box('Capeamento', (0, 0, 2.66), (3.22, .78, .12), trim)

    # Give each face nondegenerate planar UVs before export.
    for obj in (o for o in bpy.context.scene.objects if o.type == 'MESH'):
        mesh = obj.data
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv = mesh.uv_layers.active or mesh.uv_layers.new(name='UVMap')
        for face in mesh.polygons:
            drop = max(range(3), key=lambda i: abs(face.normal[i]))
            axes = [i for i in range(3) if i != drop]
            for li in face.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = (co[axes[0]], co[axes[1]])
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(model), export_format='GLB', export_yup=True, export_apply=True, export_tangents=False)
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    meta = {'id': 'cemetery_columbarium', 'owner': OWNER, 'label': 'Columbário de alvenaria',
            'sha256': sha(model), 'meshes': len(objs),
            'triangles': sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objs),
            'materials': len({m.name for o in objs for m in o.data.materials}), 'sources': [],
            'recipe_sha256': sha(Path(__file__)), 'visual_approval': False,
            'method': 'geometria original local Mixar/bpy; materiais analíticos',
            'scope': 'parede autônoma 4x3, seis nichos vazios recuados e seis placas cegas alternadas, base e capeamento; sem inscrições, urnas, restos ou símbolos'}
    write_json(model.with_suffix('.asset.json'), meta)
    other = OUT / ('round-b' if args[0] == 'round-a' else 'round-a') / NAME
    if other.exists():
        other_meta = json.loads(other.with_suffix('.asset.json').read_text(encoding='utf-8'))
        if other_meta['recipe_sha256'] != sha(Path(__file__)) or other_meta['sha256'] != sha(other):
            raise ValueError('Other round has stale recipe or model')
        a, b = OUT / 'round-a' / NAME, OUT / 'round-b' / NAME
        ha, hb = sha(a), sha(b)
        write_json(OUT / 'determinism.json', {'round_a': ha, 'round_b': hb, 'identical': ha == hb,
                   'dependencies': {p.relative_to(ROOT).as_posix(): sha(p) for p in (Path(__file__), HERE / 'ownership.json')}})
        if ha != hb:
            raise ValueError('Rounds are not byte-identical')
    print('CEMETERY_COLUMBARIUM', json.dumps(meta, ensure_ascii=False))


if __name__ == '__main__':
    main()
