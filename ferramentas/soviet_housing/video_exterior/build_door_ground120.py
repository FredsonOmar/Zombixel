"""Ground the existing complete door; subtract only platform/sill and notch aperture."""
from pathlib import Path
import copy, hashlib, json, os, runpy
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
T = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/door-ground120'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def clip(poly, axis, bound, above):
    result = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = a[axis] - bound, b[axis] - bound
        ina = da >= 0 if above else da <= 0
        inb = db >= 0 if above else db <= 0
        if ina:
            result.append(a.copy())
        if ina != inb:
            q = a + (b - a) * (da / (da - db))
            q[axis] = bound
            result.append(q)
    clean = []
    for p in result:
        if not clean or np.linalg.norm(p[:3] - clean[-1][:3]) > 1e-12:
            clean.append(p)
    if len(clean) > 1 and np.linalg.norm(clean[0][:3] - clean[-1][:3]) < 1e-12:
        clean.pop()
    return clean


def triangles(poly):
    for j in range(1, len(poly) - 1):
        tri = np.asarray([poly[0], poly[j], poly[j + 1]], dtype='<f4')
        if np.linalg.norm(np.cross(tri[1, :3].astype(float) - tri[0, :3], tri[2, :3].astype(float) - tri[0, :3])) > 1e-11:
            yield tri


