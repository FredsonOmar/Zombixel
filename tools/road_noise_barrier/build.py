"""Build a staged acoustic screen: mixar -b --python build.py -- --round-a.

Authoring coordinates are metres, Z up; export is glTF Y up. This is a visual
asset, not an acoustic or structural engineering design.
"""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OWNER = 'bus-guardhouse-dock-gantry-continuous'
ASSET = 'road_noise_barrier'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('round_name', choices=('round-a', 'round-b'))
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    claim = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
    if claim.get('asset_id') != ASSET or claim.get('owner') != OWNER or claim.get('status') not in ('reserved', 'delivered_pending_visual_review'):
        raise ValueError('Ownership claim is foreign, released, or not reserved')
    round_name = args.round_name
    output = ROOT / 'output' / 'road-noise-barrier' / round_name / 'barreira_acustica.glb'
    sidecar = output.with_suffix('.asset.json')
    if output.exists() or sidecar.exists():
        raise FileExistsError('Checkpoint exists; refusing to overwrite')

    import bpy
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    def material(name, color, metal, rough):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = (*color, 1)
        shader.inputs['Metallic'].default_value = metal
        shader.inputs['Roughness'].default_value = rough
        return mat

    concrete = material('Concrete footing', (.36, .37, .35), 0, .88)
    steel = material('Galvanized structural steel', (.26, .29, .30), .75, .43)
    panel = material('Opaque acoustic panel', (.39, .43, .40), .20, .70)
    rib = material('Panel ribs and caps', (.24, .29, .27), .55, .53)
    pieces = []

    def box(name, bounds, mat):
        lo, hi = bounds
        center = tuple((lo[i] + hi[i]) / 2 for i in range(3))
        size = tuple(hi[i] - lo[i] for i in range(3))
        bpy.ops.mesh.primitive_cube_add(size=1, location=center)
        obj = bpy.context.object
        obj.name = name
        obj.dimensions = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        obj.data.materials.append(mat)
        pieces.append({'name': name, 'min_xyz_m': list(lo), 'max_xyz_m': list(hi)})

    xs = (-3.6, -1.2, 1.2, 3.6)
    for i, x in enumerate(xs, 1):
        box(f'Footing_{i}', ((x-.30, -.30, 0), (x+.30, .30, .15)), concrete)
        box(f'Base_plate_{i}', ((x-.20, -.20, .15), (x+.20, .20, .20)), steel)
        box(f'Post_{i}', ((x-.12, -.12, .20), (x+.12, .12, 3.0)), steel)
    for i in range(3):
        left, right = xs[i]+.12, xs[i+1]-.12
        box(f'Lower_support_{i+1}', ((left, -.10, .20), (right, .10, .30)), steel)
        box(f'Opaque_panel_{i+1}', ((left, -.08, .30), (right, .08, 2.90)), panel)
        box(f'Top_cap_{i+1}', ((left, -.12, 2.90), (right, .12, 3.0)), rib)
        for j in range(8):
            x = left + (right-left) * (j+0.5)/8
            for side in (-1, 1):
                ya, yb = (-.12, -.08) if side == -1 else (.08, .12)
                box(f'Rib_{i+1}_{j+1}_{"front" if side == -1 else "rear"}',
                    ((x-.025, ya, .30), (x+.025, yb, 2.90)), rib)

    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(output), export_format='GLB', export_yup=True)
    data = output.read_bytes()
    magic, version, length = struct.unpack_from('<4sII', data)
    chunk_len, chunk_type = struct.unpack_from('<I4s', data, 12)
    if magic != b'glTF' or version != 2 or length != len(data) or chunk_type != b'JSON':
        raise ValueError('Invalid exported GLB header')
    gltf = json.loads(data[20:20+chunk_len])
    triangle_count = 0
    for mesh in gltf.get('meshes', []):
        for primitive in mesh['primitives']:
            if primitive.get('mode', 4) != 4:
                raise ValueError('Unexpected non-triangle primitive')
            accessor = primitive.get('indices', primitive['attributes']['POSITION'])
            triangle_count += gltf['accessors'][accessor]['count'] // 3
    record = {
        'id': ASSET, 'owner': OWNER, 'label': 'Barreira acústica rodoviária',
        'round': round_name, 'sha256': digest(output),
        'meshes': len(gltf.get('meshes', [])), 'gltf_mesh_count': len(gltf.get('meshes', [])),
        'triangles': triangle_count, 'materials': [m['name'] for m in gltf.get('materials', [])],
        'sources': [], 'recipe_sha256': digest(Path(__file__)), 'visual_approval': False,
        'method': 'Original scripted local Mixar/bpy box geometry; analytic scalar PBR, no textures',
        'scope': 'Three-bay freestanding screen only; no terrain, road, acoustic simulation or engineering certification',
        'coordinates': 'Authoring XYZ in metres, Z up; glTF exported Y up', 'pieces': pieces,
    }
    with sidecar.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    print(json.dumps({k: record[k] for k in ('sha256', 'recipe_sha256', 'meshes', 'triangles', 'materials')}, indent=2))
    print('Wrote', output, 'and', sidecar)


if __name__ == '__main__':
    main()
