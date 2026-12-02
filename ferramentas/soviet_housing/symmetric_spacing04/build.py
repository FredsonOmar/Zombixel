"""Horizontal spacing revision; openings/entry keep their actual shape and height."""
from pathlib import Path
import copy
import hashlib
import json
import re
import struct
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01'))
import caps
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/symmetric-spacing04'


def rigid_dx(name):
    match = re.match(r'^window_\d+_(left|right)_(\d+)_', name)
    if match:
        return (-1 if match[1] == 'left' else 1) * int(match[2]) / 3.0
    match = re.match(r'^(?:rear_window|balcony)_\d+_(-?\d+)_', name)
    if match:
        return int(match[1]) / 3.0
    return {'end_left': -3.5, 'end_right': 3.5,
            'parapet_left': -3.5, 'parapet_right': 3.5}.get(name, 0.0)


def structural(name):
    return name.startswith(('wall_front_', 'wall_rear_', 'foundation_')) or name in ('flat_roof', 'parapet_front', 'parapet_rear')


def main():
    target = Path(sys.argv[1]).resolve()
    if target.exists() or target == UNIT.resolve() or not target.is_relative_to(UNIT.resolve()):
        raise RuntimeError('Fresh owned spacing output required')
    claim = json.loads((UNIT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    source = Path(claim['source_model'])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == claim['source_sha256']
    for path, expected in claim['protected'].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected
    old, original = caps._read(source.read_bytes())
    doc, blob = copy.deepcopy(old), bytearray(original)
    anchors = {-10.5: -14.0, 10.5: 14.0, -.78: -.78, .78: .78}
    for center in (-9, -6, -3, 0, 3, 6, 9):
        for half in (-.58, .58):
            anchors[center + half] = center * 4.0 / 3.0 + half
    old_x = np.array(sorted(anchors))
    new_x = np.array([anchors[x] for x in old_x])
    translated, rebuilt = [], []

    def append(array, accessor_index):
        array = np.asarray(array, dtype='<f4')
        blob.extend(b'\0' * (-len(blob) % 4))
        view = len(doc['bufferViews'])
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': array.nbytes, 'target': 34962})
        blob.extend(array.tobytes())
        accessor = copy.deepcopy(old['accessors'][accessor_index])
        accessor.pop('byteOffset', None)
        accessor['bufferView'] = view
        if accessor['type'] == 'VEC3':
            accessor['min'] = array.min(axis=0).tolist()
            accessor['max'] = array.max(axis=0).tolist()
        index = len(doc['accessors'])
        doc['accessors'].append(accessor)
        return index

    for node in doc['nodes']:
        name = node['name']
        dx = rigid_dx(name)
        if dx:
            translation = list(node.get('translation', [0, 0, 0]))
            translation[0] += dx
            node['translation'] = translation
            translated.append({'name': name, 'delta_x': dx})
        elif structural(name):
            mesh = copy.deepcopy(old['meshes'][node['mesh']])
            for primitive in mesh['primitives']:
                attrs = dict(primitive['attributes'])
                positions = caps._array(old, original, attrs['POSITION']).astype(float).copy()
                positions[:, 0] = np.interp(positions[:, 0], old_x, new_x)
                primitive['attributes']['POSITION'] = append(positions, attrs['POSITION'])
                normal = caps._array(old, original, attrs['NORMAL'])
                uv = np.empty((len(positions), 2))
                for i, n in enumerate(normal):
                    axes = (2, 1) if abs(n[0]) > .5 else ((0, 2) if abs(n[1]) > .5 else (0, 1))
                    uv[i] = positions[i, axes] * .5
                for key in ('TEXCOORD_0', 'TEXCOORD_1'):
                    primitive['attributes'][key] = append(uv, attrs[key])
            node['mesh'] = len(doc['meshes'])
            doc['meshes'].append(mesh)
            rebuilt.append(name)
    doc['buffers'][0]['byteLength'] = len(blob)
    text = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode('utf-8')
    text += b' ' * (-len(text) % 4)
    blob.extend(b'\0' * (-len(blob) % 4))
    data = struct.pack('<III', 0x46546c67, 2, 28 + len(text) + len(blob)) + struct.pack('<II', len(text), 0x4e4f534a) + text + struct.pack('<II', len(blob), 0x004e4942) + blob
    target.mkdir()
    model = target / 'secao_espacamento_ampliado.glb'
    with model.open('xb') as file:
        file.write(data)
    result = {'model': str(model), 'sha256': hashlib.sha256(data).hexdigest(),
              'source_sha256': claim['source_sha256'], 'slot_centers_before': [-9, -6, -3, 0, 3, 6, 9],
              'slot_centers_after': [-12, -8, -4, 0, 4, 8, 12], 'width_before': 21, 'width_after_artistic': 28,
              'translated': translated, 'rebuilt_opaque_structure': rebuilt,
              'openings_entry_balcony_dimensions_unchanged': True, 'all_vertical_positions_unchanged': True,
              'materials_images_unchanged': True, 'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as file:
        json.dump(result, file, indent=2)
    print('SPACING_BUILT', result['sha256'], 'rigid nodes', len(translated), 'structure', len(rebuilt))


if __name__ == '__main__':
    main()
