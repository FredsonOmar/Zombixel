"""Turn only both current front supports and caps by ninety degrees, canopy fit retained."""
from pathlib import Path
import copy, hashlib, json, os, runpy
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
T = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/rotated-columns120'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('ROTATED_COLUMNS120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned rotated-column output required')
    c = json.loads((OUT / 'claim.json').read_text())
    assert c['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(c['source_model']) == c['source_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP') == c['STOP_sha256']
    for group in ('protected_models', 'protected_documents'):
        for p, digest in c[group].items():
            assert sha(p) == digest, p
    h = runpy.run_path(str(T / 'build_bulb81.py'))
    values = runpy.run_path(str(T / 'build_patch127.py'))['values']
    encode = runpy.run_path(str(T / 'build_inward95.py'))['encode']
    frames = runpy.run_path(str(T / 'build_patch128.py'))['frames']
    old, original = h['read'](c['source_model'])
    doc, blob = copy.deepcopy(old), original
    operations = {}
    for g in c['groups']:
        operations.setdefault((g['mesh'], g['primitive']), []).append(g)
    count = 0
    for (mi, pi), groups in operations.items():
        p = old['meshes'][mi]['primitives'][pi]
        ix = values(old, original, p['indices']).astype(int).reshape(-1, 3)
        attrs = {k: values(old, original, a)[ix].copy() for k, a in p['attributes'].items()}
        for g in groups:
            ids = np.array(g['triangles'])
            xyz = attrs['POSITION'][ids].astype(float)
            source_z = xyz[:, :, 2].copy()
            old_lift = .27 * (source_z - 4.05) / 2.01
            base_y = xyz[:, :, 1] - old_lift if g['kind'] == 'rail' else xyz[:, :, 1] / (1 + old_lift / 3.02)
            source_x = xyz[:, :, 0].copy()
            xyz[:, :, 0] = g['cx'] + g['turn'] * (source_z - g['cz'])
            xyz[:, :, 2] = g['cz'] - g['turn'] * (source_x - g['cx'])
            new_lift = .27 * (xyz[:, :, 2] - 4.05) / 2.01
            xyz[:, :, 1] = base_y + new_lift if g['kind'] == 'rail' else base_y * (1 + new_lift / 3.02)
            xyz = xyz.astype('<f4')
            attrs['POSITION'][ids] = xyz
            for i, ti in enumerate(ids):
                normal, tangent = frames(xyz[i], attrs['TEXCOORD_0'][ti])
                attrs['NORMAL'][ti] = normal
                attrs['TANGENT'][ti] = tangent
            count += len(ids)
        q = copy.deepcopy(p)
        q['attributes'] = {}
        for key, array in attrs.items():
            q['attributes'][key], blob = h['append'](doc, blob, array.reshape(-1, array.shape[-1]), old['accessors'][p['attributes'][key]]['type'])
        q['indices'], blob = h['append'](doc, blob, np.arange(len(ix) * 3, dtype='<u4'), 'SCALAR', '<u4', 34963)
        doc['meshes'][mi]['primitives'][pi] = q
    assert count == 112
    doc['nodes'][0]['extras']['rotated_columns120'] = {'scope': c['scope'], 'source_sha256': c['source_sha256'], 'changed_triangles': count, 'claim_sha256': sha(OUT / 'claim.json'), 'builder_sha256': sha(__file__), 'appearance_approval': False}
    target.mkdir()
    model = target / 'bloco_baixo_video_envelhecido_colunas_giradas.glb'
    with model.open('xb') as f:
        f.write(encode(doc, blob))
    report = {'path': str(model), 'sha256': sha(model), 'bytes': model.stat().st_size, 'source_sha256': c['source_sha256'], 'changed_triangles': count, 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']), 'meshes': len(doc['meshes']), 'builder_sha256': sha(__file__), 'claim_sha256': sha(OUT / 'claim.json'), 'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    print('ROTATED_COLUMNS_BUILT', report, flush=True)


if __name__ == '__main__':
    main()
