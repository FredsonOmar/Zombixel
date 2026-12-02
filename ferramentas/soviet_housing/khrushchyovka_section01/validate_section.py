"""Parent-only independent section resource/preservation acceptance."""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import io
import json
import struct
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
UNIT = ROOT / 'output/soviet-housing-video-exterior/review-65/khrushchyovka-section01'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    raw = Path(path).read_bytes()
    assert struct.unpack_from('<III', raw) == (0x46546c67, 2, len(raw))
    size, kind = struct.unpack_from('<II', raw, 12)
    assert kind == 0x4e4f534a
    count, tag = struct.unpack_from('<II', raw, 20 + size)
    assert tag == 0x004e4942 and 28 + size + count == len(raw)
    return json.loads(raw[20:20 + size]), raw[28 + size:]


def values(doc, blob, index):
    a = doc['accessors'][index]
    view = doc['bufferViews'][a['bufferView']]
    size = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    dtype = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5121: 'u1'}[a['componentType']]
    assert 'byteStride' not in view
    result = np.frombuffer(blob, dtype=dtype, count=a['count'] * size,
                           offset=view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, size)
    assert np.isfinite(result).all()
    return result


def primitives(doc, blob):
    scene = doc['scenes'][doc.get('scene', 0)]
    visited = set()
    pending = [(ni, np.zeros(3)) for ni in scene['nodes']]
    while pending:
        ni, parent_translation = pending.pop()
        assert ni not in visited
        visited.add(ni)
        node = doc['nodes'][ni]
        assert not any(key in node for key in ('matrix', 'rotation', 'scale', 'skin'))
        translation = parent_translation + np.asarray(node.get('translation', [0, 0, 0]), dtype=float)
        pending.extend((child, translation) for child in node.get('children', []))
        if 'mesh' not in node:
            continue
        for primitive in doc['meshes'][node['mesh']]['primitives']:
            assert primitive.get('mode', 4) == 4
            attrs = {key: values(doc, blob, ai) for key, ai in primitive['attributes'].items()}
            ix = values(doc, blob, primitive['indices']).reshape(-1).astype(int)
            assert len(ix) > 0 and len(ix) % 3 == 0
            assert ix.min() >= 0 and ix.max() < len(attrs['POSITION'])
            attrs = {key: value[ix].reshape(-1, 3, value.shape[1]) for key, value in attrs.items()}
            if np.any(translation):
                attrs['POSITION'] = (attrs['POSITION'].astype(float) + translation).astype('<f4')
            role = doc['materials'][primitive['material']]['name']
            yield role, attrs