def main():
    target = Path(os.environ.get('DOOR_GROUND120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned grounded-door output required')
    c = json.loads((OUT / 'claim.json').read_text())
    assert c['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(c['source_model']) == c['source_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP') == c['STOP_sha256']
    for group in ('protected_models', 'protected_documents'):
        for path, digest in c[group].items():
            assert sha(path) == digest, path
    h = runpy.run_path(str(T / 'build_bulb81.py'))
    values = runpy.run_path(str(T / 'build_patch127.py'))['values']
    encode = runpy.run_path(str(T / 'build_inward95.py'))['encode']
    frames = runpy.run_path(str(T / 'build_patch128.py'))['frames']
    old, original = h['read'](c['source_model'])
    doc, blob = copy.deepcopy(old), original
    delta = c['delta_y']
    operations = {}
    for mode, key in [('move', 'move_groups'), ('extend', 'headwall_groups'), ('drop', 'drop_groups')]:
        for row in c[key]:
            operations.setdefault((row['mesh'], row['primitive']), []).append((mode, row['triangles']))
    changed_records = []
    for (mi, pi), ops in sorted(operations.items()):
        p = old['meshes'][mi]['primitives'][pi]
        ix = values(old, original, p['indices']).astype(int).reshape(-1, 3)
        attrs = {k: values(old, original, ai)[ix].copy() for k, ai in p['attributes'].items()}
        keep = np.ones(len(ix), bool)
        used = set()
        for mode, ids in ops:
            assert not used.intersection(ids)
            used.update(ids)
            idx = np.array(ids)
            if mode == 'drop':
                keep[idx] = False
            elif mode == 'move':
                attrs['POSITION'][idx, :, 1] = (attrs['POSITION'][idx, :, 1].astype(float) + delta).astype('<f4')
            else:
                xyz = attrs['POSITION'][idx].copy()
                mask = xyz[:, :, 1] < 2.8
                xyz[:, :, 1] = np.where(mask, (xyz[:, :, 1].astype(float) + delta).astype('<f4'), xyz[:, :, 1])
                attrs['POSITION'][idx] = xyz
                if mask.any():
                    n = attrs['NORMAL'][idx]
                    uv = attrs['TEXCOORD_0'][idx].copy()
                    uv[:, :, 1] = np.where(mask & (abs(n[:, :, 1]) < .9), uv[:, :, 1].astype(float) + delta / 2, uv[:, :, 1]).astype('<f4')
                    attrs['TEXCOORD_0'][idx] = uv
                    uv1 = attrs['TEXCOORD_1'][idx].copy()
                    if p['material'] == 53:
                        uv1[:, :, 0] = (xyz[:, :, 0].astype(float) - 5.9) / 3.2
                        uv1[:, :, 1] = (3.3 - xyz[:, :, 1].astype(float)) / 2.8
                    else:
                        uv1[:, :, 1] = np.where(mask & (abs(n[:, :, 1]) < .9), uv1[:, :, 1].astype(float) - delta / 16.1, uv1[:, :, 1]).astype('<f4')
                    attrs['TEXCOORD_1'][idx] = uv1
            changed_records.append({'mesh': mi, 'primitive': pi, 'mode': mode, 'triangles': ids})
        q = copy.deepcopy(p)
        q['attributes'] = {}
        for key, arr in attrs.items():
            q['attributes'][key], blob = h['append'](doc, blob, arr[keep].reshape(-1, arr.shape[-1]), old['accessors'][p['attributes'][key]]['type'])
        q['indices'], blob = h['append'](doc, blob, np.arange(int(keep.sum()) * 3, dtype='<u4'), 'SCALAR', '<u4', 34963)
        doc['meshes'][mi]['primitives'][pi] = q
    # Subtract a narrow front notch from the existing whole-building foundation.
    p = old['meshes'][0]['primitives'][0]
    ix = values(old, original, p['indices']).astype(int).reshape(-1, 3)
    keys = list(p['attributes'])
    arrays = {k: values(old, original, ai)[ix] for k, ai in p['attributes'].items()}
    widths = [arrays[k].shape[-1] for k in keys]
    offsets = np.cumsum([0] + widths)
    rows = np.concatenate([arrays[k] for k in keys], axis=2).astype(float)
    x0, x1 = [float(np.float32(x)) for x in c['foundation_notch']['x']]
    back = float(np.float32(c['foundation_notch']['back_z']))
    retained, cut_ids = [], []
    for ti, tri in enumerate(rows):
        xyz = tri[:, :3]
        if xyz[:, 0].max() <= x0 or xyz[:, 0].min() >= x1 or xyz[:, 2].max() <= back:
            retained.append(tri.astype('<f4'))
            continue
        cut_ids.append(ti)
        remainder = list(tri.copy())
        for axis, bound, inside_above in [(0, x0, True), (0, x1, False), (2, back, True)]:
            retained.extend(triangles(clip(remainder, axis, bound, not inside_above)))
            remainder = clip(remainder, axis, bound, inside_above)
            if not remainder:
                break
    # Cap only the three new notch faces. Their footprint follows the inherited
    # foundation cross-section, including its original 0.003 front chamfers.
    low = float(np.float32(0.0))
    high = float(np.float32(.55))
    near = float(np.float32(4.5))
    bevel_z = float(np.float32(4.497))
    by0 = float(np.float32(.003))
    by1 = float(np.float32(.547))
    yz = [(low, back), (low, bevel_z), (by0, near), (by1, near), (high, bevel_z), (high, back)]
    new_faces = []
    for x, normal in [(x0, np.array([1, 0, 0])), (x1, np.array([-1, 0, 0]))]:
        new_faces.append((np.array([(x, y, z) for y, z in yz], float), normal))
    new_faces.append((np.array([(x0, low, back), (x1, low, back), (x1, high, back), (x0, high, back)], float), np.array([0, 0, 1])))
    added = []
    for poly, outward in new_faces:
        if np.dot(np.cross(poly[1] - poly[0], poly[2] - poly[0]), outward) < 0:
            poly = poly[::-1]
        for j in range(1, len(poly) - 1):
            pos = np.asarray([poly[0], poly[j], poly[j + 1]], dtype='<f4')
            uv0 = np.stack((pos[:, 2] / 2 if outward[0] else pos[:, 0] / 2, pos[:, 1] / 2), axis=1).astype('<f4')
            normal, tangent = frames(pos, uv0)
            uv1 = np.stack(((pos[:, 0].astype(float) + 27) / 72, (16.1 - pos[:, 1].astype(float)) / 16.1), axis=1).astype('<f4')
            attrs = {'POSITION': pos, 'NORMAL': normal, 'TANGENT': tangent, 'TEXCOORD_0': uv0, 'TEXCOORD_1': uv1}
            added.append(np.concatenate([attrs[k] for k in keys], axis=1))
    final = np.concatenate(retained + added, axis=0)
    q = copy.deepcopy(p)
    q['attributes'] = {}
    for i, key in enumerate(keys):
        q['attributes'][key], blob = h['append'](doc, blob, final[:, offsets[i]:offsets[i + 1]], old['accessors'][p['attributes'][key]]['type'])
    q['indices'], blob = h['append'](doc, blob, np.arange(len(final), dtype='<u4'), 'SCALAR', '<u4', 34963)
    doc['meshes'][0]['primitives'][0] = q
    doc['nodes'][0]['extras']['door_ground120'] = {'scope': c['scope'], 'delta_y': delta, 'ground_y': 0.0, 'claim_sha256': sha(OUT / 'claim.json'), 'builder_sha256': sha(__file__), 'source_sha256': c['source_sha256'], 'appearance_approval': False}
    target.mkdir()
    model = target / 'bloco_baixo_video_envelhecido_porta_no_chao.glb'
    with model.open('xb') as f:
        f.write(encode(doc, blob))
    report = {'path': str(model), 'sha256': sha(model), 'bytes': model.stat().st_size, 'source_sha256': c['source_sha256'], 'meshes': len(doc['meshes']), 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']), 'delta_y': delta, 'operations': changed_records, 'foundation_cut_source_triangles': cut_ids, 'foundation_retained_fragments': len(retained), 'foundation_added_cap_triangles': len(added), 'builder_sha256': sha(__file__), 'claim_sha256': sha(OUT / 'claim.json'), 'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    print('DOOR_GROUND_BUILT', report['sha256'], report['triangles'], flush=True)


if __name__ == '__main__':
    main()
