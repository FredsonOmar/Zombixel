"""Shorten only current gray supports in depth to widen the lateral passage."""
from pathlib import Path
import copy, hashlib, json, os, runpy
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/column-passage120'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('COLUMN_PASSAGE120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned passage output required')
    claim = json.loads((OUT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(claim['source_model']) == claim['source_sha256']
    assert sha(claim['actor_capsule_source']) == claim['actor_source_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP') == claim['STOP_sha256']
    for key in ('protected_models', 'protected_documents'):
        for path, digest in claim[key].items():
            assert sha(path) == digest, path
    helper = runpy.run_path(str(TOOLS / 'build_bulb81.py'))
    values = runpy.run_path(str(TOOLS / 'build_patch127.py'))['values']
    frames = runpy.run_path(str(TOOLS / 'build_patch128.py'))['frames']
    encode = runpy.run_path(str(TOOLS / 'build_inward95.py'))['encode']
    old, original = helper['read'](claim['source_model'])
    doc, blob = copy.deepcopy(old), original
    changed = 0
    for group in claim['groups']:
        mi, pi = group['mesh'], group['primitive']
        primitive = old['meshes'][mi]['primitives'][pi]
        indices = values(old, original, primitive['indices']).astype(int).reshape(-1, 3)
        attrs = {key: values(old, original, index)[indices].copy() for key, index in primitive['attributes'].items()}
        assert len(indices) == 56 and primitive['material'] == 1
        xyz = attrs['POSITION'].astype(float)
        old_z = xyz[:, :, 2].copy()
        old_fit = claim['slope'] * (old_z - 4.05)
        base_y = xyz[:, :, 1] - old_fit if group['kind'] == 'cap' else xyz[:, :, 1] / (claim['top_at_z4_05'] + old_fit)
        xyz[:, :, 2] = claim['front_z'] + (old_z - claim['front_z']) * claim['new_depth'] / claim['old_depth']
        new_fit = claim['slope'] * (xyz[:, :, 2] - 4.05)
        xyz[:, :, 1] = base_y + new_fit if group['kind'] == 'cap' else base_y * (claim['top_at_z4_05'] + new_fit)
        attrs['POSITION'] = xyz.astype('<f4')
        for ti in range(len(indices)):
            normal, tangent = frames(attrs['POSITION'][ti], attrs['TEXCOORD_0'][ti])
            attrs['NORMAL'][ti] = normal
            attrs['TANGENT'][ti] = tangent
        replacement = copy.deepcopy(primitive)
        replacement['attributes'] = {}
        for key, data in attrs.items():
            replacement['attributes'][key], blob = helper['append'](doc, blob, data.reshape(-1, data.shape[-1]), old['accessors'][primitive['attributes'][key]]['type'])
        replacement['indices'], blob = helper['append'](doc, blob, np.arange(len(indices) * 3, dtype='<u4'), 'SCALAR', '<u4', 34963)
        doc['meshes'][mi]['primitives'][pi] = replacement
        changed += len(indices)
    assert changed == 112
    doc['nodes'][0]['extras']['column_passage120'] = {'scope': claim['scope'], 'source_sha256': claim['source_sha256'], 'builder_sha256': sha(__file__), 'claim_sha256': sha(OUT / 'claim.json'), 'appearance_approval': False}
    target.mkdir()
    model = target / 'bloco_baixo_video_envelhecido_passagem_lateral.glb'
    with model.open('xb') as file:
        file.write(encode(doc, blob))
    report = {'path': str(model), 'sha256': sha(model), 'source_sha256': claim['source_sha256'], 'changed_triangles': changed, 'meshes': len(doc['meshes']), 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']), 'bytes': model.stat().st_size, 'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as file:
        json.dump(report, file, indent=2)
    print('COLUMN_PASSAGE_BUILT', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
