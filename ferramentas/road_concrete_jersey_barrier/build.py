"""One original barrier checkpoint; execute with Mixar --python build.py -- --output PATH.
Requires ROAD_BARRIER_CLAIM_TOKEN in the environment; never overwrites artifacts.
No engine integration or visual approval is performed.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGING = (ROOT / 'output/road-concrete-jersey-barrier/staging').resolve()
OWNER = 'fuel-market-urban-industrial-follow-on'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    claim = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
    token = os.environ.get('ROAD_BARRIER_CLAIM_TOKEN')
    if (claim.get('asset_id') != 'road_concrete_jersey_barrier' or claim.get('owner') != OWNER
            or claim.get('status') not in ('reserved', 'visual_resource_delivered_human_engine_integration_pending')
            or not token or claim.get('token') != token):
        raise ValueError('Invalid owner, token or claim status')
    output = args.output.resolve()
    if not output.is_relative_to(STAGING) or output.suffix.lower() != '.glb':
        raise ValueError('Output must be a GLB inside the barrier staging directory')
    meta = output.with_suffix('.build.json')
    if output.exists() or meta.exists():
        raise FileExistsError('Output or sidecar already exists')
    provpath = ROOT / 'assets/residential_quality/PROVENANCE.json'
    prov = json.loads(provpath.read_text(encoding='utf-8'))
    rec = next(a for a in prov['assets'] if a['asset_id'] == 'concrete_floor_worn_001')
    if prov['license'] != 'CC0-1.0' or rec['license'] != 'CC0-1.0' or rec['license_url'] != 'https://polyhaven.com/license':
        raise ValueError('Concrete provenance license not verified')
    sources = []
    for role in ('diffuse', 'normal_opengl', 'roughness'):
        item = rec['maps'][role]
        p = ROOT / item['path']
        digest = sha(p)
        if digest != item['sha256']:
            raise ValueError('Concrete source hash mismatch: ' + item['path'])
        sources.append({'path': item['path'], 'sha256': digest, 'role': role, 'license': rec['license'],
                        'method': 'Unmodified local Poly Haven texture, hash verified against project provenance',
                        'url': item['url'], 'license_url': rec['license_url']})
    import bpy
    import bmesh
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    # Clockwise around the end viewed along +X; capped prism, Z-up authoring.
    profile = [(-.325, 0), (.325, 0), (.325, .12), (.235, .34), (.15, .65), (.13, .9),
               (-.13, .9), (-.15, .65), (-.235, .34), (-.325, .12)]
    n = len(profile)
    verts = [(x, y, z) for x in (-1.5, 1.5) for y, z in profile]
    faces = [tuple(reversed(range(n))), tuple(range(n, n*2))]
    faces += [(i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n)]
    mesh = bpy.data.meshes.new('Continuous barrier mesh')
    mesh.from_pydata(verts, [], faces); mesh.update()
    obj = bpy.data.objects.new('Generic concrete barrier', mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj; obj.select_set(True)
    # Enclosed-bottom shallow voids, cut from the actual body (not overlay disks).
    for name, center, size in [
        ('top left', (-.90, 0, .895), (.22, .13, .10)),
        ('top right', (.90, 0, .895), (.22, .13, .10)),
        ('end left', (-1.495, 0, .38), (.10, .14, .12)),
        ('end right', (1.495, 0, .38), (.10, .14, .12)),
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1, location=center)
        cutter = bpy.context.object; cutter.name = name
        cutter.dimensions = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new(name, 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.solver = 'EXACT'; mod.object = cutter
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    nonmanifold = sum(not e.is_manifold for e in bm.edges)
    volume = bm.calc_volume(signed=True)
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    if nonmanifold or volume <= 0:
        raise ValueError('Geometry not closed or positive volume: %s, %s' % (nonmanifold, volume))
    # Boolean cutters contribute their UVMap and an empty material slot.
    # Remove inherited channels before constructing the authoritative UV0.
    while len(obj.data.uv_layers):obj.data.uv_layers.remove(obj.data.uv_layers[0])
    uv = obj.data.uv_layers.new(name='UVMap');uv.active_render=True
    for face in obj.data.polygons:
        drop = max(range(3), key=lambda i: abs(face.normal[i]))
        axes = [i for i in range(3) if i != drop]
        for li in face.loop_indices:
            co = obj.data.vertices[obj.data.loops[li].vertex_index].co
            uv.data[li].uv = (co[axes[0]] / 3, co[axes[1]] / 3)
    mat = bpy.data.materials.new('Concrete PBR'); mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get('Principled BSDF'); bsdf.inputs['Metallic'].default_value = 0
    for src in sources:
        tex = nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(str(ROOT / src['path']), check_existing=True)
        tex.image.colorspace_settings.name = 'sRGB' if src['role'] == 'diffuse' else 'Non-Color'
        if src['role'] == 'normal_opengl':
            normal = nodes.new('ShaderNodeNormalMap'); normal.inputs['Strength'].default_value = .4
            links.new(tex.outputs['Color'], normal.inputs['Color']); links.new(normal.outputs['Normal'], bsdf.inputs['Normal'])
        else:
            links.new(tex.outputs['Color'], bsdf.inputs['Base Color' if src['role'] == 'diffuse' else 'Roughness'])
    obj.data.materials.clear();obj.data.materials.append(mat)
    for face in obj.data.polygons:face.material_index=0
    bpy.context.view_layer.update()
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(filepath=str(output), export_format='GLB', use_selection=True, export_yup=True, export_tangents=True)
    if not output.is_file():
        raise RuntimeError('GLB export missing')
    if json.loads((HERE/'ownership.json').read_text(encoding='utf-8'))!=claim:
        raise RuntimeError('Claim changed during build')
    record = {'asset_id': 'road_concrete_jersey_barrier', 'sha256': sha(output), 'method': 'original local scripted Mixar/bpy geometry',
              'source_script_sha256': sha(Path(__file__)), 'provenance_sha256': sha(provpath), 'sources': sources,
              'authoring_mesh': {'nonmanifold_edges': nonmanifold, 'signed_volume_m3': volume, 'triangles': len(obj.data.polygons)},
              'scope': 'One generic barrier; two top and two end shallow closed-bottom geometric recesses', 'visual_approval': False}
    with meta.open('x', encoding='utf-8') as f:
        json.dump(record, f, indent=2); f.write('\n')
    print('Exported checkpoint:', output, 'sha256:', record['sha256'])


if __name__ == '__main__':
    main()