def resource_check(path):
    doc, blob = read(path)
    groups = list(primitives(doc, blob))
    assert groups
    tris = np.concatenate([attrs['POSITION'] for _, attrs in groups])
    area = np.linalg.norm(np.cross(tris[:, 1].astype(float) - tris[:, 0],
                                   tris[:, 2].astype(float) - tris[:, 0]), axis=1)
    assert np.all(area > 1e-12), ('degenerate', path, int(np.sum(area <= 1e-12)))
    for _, attrs in groups:
        if 'NORMAL' in attrs:
            assert np.all(abs(np.linalg.norm(attrs['NORMAL'], axis=2) - 1) < 2e-4)
        if 'TANGENT' in attrs:
            t = attrs['TANGENT']
            assert np.all(abs(np.linalg.norm(t[:, :, :3], axis=2) - 1) < 2e-4)
            assert np.all(abs(abs(t[:, :, 3]) - 1) < 1e-5)
            assert np.all(abs(np.sum(t[:, :, :3] * attrs['NORMAL'], axis=2)) < 2e-4)
    image_hashes = []
    for image in doc.get('images', []):
        assert 'uri' not in image, 'External resource requires explicit resolution'
        view = doc['bufferViews'][image['bufferView']]
        payload = blob[view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']]
        with Image.open(io.BytesIO(payload)) as decoded:
            decoded.load()
        image_hashes.append(hashlib.sha256(payload).hexdigest())
    return doc, blob, groups, tris, image_hashes


def triangle_counter(groups, source=False):
    result = Counter()
    for role, attrs in groups:
        if source:
            x = attrs['POSITION'][:, :, 0]
            mask = (x.min(axis=1) > -.15) & (x.max(axis=1) < 17.85)
            attrs = {key: value[mask].copy() for key, value in attrs.items()}
            attrs['POSITION'][:, :, 0] = (attrs['POSITION'][:, :, 0].astype(float) + .15).astype('<f4')
        names = sorted(attrs)
        if not names:
            continue
        count = len(attrs[names[0]])
        for i in range(count):
            corners = [b''.join(key.encode() + attrs[key][i, j].astype('<f4').tobytes()
                                for key in names) for j in range(3)]
            cyclic = min(b''.join(corners[k:] + corners[:k]) for k in range(3))
            result[(role, hashlib.sha256(cyclic).hexdigest())] += 1
    return result


def z_hit(tris, x, y, direction):
    a = tris[:, 0].astype(float)
    u = tris[:, 1].astype(float) - a
    v = tris[:, 2].astype(float) - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    valid = abs(det) > 1e-12
    a, u, v, det = a[valid], u[valid], v[valid], det[valid]
    dx, dy = x - a[:, 0], y - a[:, 1]
    s = (dx * v[:, 1] - dy * v[:, 0]) / det
    t = (u[:, 0] * dy - u[:, 1] * dx) / det
    accepted = (s >= -1e-9) & (t >= -1e-9) & (s + t <= 1 + 1e-9)
    hits = (a[:, 2] + s * u[:, 2] + t * v[:, 2])[accepted]
    if not len(hits):
        return None
    return float(hits.max() if direction == 'front' else hits.min())


def main():
    parser = argparse.ArgumentParser()
    for name in ('body', 'west', 'east', 'receipt'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    receipt = args.receipt.resolve()
    assert not receipt.exists() and receipt.is_relative_to(UNIT.resolve())
    claim = json.loads((UNIT / 'claim.json').read_text())
    source = Path(claim['source_model'])
    assert sha(source) == claim['source_sha256']
    for path, digest in claim['protected'].items():
        assert sha(path) == digest, path
    before, source_blob = read(source)
    original = list(primitives(before, source_blob))
    source_tri = np.concatenate([attrs['POSITION'] for _, attrs in original])
    reports = []
    body_groups = None
    body_tri = None
    for name in ('body', 'west', 'east'):
        path = getattr(args, name)
        doc, blob, groups, tri, images = resource_check(path)
        reports.append({'role': name, 'path': str(path.resolve()), 'sha256': sha(path),
                        'triangles': len(tri), 'bounds': [tri.min(axis=(0, 1)).tolist(), tri.max(axis=(0, 1)).tolist()],
                        'decoded_embedded_images': len(images), 'image_sha256': images})
        if name == 'body':
            assert tri[:, :, 0].min() >= -1e-5 and tri[:, :, 0].max() <= 18 + 1e-5
            body_groups, body_tri = groups, tri
        for material in before['materials']:
            matches = [m for m in doc['materials'] if m.get('name') == material.get('name')]
            if matches:
                assert all(m == material for m in matches), material['name']
    expected = triangle_counter(original, source=True)
    actual = triangle_counter(body_groups)
    missing = expected - actual
    assert not missing, ('retained triangle corner mismatch', sum(missing.values()), list(missing.items())[:2])
    rays = 0
    for direction in ('front', 'rear'):
        for x in np.linspace(.5, 17.5, 13):
            for y in np.linspace(.25, 13.8, 17):
                old_hit = z_hit(source_tri, x - .15, y, direction)
                new_hit = z_hit(body_tri, x, y, direction)
                assert (old_hit is None) == (new_hit is None), (direction, x, y, old_hit, new_hit)
                if old_hit is not None:
                    assert abs(old_hit - new_hit) < 3e-5, (direction, x, y, old_hit, new_hit)
                rays += 1
    # Deliberate missing-wall negative control of the independent ray observer.
    assert z_hit(np.array([[[0., 0., 4.5], [1., 0., 4.5], [0., 1., 4.5]]]), .2, .2, 'front') == 4.5
    assert z_hit(np.empty((0, 3, 3)), .2, .2, 'front') is None
    result = {'passed': True, 'checks': rays + 6, 'source_sha256': claim['source_sha256'],
              'models': reports, 'exact_fully_inside_retained_triangles': sum(expected.values()),
              'front_rear_first_hit_samples': rays, 'protected_hashes_match': len(claim['protected']),
              'scope': 'Resource integrity, exact full corner retention under declared X translation, finite facade/rear samples. Cut-face full coverage and cap junctions require producer tests and graphical review.',
              'observer_sha256': sha(__file__), 'appearance_approval': False, 'gameplay_integration': False}
    with receipt.open('x', encoding='utf-8') as file:
        json.dump(result, file, indent=2)
    print('SECTION_PARENT_ACCEPTANCE', json.dumps({k: result[k] for k in ('passed', 'checks', 'exact_fully_inside_retained_triangles', 'front_rear_first_hit_samples')}))


if __name__ == '__main__':
    main()
