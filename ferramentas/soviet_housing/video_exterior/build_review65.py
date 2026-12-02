"""Isolated corrected-canopy staging builder; leaves production64 sources intact."""
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
TOOLS = Path(__file__).parent
OUT = ROOT / 'output/soviet-housing-video-exterior/review-65'
OWNER = 'soviet-housing-conversation-video-exterior'
sys.path.insert(0, str(TOOLS))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    target = Path(os.environ.get('HOUSING65_OUT', str(OUT / 'candidate'))).resolve()
    if not target.is_relative_to(OUT.resolve()) or target == OUT.resolve() or target.exists():
        raise RuntimeError('Fresh review65-owned output directory required')
    claim = json.loads((OUT / 'production-claim.json').read_text())
    if claim['owner'] != OWNER:
        raise RuntimeError('Review65 owner changed')
    stop = Path('C:/Projects/regression-automation/state/STOP')
    assert sha(stop) == claim['STOP_sha256']
    baseline = json.loads((OUT / 'baseline-review64/snapshot.json').read_text())
    for name in ('build.py','canopy18.py'):
        relative = 'ferramentas/soviet_housing/video_exterior/' + name
        assert sha(ROOT / relative) == baseline[relative]['sha256']
    source = (TOOLS / 'build.py').read_text()
    def replace(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise RuntimeError('Source anchor not unique: ' + old)
        source = source.replace(old, new, 1)
    replace("and 8<x<9:", "and 5<x<9:")
    replace("-.00001<=p[1]<=3.02001 and 4.49999<=p[2]<=5.40001", "-.00001<=p[1]<=3.21001 and 4.49999<=p[2]<=5.40001")
    replace("mapped=[(6.42+(p[0]-6.23)*.48/.62 if front and not return_cap else p[0]+.26,p[1],p[2]) for p in face]",
            "mapped=[(6.42+(p[0]-6.23)*.48/.62 if front and not return_cap else p[0]+.26,p[1]/(1+.27*(p[2]-4.05)/2.01/3.02),p[2]) for p in face]")
    namespace = {'__file__': str(TOOLS / 'build.py'), '__name__': 'review65_isolated_producer'}
    exec(compile(source, str(TOOLS / 'build.py'), 'exec'), namespace)
    from canopy65 import attach
    namespace['attach_primary_canopy'] = attach
    namespace['OUT'] = target
    # Keep the existing ownership guards, adding this staging identity guard.
    inherited = namespace['assert_owned']
    def owned():
        inherited()
        if json.loads((OUT/'production-claim.json').read_text())['owner'] != OWNER:
            raise RuntimeError('Review65 owner changed')
    namespace['assert_owned'] = owned
    for aged in (False, True):
        namespace['build'](aged)
    print('REVIEW65_STAGING_ONLY', target, flush=True)


if __name__ == '__main__':
    main()
