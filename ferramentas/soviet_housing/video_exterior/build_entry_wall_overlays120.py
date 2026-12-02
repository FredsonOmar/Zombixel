"""Subtract obsolete entrance wall coating/remate, preserve complete base wall."""
from pathlib import Path
import copy, hashlib, json, os, runpy
ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65/entry-wall-overlays120'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('ENTRY_WALL_OVERLAYS120_OUT', str(OUT / 'candidate'))).resolve()
    if target.exists() or target == OUT.resolve() or not target.is_relative_to(OUT.resolve()):
        raise RuntimeError('Fresh owned wall-overlay output required')
    c = json.loads((OUT / 'claim.json').read_text())
    assert c['owner'] == 'soviet-housing-conversation-video-exterior'
    assert sha(c['source_model']) == c['source_sha256']
    assert sha('C:/Projects/regression-automation/state/STOP') == c['STOP_sha256']
    for key in ('protected_models', 'protected_documents'):
        for p, digest in c[key].items():
            assert sha(p) == digest, p
    read = runpy.run_path(str(TOOLS / 'build_bulb81.py'))['read']
    encode = runpy.run_path(str(TOOLS / 'build_inward95.py'))['encode']
    old, blob = read(c['source_model'])
    doc = copy.deepcopy(old)
    mesh = old['meshes'][47]
    assert mesh['name'] == 'primary_headwall_bluegreen61' and len(mesh['primitives']) == 4
    for pi in (2, 3):
        p = mesh['primitives'][pi]
        assert p['material'] == 0 and old['accessors'][p['indices']]['count'] == 180
    doc['meshes'][47]['primitives'] = copy.deepcopy(mesh['primitives'][:2])
    doc['nodes'][0]['extras']['entry_wall_overlays120'] = {'scope': c['scope'], 'source_sha256': c['source_sha256'], 'builder_sha256': sha(__file__), 'claim_sha256': sha(OUT / 'claim.json'), 'inactive_original_bytes_retained': True}
    target.mkdir()
    model = target / 'bloco_baixo_video_envelhecido_parede_sem_ressaltos.glb'
    with model.open('xb') as file:
        file.write(encode(doc, blob))
    report = {'path': str(model), 'sha256': sha(model), 'source_sha256': c['source_sha256'], 'removed_triangles': 120, 'meshes': len(doc['meshes']), 'triangles': sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives']), 'appearance_approval': False, 'gameplay_integration': False}
    assert report['triangles'] == 104416
    with (target / 'manifest.json').open('x', encoding='utf-8') as file:
        json.dump(report, file, indent=2)
    print('ENTRY_WALL_OVERLAYS_BUILT', json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
