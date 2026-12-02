"""Matched review-02 adapter. Run Mixar with --python this file -- old|new.

Uses review-01's camera, lights, baseline bounds, view presets and render settings
unchanged. Outputs and manifest are isolated by version under review-02. New
renders are blocked per model until that active GLB differs from its snapshot.
Use --check with system Python to inspect readiness without rendering.
"""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
import os
OUT = ROOT / 'output/soviet-housing-video-exterior/review-02/final'
ACTIVE = ROOT / 'assets/environment_3d/soviet_housing'
OLD = ROOT / 'output/soviet-housing-video-exterior/previous-review-01/assets/environment_3d/soviet_housing'
VARIANTS = ('video_conservado', 'video_envelhecido')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def readiness():
    rows = []
    for v in VARIANTS:
        name = 'bloco_baixo_' + v + '.glb'
        a, b = ACTIVE / name, OLD / name
        if not a.is_file() or not b.is_file():
            raise RuntimeError('Missing active or snapshot: %s / %s' % (a, b))
        rows.append((v, sha(a), sha(b)))
    return rows

rows = readiness()
if '--check' in sys.argv:
    for v, a, b in rows:
        print(v, 'changed=' + str(a != b), 'active=' + a, 'snapshot=' + b)
    sys.exit(0)
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
# The original review script invokes itself in system Python for board creation.
board = '--board' in sys.argv
if board:
    import os
    version = os.environ.get('REVIEW02_VERSION', '')
else:
    version = args[0] if args else ''
if version not in ('old', 'new'):
    raise SystemExit('Specify -- old or -- new (or --check)')
import os
os.environ['REVIEW02_VERSION'] = version
if version == 'new':
    selected = set(os.environ.get('REVIEW_VARIANTS', ','.join(VARIANTS)).split(','))
    invalid = selected - set(VARIANTS)
    if invalid: raise RuntimeError('Unsupported variants: ' + repr(invalid))
    unchanged = [v for v, a, b in rows if v in selected and a == b]
    if unchanged: raise RuntimeError('Active GLBs unchanged from snapshot: ' + ', '.join(unchanged))
os.environ.setdefault('REVIEW_VARIANTS', ','.join(VARIANTS))
review = ROOT / 'ferramentas/soviet_housing/video_exterior/render_review.py'
source = review.read_text(encoding='utf-8')
def replace_once(text, old, new):
    if text.count(old) != 1: raise RuntimeError('Unexpected review-01 source; cannot safely adapt: ' + old)
    return text.replace(old, new, 1)
# Both the board branch and renderer branch each declare the same output.
old_out = "ROOT / 'output/soviet-housing-video-exterior/renders'"
source = replace_once(source, old_out, "Path(%r)" % str(OUT / version))
source = replace_once(source, "root / 'output/soviet-housing-video-exterior/renders'", "Path(%r)" % str(OUT / version))
# Leave review-01's baseline bounds and protection checks on active assets, but
# redirect only the imported target GLB inside the in-memory core renderer.
needle = "source = source_path.read_text(encoding='utf-8')"
injected = needle + "\nsource = source.replace(\"ROOT / 'assets/environment_3d/soviet_housing' / ('bloco_baixo_' + variant + '.glb')\", \"Path(%r) / ('bloco_baixo_' + variant + '.glb')\")" % (OLD if version == 'old' else ACTIVE).as_posix()
source = replace_once(source, needle, injected)
# The review adapter's existence test must examine the same target as import.
source = replace_once(source, "p=ASSETS / ('bloco_baixo_'+variant+'.glb')", "p=Path(%r) / ('bloco_baixo_'+variant+'.glb')" % str(OLD if version == 'old' else ACTIVE))
exec(compile(source, str(review), 'exec'), {'__file__': __file__, '__name__': '__main__'})
