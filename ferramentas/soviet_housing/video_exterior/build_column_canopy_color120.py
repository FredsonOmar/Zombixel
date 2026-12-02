"""Reuse canopy material only on the two front supports and their caps."""
from pathlib import Path
import copy, hashlib, json, os, runpy
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/column-canopy-color120'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('COLUMN_CANOPY_COLOR120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned column-color output required')
    claim = json.loads((OUT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(claim['source_model']) == claim['source_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP') == claim['STOP_sha256']
    for key in ('protected_models', 'protected_documents'):
        for path, digest in claim[key].items():
            assert sha(path) == digest, path
    helper = runpy.run_path(str(TOOLS / 'build_bulb81.py'))
    values = runpy.run_path(str(TOOLS / 'build_patch127.py'))['values']
    encode = runpy.run_path(str(TOOLS / 'build_inward95.py'))['encode']
    old, original = helper['read'](claim['source_model'])
    doc, blob = copy.deepcopy(old), original
    material = old['meshes'][16]['primitives'][0]['material']
    assert material == claim['target_material'] and old['materials'][material]['name'] == 'exposed_concrete'
    selected = {}
    for group in claim['groups']:
        selected.setdefault((group['mesh'], group['primitive']), []).extend(group['triangles'])
    changes = []
    for (mi, pi), ids in selected.items():
        primitive = old['meshes'][mi]['primitives'][pi]
        indices = values(old, original, primitive['indices']).astype('<u4').reshape(-1, 3)
        mask = np.zeros(len(indices), bool)
        mask[ids] = True
        retained = copy.deepcopy(primitive)
        retained['indices'], blob = helper['append'](doc, blob, indices[~mask].ravel(), 'SCALAR', '<u4', 34963)
        recolored = copy.deepcopy(primitive)
        recolored['indices'], blob = helper['append'](doc, blob, indices[mask].ravel(), 'SCALAR', '<u4', 34963)
        recolored['material'] = material
        new_pi = len(doc['meshes'][mi]['primitives'])
        doc['meshes'][mi]['primitives'][pi] = retained
        doc['meshes'][mi]['primitives'].append(recolored)
        changes.append({'mesh': mi, 'old_primitive': pi, 'new_primitive': new_pi, 'triangles': int(mask.sum())})
    assert sum(x['triangles'] for x in changes) == 112
    doc['nodes'][0]['extras']['column_canopy_color120'] = {'scope': claim['scope'], 'changes': changes, 'source_sha256': claim['source_sha256'], 'builder_sha256': sha(__file__), 'claim_sha256': sha(OUT / 'claim.json')}
    target.mkdir()
    model = target / 'bloco_baixo_video_envelhecido_colunas_cinzas.glb'
    with model.open('xb') as file:
        file.write(encode(doc, blob))
    report = {'path': str(model), 'sha256': sha(model), 'source_sha256': claim['source_sha256'], 'changes': changes, 'reassigned_triangles': 112, 'meshes': len(doc['meshes']), 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']), 'bytes': model.stat().st_size, 'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as file:
        json.dump(report, file, indent=2)
    print('COLUMN_CANOPY_COLOR_BUILT', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
