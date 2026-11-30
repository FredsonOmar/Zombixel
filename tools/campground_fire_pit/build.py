"""Original static campground fire pit: local solids; fresh owned staging only."""
from pathlib import Path
import hashlib, json, math, struct, sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/campground-fire-pit/staging').resolve()
DEFAULT = STAGING / 'authoring-01'
ASSET = 'campground_fire_pit'
OWNER = 'water-tower-footbridge-continuous-structures'


def claim():
    a, p = [json.loads((HERE / name).read_text(encoding='utf8')) for name in ('ownership.json', 'production.json')]
    if not (a.get('asset_id') == ASSET == p.get('asset_id') and a.get('owner') == OWNER == p.get('owner') and a.get('token') and a.get('token') == p.get('claim_token') and a.get('status') in ('reserved', 'published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']


def prism(name, polygon, z0, z1, material):
    n = len(polygon)
    vertices = [[x, y, z] for z in (z0, z1) for x, y in polygon]
    faces = [list(reversed(range(n))), list(range(n, 2*n))] + [[i, (i+1)%n, (i+1)%n+n, i+n] for i in range(n)]
    return {'name': name, 'shape': 'closed convex vertical prism', 'polygon_xy': polygon, 'z_min': z0, 'z_max': z1, 'vertices': vertices, 'faces': faces, 'bounds_xyz': {'min': [min(v[i] for v in vertices) for i in range(3)], 'max': [max(v[i] for v in vertices) for i in range(3)]}, 'material': material}


def main():
    token = claim()
    args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if len(args) > 1:
        raise ValueError('expected zero or one fresh staging output directory')
    target = Path(args[0]).resolve() if args else DEFAULT
    if target == STAGING or not target.is_relative_to(STAGING):
        raise ValueError('output must be a child of owned staging')
    if target.exists():
        raise FileExistsError('staging output already exists')

    # Fixed nominal contract: define all solids and interfaces before creating meshes.
    directions = [[math.cos(i*math.pi/4), math.sin(i*math.pi/4)] for i in range(8)]
    def ring(r): return [[r*x, r*y] for x, y in directions]
    base, outer, inner = ring(.82), ring(.75), ring(.53)
    parts = [prism('GroundedBase', base, 0, .08, 'dark_slab')]
    contacts = []
    for i in range(8):
        j = (i+1)%8
        name = f'Wall{i+1:02d}'
        polygon = [inner[i], outer[i], outer[j], inner[j]]
        parts.append(prism(name, polygon, .08, .43, 'warm_stone'))
        contacts.append({'from': 'GroundedBase', 'to': name, 'kind': 'horizontal', 'plane_z': .08, 'footprint_xy': polygon, 'coverage': 'entire nominal wall trapezoid'})
        contacts.append({'from': name, 'to': f'Wall{j+1:02d}', 'kind': 'radial_vertical', 'segment_xy': [inner[j], outer[j]], 'z_min': .08, 'z_max': .43, 'coverage': 'entire nominal radial plane'})
    inventory = {'asset_id': ASSET, 'status': 'raw_authoring_only', 'units': 'metres; artistic estimate revisable, not user constraint or safety specification', 'source_axes': 'Z-up', 'export_axes': 'glTF Y-up', 'nominal_bounds_xyz': {'min': [-.82, -.82, 0], 'max': [.82, .82, .43]}, 'parts': parts, 'support_and_seam_graph': contacts, 'materials': {'dark_slab': {'base_color_linear': [.17, .145, .12, 1], 'metallic': 0, 'roughness': .92}, 'warm_stone': {'base_color_linear': [.42, .355, .285, 1], 'metallic': 0, 'roughness': .88}}, 'images': [], 'limitations': ['nine geometric parts, not three separate models', 'open cavity with base as floor; empty, no ash, wood, grill or fire', 'no logos, text, people, terrain, effects, hydraulics, gameplay or certification', 'not visually approved, imported or integrated'], 'recipe': 'one octagonal slab and eight trapezoidal wall prisms, triangulated before face-local UV, flat normals and exported tangents'}
    target.mkdir(parents=True, exist_ok=False)
    with (target/'inventory.json').open('x', encoding='utf8') as f:
        json.dump(inventory, f, indent=2, allow_nan=False); f.write('\n')

    import bpy, bmesh
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    mats = {}
    for name, spec in inventory['materials'].items():
        m = bpy.data.materials.new(name); m.diffuse_color = spec['base_color_linear']; m.use_nodes = True
        node = m.node_tree.nodes.get('Principled BSDF')
        node.inputs['Base Color'].default_value = spec['base_color_linear']
        node.inputs['Metallic'].default_value = spec['metallic']
        node.inputs['Roughness'].default_value = spec['roughness']
        mats[name] = m
    for p in parts:
        mesh = bpy.data.meshes.new(p['name']); mesh.from_pydata(p['vertices'], [], p['faces']); mesh.update()
        obj = bpy.data.objects.new(p['name'], mesh); bpy.context.collection.objects.link(obj); mesh.materials.append(mats[p['material']])
        bm = bmesh.new(); bm.from_mesh(mesh); bmesh.ops.triangulate(bm, faces=list(bm.faces)); bm.to_mesh(mesh); bm.free(); mesh.update()
        uv = mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            poly.use_smooth = False; normal = poly.normal.normalized()
            ref = Vector((0,0,1)) if abs(normal.z) < .9 else Vector((1,0,0))
            u = (ref-normal*ref.dot(normal)).normalized(); v = normal.cross(u)
            for li in poly.loop_indices:
                point = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = (point.dot(u), point.dot(v))
    if claim() != token: raise RuntimeError('ownership changed before export')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(target/'raw.glb'), export_format='GLB', export_tangents=True, export_yup=True, export_apply=True)
    if claim() != token: raise RuntimeError('ownership changed after export')
    data = (target/'raw.glb').read_bytes(); magic, version, total = struct.unpack_from('<4sII', data, 0)
    if magic != b'glTF' or version != 2 or total != len(data): raise ValueError('invalid GLB header')
    size, kind = struct.unpack_from('<I4s', data, 12)
    if kind != b'JSON': raise ValueError('missing GLB JSON')
    doc = json.loads(data[20:20+size])
    recipe = {'asset_id': ASSET, 'raw_sha256': hashlib.sha256(data).hexdigest(), 'builder_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'inventory_sha256': hashlib.sha256((target/'inventory.json').read_bytes()).hexdigest(), 'glb_meshes': len(doc.get('meshes', [])), 'glb_materials': len(doc.get('materials', [])), 'glb_images': len(doc.get('images', [])), 'glb_triangles': sum(doc['accessors'][q['indices']]['count']//3 for m in doc['meshes'] for q in m['primitives']), 'method': 'original local script-authored geometry, analytic PBR, Mixar glTF export', 'approval': 'raw only; no visual approval, engine import or integration'}
    with (target/'recipe.json').open('x', encoding='utf8') as f:
        json.dump(recipe, f, indent=2, allow_nan=False); f.write('\n')
    print(json.dumps(recipe))

if __name__ == '__main__': main()
