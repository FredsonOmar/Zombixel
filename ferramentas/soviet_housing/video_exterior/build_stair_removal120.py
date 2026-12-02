"""Remove only three primary entrance steps; keep threshold and all other geometry."""
from pathlib import Path
import copy, hashlib, json, os, runpy
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/stair-removal120'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('STAIR_REMOVAL120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned stair-removal output required')
    c = json.loads((OUT / 'claim.json').read_text())
    assert c['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(c['source_model']) == c['source_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP') == c['STOP_sha256']
    for group in ('protected_models', 'protected_documents'):
        for path, digest in c[group].items():
            assert sha(path) == digest, path
    h = runpy.run_path(str(TOOLS / 'build_bulb81.py'))
    v = runpy.run_path(str(TOOLS / 'build_patch127.py'))['values']
    encode = runpy.run_path(str(TOOLS / 'build_inward95.py'))['encode']
    old, blob = h['read'](c['source_model'])
    doc = copy.deepcopy(old)
    p = old['meshes'][16]['primitives'][0]
    ix = v(old, blob, p['indices']).astype(int).reshape(-1, 3)
    drop = np.array(c['remove_triangle_ids'], dtype=int)
    assert len(drop) == 84 and len(set(drop)) == 84
    xyz = v(old, blob, p['attributes']['POSITION'])[ix[drop]]
    assert (xyz[:, :, 2] >= np.float32(4.81)).all()
    assert (xyz[:, :, 2] <= np.float32(5.83)).all()
    keep = np.ones(len(ix), bool)
    keep[drop] = False
    q = copy.deepcopy(p)
    q['indices'], blob = h['append'](doc, blob, ix[keep].ravel(), 'SCALAR', '<u4', 34963)
    doc['meshes'][16]['primitives'][0] = q
    doc['nodes'][0]['extras']['stair_removal120'] = {
        'source_sha256': c['source_sha256'], 'scope': c['scope'], 'removed_triangles': 84,
        'threshold_and_front_columns_preserved': True, 'appearance_approval': False,
        'claim_sha256': sha(OUT / 'claim.json'), 'builder_sha256': sha(__file__),
    }
    target.mkdir()
    model = target / 'bloco_baixo_video_envelhecido_sem_escada.glb'
    with model.open('xb') as f:
        f.write(encode(doc, blob))
    report = {'path': str(model), 'sha256': sha(model), 'bytes': model.stat().st_size,
              'source_sha256': c['source_sha256'], 'removed_triangles': 84,
              'meshes': len(doc['meshes']), 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']),
              'builder_sha256': sha(__file__), 'claim_sha256': sha(OUT / 'claim.json'),
              'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    print('STAIR_REMOVAL_BUILT', report, flush=True)


if __name__ == '__main__':
    main()
