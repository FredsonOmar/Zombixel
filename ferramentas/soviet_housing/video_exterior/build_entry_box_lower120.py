"""Scoped blank plaque subtraction and complete cabinet rigid translation."""
from pathlib import Path
import copy, hashlib, json, os, runpy
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/entry-box-lower120'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('ENTRY_BOX_LOWER120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned box-lower output required')
    c = json.loads((OUT / 'claim.json').read_text())
    assert c['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(c['source_model']) == c['source_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP') == c['STOP_sha256']
    for key in ('protected_models', 'protected_documents'):
        for p, digest in c[key].items():
            assert sha(p) == digest, p
    helper = runpy.run_path(str(TOOLS / 'build_bulb81.py'))
    values = runpy.run_path(str(TOOLS / 'build_patch127.py'))['values']
    encode = runpy.run_path(str(TOOLS / 'build_inward95.py'))['encode']
    old, original = helper['read'](c['source_model'])
    doc, blob = copy.deepcopy(old), original
    moved = 0
    for mi in c['box_meshes']:
        assert old['meshes'][mi]['name'].startswith(('primary_panel96_', 'primary_panel97_'))
        for pi, primitive in enumerate(old['meshes'][mi]['primitives']):
            xyz = values(old, original, primitive['attributes']['POSITION']).copy()
            xyz[:, 1] = (xyz[:, 1].astype(float) + c['delta_y']).astype('<f4')
            index, blob = helper['append'](doc, blob, xyz, 'VEC3')
            doc['meshes'][mi]['primitives'][pi]['attributes']['POSITION'] = index
            moved += old['accessors'][primitive['indices']]['count'] // 3
    removed = 0
    for drop in c['drop']:
        mi, pi = drop['mesh'], drop['primitive']
        primitive = old['meshes'][mi]['primitives'][pi]
        indices = values(old, original, primitive['indices']).astype('<u4').reshape(-1, 3)
        keep = np.ones(len(indices), bool)
        keep[drop['ids']] = False
        assert keep.any() and int((~keep).sum()) == 28
        index, blob = helper['append'](doc, blob, indices[keep].ravel(), 'SCALAR', '<u4', 34963)
        doc['meshes'][mi]['primitives'][pi]['indices'] = index
        removed += int((~keep).sum())
    assert removed == 28
    doc['nodes'][0]['extras']['entry_box_lower120'] = {'scope': c['scope'], 'source_sha256': c['source_sha256'], 'builder_sha256': sha(__file__), 'claim_sha256': sha(OUT / 'claim.json')}
    target.mkdir()
    model = target / 'bloco_baixo_video_envelhecido_caixa_baixa_sem_placa.glb'
    with model.open('xb') as file:
        file.write(encode(doc, blob))
    report = {'path': str(model), 'sha256': sha(model), 'source_sha256': c['source_sha256'], 'removed_triangles': removed, 'moved_box_triangles': moved, 'box_meshes': len(c['box_meshes']), 'meshes': len(doc['meshes']), 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']), 'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as file:
        json.dump(report, file, indent=2)
    print('ENTRY_BOX_LOWER_BUILT', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
