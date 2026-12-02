"""Bounded canopy lowering; artistic review height, existing door remains exact."""
from pathlib import Path
import copy, hashlib, json, os, runpy
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/lowered-canopy120'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('LOWERED_CANOPY120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned lowered-canopy output required')
    claim = json.loads((OUT / 'claim.json').read_text())
    assert claim['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(claim['source_model']) == claim['source_sha256']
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
    grouped = {}
    for group in claim['groups']:
        grouped.setdefault((group['mesh'], group['primitive']), []).append(group)
    changed = 0
    for (mi, pi), groups in grouped.items():
        prim = old['meshes'][mi]['primitives'][pi]
        indices = values(old, original, prim['indices']).astype(int).reshape(-1, 3)
        attrs = {key: values(old, original, index)[indices].copy() for key, index in prim['attributes'].items()}
        for group in groups:
            ids = group['triangles']
            xyz = attrs['POSITION'][ids].astype(float)
            if group['mode'] == 'shorten':
                top = 3.02 + .27 * (xyz[:, :, 2] - 4.05) / 2.01
                xyz[:, :, 1] *= (top - claim['delta_y']) / top
            else:
                xyz[:, :, 1] -= claim['delta_y']
            attrs['POSITION'][ids] = xyz.astype('<f4')
            if group['mode'] == 'shorten':
                for ti in ids:
                    normal, tangent = frames(attrs['POSITION'][ti], attrs['TEXCOORD_0'][ti])
                    attrs['NORMAL'][ti] = normal
                    attrs['TANGENT'][ti] = tangent
            changed += len(ids)
        replacement = copy.deepcopy(prim)
        replacement['attributes'] = {}
        for key, data in attrs.items():
            replacement['attributes'][key], blob = helper['append'](doc, blob, data.reshape(-1, data.shape[-1]), old['accessors'][prim['attributes'][key]]['type'])
        replacement['indices'], blob = helper['append'](doc, blob, np.arange(len(indices) * 3, dtype='<u4'), 'SCALAR', '<u4', 34963)
        doc['meshes'][mi]['primitives'][pi] = replacement
    assert changed == 2716
    doc['nodes'][0]['extras']['lowered_canopy120'] = {'scope': claim['scope'], 'delta_y': claim['delta_y'], 'source_sha256': claim['source_sha256'], 'claim_sha256': sha(OUT / 'claim.json'), 'builder_sha256': sha(__file__), 'appearance_approval': False}
    target.mkdir()
    model = target / 'bloco_baixo_video_envelhecido_cobertura_baixa.glb'
    with model.open('xb') as file:
        file.write(encode(doc, blob))
    report = {'path': str(model), 'sha256': sha(model), 'source_sha256': claim['source_sha256'], 'changed_triangles': changed, 'meshes': len(doc['meshes']), 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']), 'bytes': model.stat().st_size, 'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as file:
        json.dump(report, file, indent=2)
    print('LOWERED_CANOPY_BUILT', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
