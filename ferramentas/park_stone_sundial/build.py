"""Original ornamental sundial raw builder. Import-safe; run in Mixar with --output."""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGING = (ROOT / 'output/park-stone-sundial/staging').resolve()
ASSET = 'park_stone_sundial'
OWNER = 'fuel-market-urban-industrial-follow-on'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guard(expected=None):
    claim = json.loads((ROOT / 'ferramentas/park_stone_sundial/ownership.json').read_text(encoding='utf8'))
    prod = json.loads((ROOT / 'ferramentas/park_stone_sundial/production.json').read_text(encoding='utf8'))
    allowed = ('reserved', 'visual_resource_delivered_human_engine_integration_pending')
    if claim.get('asset_id') != ASSET or claim.get('owner') != OWNER or not claim.get('token') or claim.get('status') not in allowed:
        raise RuntimeError('Invalid ownership')
    if prod.get('asset_id') != ASSET or prod.get('owner') != OWNER or prod.get('status') not in ('claimed_production_pending', *allowed):
        raise RuntimeError('Invalid production status')
    identity = (claim['asset_id'], claim['owner'], claim['token'], claim['status'], prod['status'])
    if expected is not None and identity != expected:
        raise RuntimeError('Ownership changed')
    return identity


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    out = Path(args.output).resolve()
    if out.parent != STAGING or out.suffix != '.glb':
        raise ValueError('Output must be a GLB directly in own staging')
    meta, checkpoint = out.with_suffix('.build.json'), out.with_suffix('.checkpoint.json')
    if any(p.exists() for p in (out, meta, checkpoint)):
        raise FileExistsError('Refusing to overwrite model or sidecar')
    identity = guard()
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    def material(name, color, metallic, roughness):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bs = mat.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*color, 1)
        bs.inputs['Metallic'].default_value = metallic
        bs.inputs['Roughness'].default_value = roughness
        return mat

    stone = material('Mineral matte analytical', (.34, .32, .28), 0, .85)
    bronze = material('Subdued bronze-like analytical', (.25, .135, .058), .78, .42)
    objects = []

    def mesh_obj(name, verts, faces, mat):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(mat)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        uv = mesh.uv_layers.new(name='UVMap')
        for poly in mesh.polygons:
            n = poly.normal.normalized()
            axis = min((Vector((1,0,0)), Vector((0,1,0)), Vector((0,0,1))), key=lambda a: abs(a.dot(n)))
            u = (axis - n * axis.dot(n)).normalized()
            v = n.cross(u).normalized()
            pts = [mesh.vertices[mesh.loops[i].vertex_index].co for i in poly.loop_indices]
            us, vs = [p.dot(u) for p in pts], [p.dot(v) for p in pts]
            du, dv = max(us)-min(us), max(vs)-min(vs)
            if min(du,dv) < 1e-9:
                raise ValueError('Degenerate face UV')
            for i in poly.loop_indices:
                p = mesh.vertices[mesh.loops[i].vertex_index].co
                uv.data[i].uv = ((p.dot(u)-min(us))/du, (p.dot(v)-min(vs))/dv)
        tri = obj.modifiers.new('triangulate', 'TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier=tri.name)
        obj.select_set(False)
        objects.append(obj)

    def prism(name, bottom, top, z0, z1, mat):
        n = len(bottom)
        verts = [(x,y,z0) for x,y in bottom] + [(x,y,z1) for x,y in top]
        faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
        faces += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        mesh_obj(name, verts, faces, mat)

    def square(h):
        return [(-h,-h),(h,-h),(h,h),(-h,h)]

    def circle(r, n):
        return [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n)) for i in range(n)]

    prism('Square_footing', square(.525), square(.525), 0, .16, stone)
    prism('Tapered_octagonal_pedestal', circle(.39,8), circle(.29,8), .16, 1.05, stone)
    prism('Circular_dial_plate', circle(.49,64), circle(.49,64), 1.05, 1.16, stone)
    # Solid triangular prism: entire rectangular underside is on dial, and inside marker circle.
    verts = [(-.20,-.035,1.16),(.20,-.035,1.16),(-.20,-.035,1.40),
             (-.20,.035,1.16),(.20,.035,1.16),(-.20,.035,1.40)]
    mesh_obj('Triangular_bronze_gnomon', verts, [(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)], bronze)
    for i in range(12):
        a = 2*math.pi*i/12
        ca, sa = math.cos(a), math.sin(a)
        rect = [(r*ca-t*sa, r*sa+t*ca) for r,t in ((.36,-.014),(.43,-.014),(.43,.014),(.36,.014))]
        prism('Radial_marker_%02d' % (i+1), rect, rect, 1.16, 1.172, bronze)

    guard(identity)
    STAGING.mkdir(parents=True, exist_ok=True)
    if any(p.exists() for p in (out,meta,checkpoint)):
        raise FileExistsError('Checkpoint appeared during build')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_tangents=True, export_yup=True, export_apply=True)
    guard(identity)
    raw = out.read_bytes()
    length, kind = struct.unpack_from('<II', raw, 12)
    if kind != 0x4e4f534a:
        raise ValueError('Not a GLB JSON chunk')
    doc = json.loads(raw[20:20+length])
    prims = [p for m in doc['meshes'] for p in m['primitives']]
    pts = [o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
    bounds = [[min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]]
    data = {'asset_id':ASSET, 'status':'raw_checkpoint_not_approved', 'sha256':sha(out), 'builder_sha256':sha(Path(__file__)),
            'method':'Original local scripted Mixar/bpy; no external generation or sources', 'sources':[],
            'materials':'Analytical mineral matte and subdued bronze-like metallic-roughness factors; no image textures',
            'bounds_blender_xyz_m':bounds, 'dimensions_blender_xyz_m':[bounds[1][i]-bounds[0][i] for i in range(3)],
            'exported_meshes':len(doc.get('meshes',[])), 'exported_primitives':len(prims),
            'exported_triangles':sum(doc['accessors'][p['indices']]['count']//3 for p in prims),
            'materials_exported':len(doc.get('materials',[])), 'images_exported':len(doc.get('images',[])),
            'tangent_attribute_primitives':sum('TANGENT' in p['attributes'] for p in prims),
            'normals':'Flat shaded on all faces, including faceted circular plate sides',
            'contacts_intended':'Pedestal top fully covered by dial underside; radial dial overhang intentionally unsupported. Wedge and marker bottoms seated on dial top.',
            'limitations':['Raw only; independent geometry/contact and tangent checks required', 'No visual review, approval, Godot import or integration', 'Purely decorative, no astronomical calibration, timekeeping or engineering certification']}
    for path in (meta, checkpoint):
        guard(identity)
        with path.open('x',encoding='utf8') as f:
            json.dump(data,f,indent=2,allow_nan=False)
            f.write('\n')
    guard(identity)
    print('Raw checkpoint:', out, 'sha256:', data['sha256'], 'triangles:', data['exported_triangles'])


if __name__ == '__main__':
    main()
