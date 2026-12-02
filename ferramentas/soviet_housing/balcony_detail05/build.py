"""Local balcony-only profile/siding detail; source geometry stays unchanged."""
from pathlib import Path
import copy
import hashlib
import json
import struct
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01'))
import caps
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/balcony-detail05'


def main():
    target = Path(sys.argv[1]).resolve()
    if target.exists() or target == UNIT.resolve() or not target.is_relative_to(UNIT.resolve()):
        raise RuntimeError('Fresh owned balcony detail output required')
    claim = json.loads((UNIT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    for path, expected in claim['protected'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected, path
    raw = Path(claim['source_model']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == claim['source_sha256']
    source, binary = caps._read(raw)
    doc, blob = copy.deepcopy(source), bytearray(binary)
    trim = len(doc['materials'])
    doc['materials'].append({'name': 'balcony05_offwhite_trim', 'pbrMetallicRoughness': {'baseColorFactor': [.65, .66, .62, 1], 'metallicFactor': 0, 'roughnessFactor': .72}, 'extras': {'scope': 'New balcony profiles only; artistic offwhite paint, no measured material claim'}})
    siding = len(doc['materials'])
    doc['materials'].append({'name': 'balcony05_siding_relief', 'pbrMetallicRoughness': {'baseColorFactor': [.37, .39, .36, 1], 'metallicFactor': 0, 'roughnessFactor': .86}, 'extras': {'scope': 'Real horizontal ribs on existing balcony lower cladding, not a texture drawn from the reference'}})
    panel_material = len(doc['materials'])
    doc['materials'].append({'name': 'balcony05_lower_cladding', 'pbrMetallicRoughness': {'baseColorFactor': [.34, .36, .33, 1], 'metallicFactor': 0, 'roughnessFactor': .86}, 'extras': {'scope': 'Only lower balcony panels, softened neutral offwhite to retain readable relief under the unchanged inspection light; no changes to glass or building facade'}})
    reassigned_panels = []
    for node in doc['nodes']:
        name = node['name']
        if name.startswith('balcony_') and ('_panel_front' in name or '_panel_side_' in name):
            mesh = copy.deepcopy(source['meshes'][node['mesh']])
            for primitive in mesh['primitives']:
                primitive['material'] = panel_material
            node['mesh'] = len(doc['meshes'])
            doc['meshes'].append(mesh)
            reassigned_panels.append(name)
    assert len(reassigned_panels) == 24
    new_parts = []

    def append(values, kind):
        values = np.asarray(values, dtype='<u4' if kind == 'SCALAR' else '<f4')
        blob.extend(b'\0' * (-len(blob) % 4))
        view = len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': values.nbytes, 'target': 34963 if kind == 'SCALAR' else 34962})
        blob.extend(values.tobytes())
        accessor = {'bufferView': view, 'componentType': 5125 if kind == 'SCALAR' else 5126, 'count': len(values), 'type': kind}
        if kind == 'VEC3':
            accessor.update(min=values.min(0).tolist(), max=values.max(0).tolist())
        index = len(doc['accessors'])
        doc['accessors'].append(accessor)
        return index

    def box(name, bounds, material):
        x0, y0, z0, x1, y1, z1 = bounds
        assert min(x1 - x0, y1 - y0, z1 - z0) > 0
        faces = [([(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],(1,0,0)), ([(x0,y0,z1),(x0,y1,z1),(x0,y1,z0),(x0,y0,z0)],(-1,0,0)), ([(x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(x1,y1,z0)],(0,1,0)), ([(x0,y0,z1),(x0,y0,z0),(x1,y0,z0),(x1,y0,z1)],(0,-1,0)), ([(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),(x0,y0,z1)],(0,0,1)), ([(x0,y0,z0),(x0,y1,z0),(x1,y1,z0),(x1,y0,z0)],(0,0,-1))]
        positions, normals, tangents, uvs, indices = [], [], [], [], []
        for vertices, normal in faces:
            start = len(positions)
            xyz = np.asarray(vertices, dtype=float)
            positions.extend(vertices)
            normals.extend([normal] * 4)
            axes = (2,1) if normal[0] else ((0,2) if normal[1] else (0,1))
            uv = xyz[:, axes]
            uvs.extend(uv)
            e1, e2 = xyz[1] - xyz[0], xyz[2] - xyz[0]
            d1, d2 = uv[1] - uv[0], uv[2] - uv[0]
            det = d1[0] * d2[1] - d1[1] * d2[0]
            t = (e1 * d2[1] - e2 * d1[1]) / det
            b = (e2 * d1[0] - e1 * d2[0]) / det
            t /= np.linalg.norm(t)
            w = 1.0 if np.dot(np.cross(normal, t), b) > 0 else -1.0
            tangents.extend([list(t) + [w]] * 4)
            indices.extend([start, start+1, start+2, start, start+2, start+3])
        primitive = {'attributes': {'POSITION': append(positions, 'VEC3'), 'NORMAL': append(normals, 'VEC3'), 'TANGENT': append(tangents, 'VEC4'), 'TEXCOORD_0': append(uvs, 'VEC2')}, 'indices': append(indices, 'SCALAR'), 'material': material}
        mesh = len(doc['meshes'])
        doc['meshes'].append({'name': name, 'primitives': [primitive]})
        node_index = len(doc['nodes'])
        doc['nodes'].append({'name': name, 'mesh': mesh})
        doc['scenes'][doc.get('scene', 0)]['nodes'].append(node_index)
        new_parts.append({'name': name, 'bounds_artistic': list(bounds), 'material': doc['materials'][material]['name']})

    for floor in range(1, 5):
        y = .55 + floor * 2.7
        for center in (-8.0, 8.0):
            label = 'left' if center < 0 else 'right'
            prefix = f'balcony05_{floor}_{label}'
            # Profiles seat on the original lower rail, upper cap and side panels.
            box(prefix+'_top_header', (center-1.13,y+2.50,5.315,center+1.13,y+2.55,5.37), trim)
            box(prefix+'_lower_sill', (center-1.13,y+.85,5.315,center+1.13,y+.90,5.37), trim)
            for side in (-1, 1):
                x = center + side * 1.10
                box(prefix+f'_corner_post_{side}', (x-.028,y+.18,5.315,x+.028,y+2.55,5.37), trim)
                box(prefix+f'_side_header_{side}', (x-.028,y+2.50,4.49,x+.028,y+2.55,5.335), trim)
                box(prefix+f'_side_sill_{side}', (x-.028,y+.85,4.49,x+.028,y+.90,5.335), trim)
            # Separate inner sash strips in each existing pane opening: no new glass
            # or guessed operating mechanism. Existing glass remains unchanged.
            for pane in range(4):
                left = center - 1.10 + pane * .55
                right = left + .55
                for x in (left+.047, right-.047):
                    box(prefix+f'_sash_{pane}_{x:.3f}', (x-.010,y+.90,5.316,x+.010,y+2.50,5.335), trim)
                for yy in (y+.91, y+2.49):
                    box(prefix+f'_sash_cross_{pane}_{yy:.3f}', (left+.04,yy-.010,5.316,right-.04,yy+.010,5.335), trim)
            # Bounded horizontal siding relief; preserve the existing lower panel.
            for rib in range(8):
                yy = y + .24 + rib * .08
                box(prefix+f'_front_rib_{rib}', (center-1.08,yy,5.337,center+1.08,yy+.022,5.358), siding)
                for side in (-1, 1):
                    x = center + side * 1.125
                    box(prefix+f'_side_rib_{rib}_{side}', (x-.012,yy,4.53,x+.012,yy+.022,5.335), siding)
    blob.extend(b'\0' * (-len(blob) % 4))
    doc['buffers'][0]['byteLength'] = len(blob)
    text = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode()
    text += b' ' * (-len(text) % 4)
    result = struct.pack('<III', 0x46546c67, 2, 28 + len(text) + len(blob)) + struct.pack('<II', len(text), 0x4e4f534a) + text + struct.pack('<II', len(blob), 0x004e4942) + blob
    target.mkdir()
    path = target / 'secao_sacadas_detalhadas.glb'
    with path.open('xb') as file:
        file.write(result)
    manifest = {'model': str(path), 'sha256': hashlib.sha256(result).hexdigest(), 'source_sha256': claim['source_sha256'], 'new_parts': new_parts, 'reassigned_lower_panel_nodes': reassigned_panels, 'source_geometry_exact': True, 'source_material_definitions_exact': True, 'source_glass_exact': True, 'new_materials': ['balcony05_offwhite_trim', 'balcony05_siding_relief', 'balcony05_lower_cladding'], 'scope': claim['scope'], 'appearance_approval': False, 'campaign_integration': False}
    with (target/'manifest.json').open('x', encoding='utf-8') as file:
        json.dump(manifest, file, indent=2)
    print('BALCONY_DETAIL_BUILT', manifest['sha256'], 'added boxes', len(new_parts))


if __name__ == '__main__':
    main()
