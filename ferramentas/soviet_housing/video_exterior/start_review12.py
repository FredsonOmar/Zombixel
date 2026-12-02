"""Claim and snapshot the verified review11 pair before the central glass study."""
import datetime
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior'
REVIEW = OUT / 'review-12'
OWNER = 'soviet-housing-conversation-video-exterior'

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    prior = json.loads((OUT / 'review-11/final-review-11.json').read_text())
    assert json.loads((OUT / 'production-claim.json').read_text())['owner'] == OWNER
    assert not REVIEW.exists(), 'Existing review12 must be reconciled, not overwritten'
    for row in prior['records']:
        assert sha(row['model']) == row['model_sha256']
    for p, expected in prior['protected_models'].items():
        assert sha(p) == expected
    paths = list((ROOT / 'ferramentas/soviet_housing/video_exterior').glob('*.py'))
    paths += [Path(r['model']) for r in prior['records']]
    paths += [OUT / 'review-11/final-review-11.json', OUT / 'review-11/final/manifest.json']
    paths += [Path(v['path']) for r in prior['records'] for v in r['renders']]
    REVIEW.mkdir()
    claim = {'owner': OWNER, 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'scope': 'Only two existing primary_window_glazing material factors: darker neutral panes with stronger contrast against unchanged frames; preserve all geometry, images, other materials and lights/cameras. Not reconstructed reflections or physical transmission.', 'models': [Path(r['model']).name for r in prior['records']], 'continuous_refinement_authorized': True, 'aesthetic_approval': False}
    (REVIEW / 'production-claim.json').write_text(json.dumps(claim, indent=2), encoding='utf-8')
    base = REVIEW / 'baseline-review11'
    snapshot = {}
    for src in sorted(set(paths)):
        relative = src.relative_to(ROOT).as_posix()
        target = base / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        expected = sha(src)
        shutil.copy2(src, target)
        assert sha(target) == expected == sha(src)
        snapshot[relative] = {'sha256': expected, 'snapshot': str(target)}
    (base / 'snapshot.json').write_text(json.dumps(snapshot, indent=2), encoding='utf-8')
    assert json.loads((REVIEW / 'production-claim.json').read_text())['owner'] == OWNER
    print(json.dumps({'claim': str(REVIEW / 'production-claim.json'), 'files_snapshotted': len(snapshot), 'prior_hashes_verified': True}, indent=2))

if __name__ == '__main__':
    main()
