"""Repair paired upper entrance-wall bevel seams; preserve all other triangles."""
from pathlib import Path
import copy, hashlib, json, os, runpy
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/entry-scratch-cleanup120/corrected'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('ENTRY_SCRATCH120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned entry scratch output required')
    claim = json.loads((OUT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(claim['source_model']) == claim['source_sha256']
    assert sha(claim['source_pointer']) == claim['source_pointer_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP') == claim['STOP_sha256']
    for group in ('protected_models', 'protected_documents'):
        for path, digest in claim[group].items():
            assert sha(path) == digest, path
    h = runpy.run_path(str(TOOLS / 'build_bulb81.py'))
    values = runpy.run_path(str(TOOLS / 'build_patch127.py'))['values']
    encode = runpy.run_path(str(TOOLS / 'build_inward95.py'))['encode']
    old, blob = h['read'](claim['source_model'])
    doc = copy.deepcopy(old)
    mi, pi = claim['mesh'], claim['primitive']
    source = old['meshes'][mi]['primitives'][pi]
    ids = np.array(claim['selected_triangles'])
    indices = values(old, blob, source['indices']).astype(int).reshape(-1, 3)
    keep = np.ones(len(indices), bool)
    keep[ids] = False
    retained = copy.deepcopy(source)
    retained['indices'], blob = h['append'](doc, blob, indices[keep].ravel(), 'SCALAR', '<u4', 34963)
    doc['meshes'][mi]['primitives'][pi] = retained
    attrs = {key: values(old, blob, a)[indices[ids]].copy() for key, a in source['attributes'].items()}
    assert len(ids) == 8 and (np.abs(attrs['POSITION'][:, :, 2] - 4.5) < .0031).all()
    attrs['POSITION'][:, :, 2] = np.float32(4.5)
    attrs['NORMAL'][:] = (0, 0, 1)
    attrs['TANGENT'][:] = (1, 0, 0, 1)
    xyz = attrs['POSITION'].astype(np.float64)
    attrs['TEXCOORD_1'][:, :, 0] = (xyz[:, :, 0] - 5.9) / 3.2
    attrs['TEXCOORD_1'][:, :, 1] = (3.3 - xyz[:, :, 1]) / 2.8
    q = copy.deepcopy(source)
    q['material'] = claim['destination_material']
    assert doc['materials'][q['material']]['name'] == 'primary_headwall_bluegreen61'
    q['attributes'] = {}
    for key, arr in attrs.items():
        q['attributes'][key], blob = h['append'](doc, blob, arr.reshape(-1, arr.shape[-1]), old['accessors'][source['attributes'][key]]['type'])
    q['indices'], blob = h['append'](doc, blob, np.arange(len(ids) * 3, dtype='<u4'), 'SCALAR', '<u4', 34963)
    doc['meshes'][mi]['primitives'].append(q)
    doc['nodes'][0]['extras']['entry_scratch_cleanup120'] = {
        'scope': claim['scope'], 'source_sha256': claim['source_sha256'],
        'claim_sha256': sha(OUT / 'claim.json'), 'builder_sha256': sha(__file__),
        'changed_triangles': 8, 'appearance_approval': False, 'engine_integration': False,
    }
    target.mkdir()
    path = target / 'bloco_baixo_video_envelhecido_entrada_sem_riscos.glb'
    with path.open('xb') as f:
        f.write(encode(doc, blob))
    report = {'path': str(path), 'sha256': sha(path), 'bytes': path.stat().st_size,
              'source_sha256': claim['source_sha256'], 'changed_triangles': 8,
              'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']),
              'meshes': len(doc['meshes']), 'claim_sha256': sha(OUT / 'claim.json'), 'builder_sha256': sha(__file__),
              'appearance_approval': False, 'engine_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    print('ENTRY_SCRATCH_BUILT', report, flush=True)


if __name__ == '__main__':
    main()
