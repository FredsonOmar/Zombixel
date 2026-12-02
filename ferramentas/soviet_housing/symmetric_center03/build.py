"""Bounded correction: lower central windows and rebuild only their wall strip."""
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
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-center03'


def main():
    target = Path(sys.argv[1]).resolve()
    if target.exists() or not target.is_relative_to(UNIT.resolve()) or target == UNIT.resolve():
        raise RuntimeError('Fresh owned output required')
    claim = json.loads((UNIT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    source = Path(claim['source_model'])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == claim['source_sha256']
    for path, expected in claim['protected'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected
    old, binary = caps._read(source.read_bytes())
    doc, blob = copy.deepcopy(old), bytearray(binary)
    delta = claim['delta_y_artistic']
    moved = []
    removed_wall = []
    template = next(n for n in old['nodes'] if n['name'] == 'wall_front_0_header_3')
    template_primitive = old['meshes'][template['mesh']]['primitives'][0]
    nodes = []
    for node in doc['nodes']:
        name = node['name']
        if name.startswith('window_') and '_center_0_' in name:
            node['translation'][1] += delta
            moved.append(name)
        if any(name == f'wall_front_{f}_{part}_3' for f in range(5) for part in ('sill', 'header')):
            removed_wall.append(name)
        else:
            nodes.append(node)
    assert len(moved) == 48
    assert len(removed_wall) == 9
    doc['nodes'] = nodes
    spans = []
    cursor = 2.11
    for f in range(1, 5):
        base = .55 + 2.7 * f
        lo, hi = base + .79 + delta, base + 2.16 + delta
        spans.append((cursor, lo))
        cursor = hi
    spans.append((cursor, 14.05))

    def append(array, old_accessor):
        array = np.asarray(array, dtype='<f4')
        blob.extend(b'\0' * (-len(blob) % 4))
        view = len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': array.nbytes, 'target': 34962})
        blob.extend(array.tobytes())
        accessor = copy.deepcopy(old_accessor)
        accessor['bufferView'] = view
        accessor.pop('byteOffset', None)
        if accessor['type'] == 'VEC3':
            accessor['min'] = array.min(axis=0).tolist()
            accessor['max'] = array.max(axis=0).tolist()
        index = len(doc['accessors'])
        doc['accessors'].append(accessor)
        return index

    for i, (low, high) in enumerate(spans):
        assert high > low
        primitive = copy.deepcopy(template_primitive)
        attrs = template_primitive['attributes']
        positions = caps._array(old, binary, attrs['POSITION']).astype(float).copy()
        old_low, old_high = positions[:, 1].min(), positions[:, 1].max()
        positions[:, 1] = low + (positions[:, 1] - old_low) / (old_high - old_low) * (high - low)
        primitive['attributes']['POSITION'] = append(positions, old['accessors'][attrs['POSITION']])
        normals = caps._array(old, binary, attrs['NORMAL'])
        uv = np.empty((len(positions), 2))
        for j, normal in enumerate(normals):
            axes = (2, 1) if abs(normal[0]) > .5 else ((0, 2) if abs(normal[1]) > .5 else (0, 1))
            uv[j] = positions[j, axes] * .5
        for key in ('TEXCOORD_0', 'TEXCOORD_1'):
            primitive['attributes'][key] = append(uv, old['accessors'][attrs[key]])
        mesh_index = len(doc['meshes'])
        name = f'center_front_wall_span03_{i}'
        doc['meshes'].append({'name': name, 'primitives': [primitive]})
        doc['nodes'].append({'name': name, 'mesh': mesh_index})
    doc['scenes'] = [{'nodes': list(range(len(doc['nodes'])))}]
    doc['scene'] = 0
    doc['buffers'][0]['byteLength'] = len(blob)
    text = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode('utf-8')
    text += b' ' * (-len(text) % 4)
    blob.extend(b'\0' * (-len(blob) % 4))
    data = struct.pack('<III', 0x46546c67, 2, 28 + len(text) + len(blob)) + struct.pack('<II', len(text), 0x4e4f534a) + text + struct.pack('<II', len(blob), 0x004e4942) + blob
    target.mkdir()
    output = target / 'secao_janelas_centrais_intercaladas.glb'
    with output.open('xb') as file:
        file.write(data)
    manifest = {'model': str(output), 'sha256': hashlib.sha256(data).hexdigest(), 'source_sha256': claim['source_sha256'], 'delta_y_artistic': delta, 'moved_window_nodes': moved, 'replaced_wall_nodes': removed_wall, 'new_wall_spans_y': spans, 'entire_source_binary_prefix_exact': True, 'materials_images_unchanged': True, 'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as file:
        json.dump(manifest, file, indent=2)
    print('CENTER_WINDOWS_BUILT', manifest['sha256'], len(moved), len(spans))


if __name__ == '__main__':
    main()
