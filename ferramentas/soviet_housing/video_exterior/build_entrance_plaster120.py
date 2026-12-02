"""Remove only the blue entrance finish by reusing the existing facade plaster."""
from pathlib import Path
import copy, hashlib, json, os, runpy
import numpy as np
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/entrance-plaster120'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('ENTRANCE_PLASTER120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned entrance-plaster output required')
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
    assert old['materials'][0]['name'] == 'exposed_aggregate_facade'
    changed = 0
    changes = []
    for group in claim['groups']:
        mi, pi = group['mesh'], group['primitive']
        primitive = old['meshes'][mi]['primitives'][pi]
        assert primitive['material'] == group['old_material']
        indices = values(old, original, primitive['indices']).astype(int).reshape(-1, 3)
        mask = np.zeros(len(indices), bool)
        mask[group['triangles']] = True
        selected_indices = indices[mask]
        attrs = {key: values(old, original, index)[selected_indices].copy() for key, index in primitive['attributes'].items()}
        xyz = attrs['POSITION'].astype(float)
        attrs['TEXCOORD_0'] = (attrs['TEXCOORD_0'] * np.float32(group['uv0_scale'])).astype('<f4')
        attrs['TEXCOORD_1'] = np.stack(((xyz[:, :, 0] + 27) / 72, (16.1 - xyz[:, :, 1]) / 16.1), axis=2).astype('<f4')
        replacement = copy.deepcopy(primitive)
        replacement['material'] = 0
        replacement['attributes'] = {}
        for key, data in attrs.items():
            replacement['attributes'][key], blob = helper['append'](doc, blob, data.reshape(-1, data.shape[-1]), old['accessors'][primitive['attributes'][key]]['type'])
        replacement['indices'], blob = helper['append'](doc, blob, np.arange(len(selected_indices) * 3, dtype='<u4'), 'SCALAR', '<u4', 34963)
        if mask.all():
            dest_pi = pi
            doc['meshes'][mi]['primitives'][pi] = replacement
        else:
            retained = copy.deepcopy(primitive)
            retained['indices'], blob = helper['append'](doc, blob, indices[~mask].astype('<u4').ravel(), 'SCALAR', '<u4', 34963)
            doc['meshes'][mi]['primitives'][pi] = retained
            dest_pi = len(doc['meshes'][mi]['primitives'])
            doc['meshes'][mi]['primitives'].append(replacement)
        changes.append({'mesh': mi, 'primitive': pi, 'new_primitive': dest_pi, 'triangles': int(mask.sum()), 'old_material': primitive['material']})
        changed += int(mask.sum())
    assert changed == 190
    doc['nodes'][0]['extras']['entrance_plaster120'] = {'scope': claim['scope'], 'changes': changes, 'source_sha256': claim['source_sha256'], 'builder_sha256': sha(__file__), 'claim_sha256': sha(OUT / 'claim.json'), 'historical_names': 'Blue/headwall names and prior material extras retained as provenance; not current appearance claims.'}
    target.mkdir()
    model = target / 'bloco_baixo_video_envelhecido_entrada_rebocada.glb'
    with model.open('xb') as file:
        file.write(encode(doc, blob))
    report = {'path': str(model), 'sha256': sha(model), 'source_sha256': claim['source_sha256'], 'changes': changes, 'reassigned_triangles': changed, 'meshes': len(doc['meshes']), 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']), 'bytes': model.stat().st_size, 'geometry_changed': False, 'appearance_approval': False, 'gameplay_integration': False}
    with (target / 'manifest.json').open('x', encoding='utf-8') as file:
        json.dump(report, file, indent=2)
    print('ENTRANCE_PLASTER_BUILT', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
