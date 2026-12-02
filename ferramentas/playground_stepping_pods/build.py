"""Author five individual stepping pods; Z-up metres, top heights measured at upper face."""
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'output/playground-stepping-pods'
OWNER = 'water-tower-footbridge-continuous-structures'

def claim():
    a = json.loads((HERE / 'ownership.json').read_text(encoding='utf-8'))
    p = json.loads((HERE / 'production.json').read_text(encoding='utf-8'))
    if (a.get('asset_id') != 'playground_stepping_pods' or p.get('asset_id') != a['asset_id']
        or a.get('owner') != OWNER or p.get('owner') != OWNER or not a.get('token')
        or p.get('claim_token') != a['token'] or a.get('status') not in ('reserved', 'published_for_visual_review_not_engine_integrated')):
        raise RuntimeError('ownership guard failed')
    return a['token']

def main():
    import bpy, bmesh
    token = claim()
    OUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    def material(name, color, metallic, roughness):
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*color, 1)
        m.use_nodes = True
        p = m.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value = (*color, 1)
        p.inputs['Metallic'].default_value = metallic
        p.inputs['Roughness'].default_value = roughness
        return m
    top = material('Muted blue green rubber', (.075, .27, .25), 0, .85)
    stem = material('Dark painted steel', (.065, .075, .075), .55, .68)
    pad = material('Mineral grey footing', (.38, .38, .34), 0, .94)
    def cylinder(name, x, y, low, high, radius, mat):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=radius, depth=high-low,
                                            location=(x, y, (low+high)/2),
                                            end_fill_type='NGON', calc_uvs=True)
        obj = bpy.context.object
        obj.name = name
        obj.data.materials.append(mat)
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()
    inventory, interfaces = [], []
    for i, (x, height) in enumerate(zip((-1.6, -.8, 0, .8, 1.6), (.25, .4, .55, .4, .25)), 1):
        y = .25 if i % 2 else -.25
        tn, sn, pn = (f'{part}_{i:02}' for part in ('Top', 'Stem', 'Pad'))
        cylinder(pn, x, y, 0, .06, .18, pad)
        cylinder(sn, x, y, .06, height-.08, .06, stem)
        cylinder(tn, x, y, height-.08, height, .25, top)
        inventory.append({'top': tn, 'stem': sn, 'pad': pn, 'x': x, 'y': y, 'top_height': height})
        interfaces.extend([{'upper': sn, 'lower': pn, 'z': .06},
                           {'upper': tn, 'lower': sn, 'z': height-.08}])
    if claim() != token:
        raise RuntimeError('ownership changed during authoring')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(OUT / 'raw.glb'), export_format='GLB',
                              export_tangents=True, export_yup=True, export_apply=True)
    (OUT / 'source-provenance.json').write_text('[]\n', encoding='utf-8')
    (OUT / 'inventory.json').write_text(json.dumps({'authoring_axes': 'Z up', 'units': 'metres',
        'height_definition': 'top upper face above ground', 'pods': inventory,
        'interfaces': interfaces, 'materials': 'analytical scalar factors; no textures'}, indent=2) + '\n', encoding='utf-8')

if __name__ == '__main__':
    main()
