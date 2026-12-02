"""Reserve a user-reference canopy correction; staging only, canonical64 retained."""
import datetime
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65'
OWNER = 'soviet-housing-conversation-video-exterior'
REFERENCES = {
    'user-marked-contour.png': 'bc08de38de74a805d43557c9d54f6a444c333c80bf7c83b6621e5c2f51f7b097/dashboard_20261107_172710_f695184d_image_00e896.png',
    'user-front.png': 'a7457fbb1ea9b49ec377fae218ebfa4569d0782207c3d0c3da5baf4e33993d29/dashboard_20261107_173839_015cf7ed_image_7f183e.png',
    'user-top.png': 'd9c3c9ffd2e17a7bcd95976490548ce2c5dd872823c47b0fac63dcc5066a9e14/dashboard_20261107_173936_cca7ae37_image_75f825.png',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if OUT.exists():
        raise RuntimeError('Review65 already exists; inspect and resume, never overwrite')
    parent = OUT.parent
    report = json.loads((parent / 'review-64/final-review-64.json').read_text())
    assert json.loads((parent / 'production-claim.json').read_text())['owner'] == OWNER
    for row in report['records']:
        assert sha(row['model']) == row['model_sha256']
    for path, digest in report['protected_models'].items():
        assert sha(path) == digest
    for relative, digest in report['source_hashes'].items():
        assert sha(ROOT / relative) == digest, relative
    stop = Path('C:/Projects/regression-automation/state/STOP')
    assert stop.is_file()
    reference_root = ROOT / 'docs/main/references/soviet-buildings/user-canopy-correction65'
    inputs = Path('C:/Users/Freds/AppData/Local/hermes/cache/documents/native-inputs')
    from PIL import Image
    for source in REFERENCES.values():
        with Image.open(inputs / source) as image:
            image.load()
    assert not reference_root.exists()
    OUT.mkdir()
    reference_root.mkdir()
    provenance = []
    for name, source in REFERENCES.items():
        src = inputs / source
        target = reference_root / name
        shutil.copy2(src, target)
        assert sha(target) == sha(src)
        with Image.open(target) as image:
            size = list(image.size)
        provenance.append({'path': str(target), 'sha256': sha(target), 'size': size, 'source': str(src), 'origin': 'User supplied in this conversation. Front/top are additional appearance references; same video provenance not established. Not texture inputs.'})
    (reference_root / 'provenance.json').write_text(json.dumps(provenance, indent=2), encoding='utf-8')
    paths = [ROOT / relative for relative in report['source_hashes']]
    paths += [Path(row['model']) for row in report['records']]
    paths += [parent / 'review-64/final-review-64.json', parent / 'review-64/final/manifest.json', parent / 'review-64/final/manifest-reference64.json']
    baseline = {}
    for src in sorted(set(paths)):
        relative = src.relative_to(ROOT).as_posix()
        target = OUT / 'baseline-review64' / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        digest = sha(src)
        shutil.copy2(src, target)
        assert sha(target) == digest == sha(src)
        baseline[relative] = {'snapshot': str(target), 'sha256': digest}
    (OUT / 'baseline-review64/snapshot.json').write_text(json.dumps(baseline, indent=2), encoding='utf-8')
    claim = {'owner': OWNER, 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'scope': 'Staging only. Replace asymmetric rectangular low-left canopy by broad central roof with two recessed triangular side wings using user front/top/marked contour. Reuse existing height planes as artistic scale, not measurements. Retain current underside slope/right support; extend central coverage over left support and adjust only left support top to contact same plane. No new finishes/lamp/lighting/door/facade/gameplay. Unshown construction not invented. Canonical64 remains until user reviews.', 'references': provenance, 'STOP_sha256': sha(stop), 'continuous_refinement_authorized': True, 'aesthetic_approval': False, 'canonical_publication_authorized_this_step': False}
    (OUT / 'production-claim.json').write_text(json.dumps(claim, indent=2), encoding='utf-8')
    print('CLAIM65_OK', len(baseline), 'references', len(provenance), flush=True)


if __name__ == '__main__':
    main()
