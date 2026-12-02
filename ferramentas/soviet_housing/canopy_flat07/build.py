"""Local horizontal canopy derivative; retains source data and materials."""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import struct
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/canopy-flat07'
spec = importlib.util.spec_from_file_location('flat07_reader', ROOT / 'ferramentas/soviet_housing/khrushchyovka_section01/validate_section.py')
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def mode(name):
    if name in ('entry_primary_canopy_top_finish75', 'entry_group_16_0'):
        return 'slab'
    if name == 'entry_group_2_0' or name.startswith('entry_visible_leaf77_'):
        return 'trim'
    if name in ('entry_group_3_2', 'entry_group_29_1'):
        return 'support'
    if name in ('entry_primary_lamp81_bulb', 'entry_primary_lamp81_mount', 'entry_primary_lamp81_socket'):
        return 'attached'
    return None


def levels(xyz):
    x, z = xyz[:, 0], xyz[:, 2]
    lateral = .12 * np.maximum(0, np.abs(x) - 1.61) / .69
    bottom = 2.42 + .27 * (z - 4.05) / 2.01 - lateral
    top = 2.53 + .25 * (z - 4.05) / 2.01 - lateral
    return bottom, top


def transform(xyz, kind, attachment_shift=0):
    result = xyz.copy()
    bottom, top = levels(xyz)
    if kind == 'slab':
        result[:, 1] = 2.42 + .11 * (xyz[:, 1] - bottom) / (top - bottom)
    elif kind == 'trim':
        result[:, 1] -= top - 2.53
    elif kind == 'support':
        # Original supports were anchored at zero and roof-fit with lower slope.
        result[:, 1] *= 2.42 / bottom
    else:
        result[:, 1] -= attachment_shift
    return result


def append(doc, blob, values, kind):
    values = np.asarray(values, dtype='<f4')
    blob.extend(b'\0' * (-len(blob) % 4))
    vi = len(doc['bufferViews'])
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': values.nbytes, 'target': 34962})
    blob.extend(values.tobytes())
    accessor = {'bufferView': vi, 'componentType': 5126, 'count': len(values), 'type': kind}
    if kind == 'VEC3':
        accessor.update(min=values.min(0).tolist(), max=values.max(0).tolist())
    ai = len(doc['accessors'])
    doc['accessors'].append(accessor)
    return ai


def correct(source):
    old, binary = qa.read(source)
    doc, blob = copy.deepcopy(old), bytearray(binary)
    changed = []
    # Lamp moves rigidly as one assembly, not separately distorted per piece.
    lamp_shift = .27 * (4.84 - 4.05) / 2.01
    for ni, node in enumerate(old['nodes']):
        kind = mode(node['name'])
        if kind is None:
            continue
        mesh = copy.deepcopy(old['meshes'][node['mesh']])
        translation = np.asarray(node.get('translation', [0, 0, 0]), dtype=float)
        for primitive in mesh['primitives']:
            attrs = primitive['attributes']
            xyz = qa.values(old, binary, attrs['POSITION']).astype(float) + translation
            if node['name'].startswith('entry_primary_lamp81_'):
                shift = lamp_shift
            else:
                shift = float(levels(xyz.mean(0)[None, :])[1][0] - 2.53)
            updated = transform(xyz, kind, shift)
            # Differential normal/tangent transform; positive orientation retained.
            jacobian = np.zeros((len(xyz), 3, 3))
            for axis in range(3):
                step = np.zeros(3)
                step[axis] = 1e-5
                jacobian[:, :, axis] = (transform(xyz + step, kind, shift) - transform(xyz - step, kind, shift)) / 2e-5
            normals = qa.values(old, binary, attrs['NORMAL']).astype(float)
            tangent = qa.values(old, binary, attrs['TANGENT']).astype(float)
            n = np.einsum('nij,nj->ni', np.linalg.inv(jacobian).transpose(0, 2, 1), normals)
            n /= np.linalg.norm(n, axis=1)[:, None]
            t = np.einsum('nij,nj->ni', jacobian, tangent[:, :3])
            t -= n * (t * n).sum(1)[:, None]
            t /= np.linalg.norm(t, axis=1)[:, None]
            for key, value, fmt in [('POSITION', updated - translation, 'VEC3'), ('NORMAL', n, 'VEC3'), ('TANGENT', np.column_stack((t, tangent[:, 3])), 'VEC4')]:
                attrs[key] = append(doc, blob, value, fmt)
        doc['nodes'][ni]['mesh'] = len(doc['meshes'])
        doc['meshes'].append(mesh)
        changed.append(node['name'])
    assert len(changed) == 13, changed
    blob.extend(b'\0' * (-len(blob) % 4))
    doc['buffers'][0]['byteLength'] = len(blob)
    text = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode()
    text += b' ' * (-len(text) % 4)
    data = struct.pack('<III', 0x46546c67, 2, 28 + len(text) + len(blob)) + struct.pack('<II', len(text), 0x4e4f534a) + text + struct.pack('<II', len(blob), 0x004e4942) + blob
    return data, changed


def main():
    target = Path(sys.argv[1]).resolve()
    if target.exists() or target == UNIT.resolve() or not target.is_relative_to(UNIT.resolve()):
        raise RuntimeError('Fresh owned canopy output required')
    claim = json.loads((UNIT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(claim['source_model']) == claim['source_sha256']
    for path, expected in claim['protected'].items():
        assert sha(path) == expected, path
    result, changed = correct(claim['source_model'])
    target.mkdir()
    model = target / 'secao_marquise_reta.glb'
    with model.open('xb') as stream:
        stream.write(result)
    with (target / 'manifest.json').open('x', encoding='utf-8') as stream:
        json.dump({'model': str(model), 'sha256': sha(model), 'changed_nodes': changed, 'top_y': 2.53, 'bottom_y': 2.42, 'source_sha256': claim['source_sha256'], 'appearance_approval': False, 'campaign_integration': False}, stream, indent=2)
    print('CANOPY_FLAT_BUILT', sha(model), len(changed))


if __name__ == '__main__':
    main()
