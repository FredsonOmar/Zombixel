"""Review 03: matched review-02 views plus vertical hero, no model writes.

System Python: python -B ferramentas/soviet_housing/video_exterior/render_review_03.py --check
Mixar: mixar -b --factory-startup -t 4 --python-exit-code 5 --python <this-file>
Then system Python: python -B <this-file> --board ; python -B <this-file> --verify
Run only after both GLBs are finalized and --check reports ready.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'output/soviet-housing-video-exterior/review-03'
SNAP = OUT / 'baseline-review02'
OLD = SNAP / 'assets/environment_3d/soviet_housing'
ACTIVE = ROOT / 'assets/environment_3d/soviet_housing'
OLD_RENDER = SNAP / 'output/soviet-housing-video-exterior/review-02/final/new'
REF = ROOT / 'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png'
CORE = ROOT / 'ferramentas/soviet_housing/render.py'
VARIANTS = ('video_conservado', 'video_envelhecido')
VIEWS = ('full', 'roof', 'entrada', 'sacadas', 'hero_vertical')

def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''): h.update(b)
    return h.hexdigest()

def load(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def model(v): return 'bloco_baixo_' + v + '.glb'

def readiness():
    old = load(OLD_RENDER / 'manifest.json')
    records = {r['variant']: r for r in old['records']}
    rows = []
    for v in VARIANTS:
        a, b = ACTIVE / model(v), OLD / model(v)
        ah, bh = sha(a), sha(b)
        if records[v]['model_sha256'] != bh: raise RuntimeError('Snapshot GLB disagrees with review-02 manifest: ' + v)
        for r in records[v]['renders']:
            p = OLD_RENDER / Path(r['path']).name
            if sha(p) != r['sha256']: raise RuntimeError('Snapshot render mismatch: ' + str(p))
        rows.append({'variant': v, 'active_sha256': ah, 'snapshot_sha256': bh, 'changed': ah != bh})
    return rows, old

def verify():
    from PIL import Image
    rows, old = readiness()
    if not all(r['changed'] for r in rows): raise RuntimeError('Both GLBs must differ from review-02')
    m = load(OUT / 'manifest.json')
    if m['reference']['sha256'] != sha(REF) or m['review02_manifest_sha256'] != sha(OLD_RENDER / 'manifest.json'): raise RuntimeError('Reference or baseline manifest changed')
    if m['renderer_source_sha256'] != sha(CORE) or m['adapter_sha256'] != sha(Path(__file__)): raise RuntimeError('Render source or adapter changed')
    by_old = {r['variant']: r for r in old['records']}
    by_new = {r['variant']: r for r in m['records']}
    if set(by_new) != set(VARIANTS): raise RuntimeError('Missing variant')
    for row in rows:
        v = row['variant']; r = by_new[v]
        if r['model_sha256'] != row['active_sha256']: raise RuntimeError('Model changed since rendering: ' + v)
        views = {x['view']: x for x in r['renders']}
        if set(views) != set(VIEWS) or len(r['renders']) != len(VIEWS): raise RuntimeError('Missing or duplicate views: ' + v)
        for item in r['renders']:
            if sha(item['path']) != item['sha256']: raise RuntimeError('Render hash mismatch: ' + item['path'])
            with Image.open(item['path']) as im:
                im.load()
                expected = (760, 1200) if item['view'] == 'hero_vertical' else (1200, 760)
                if im.size != expected: raise RuntimeError('Unexpected render dimensions: ' + item['path'])
        for previous in by_old[v]['renders']:
            for field in ('camera_xyz', 'target_xyz'):
                if previous[field] != views[previous['view']][field]: raise RuntimeError('Camera mismatch ' + v + ' ' + previous['view'])
    print('Verified 2 models, 10 renders, hashes, dimensions and 8 matched cameras.')

if '--check' in sys.argv:
    rows, _ = readiness()
    print(json.dumps({'ready': all(r['changed'] for r in rows), 'models': rows}, indent=2))
    sys.exit(0 if all(r['changed'] for r in rows) else 2)
if '--verify' in sys.argv:
    verify(); sys.exit(0)
if '--board' in sys.argv:
    verify()
    from PIL import Image, ImageDraw
    manifest = load(OUT / 'manifest.json'); old = load(OLD_RENDER / 'manifest.json')
    records = []
    for v in VARIANTS:
        previous = next(r for r in old['records'] if r['variant'] == v)
        current = next(r for r in manifest['records'] if r['variant'] == v)
        board = Image.new('RGB', (1800, 5 * 430 + 60), '#20252b'); d = ImageDraw.Draw(board)
        d.text((10, 10), v + ' | ref frame03 (context, not matched) | review 02 | review 03', fill='white')
        for i, view in enumerate(VIEWS):
            d.text((10, 40+i*430), view, fill='white')
            sources = [REF, None, Path(next(r for r in current['renders'] if r['view'] == view)['path'])]
            if view != 'hero_vertical': sources[1] = OLD_RENDER / Path(next(r for r in previous['renders'] if r['view'] == view)['path']).name
            for col, p in enumerate(sources):
                if p is None: d.text((610, 65+i*430), 'No matched review-02 hero', fill='white'); continue
                with Image.open(p) as im:
                    im.load(); im = im.convert('RGB'); im.thumbnail((580, 390)); board.paste(im, (10+col*600, 65+i*430))
        dest = OUT / (v + '_comparison_ref_02_03.jpg'); board.save(dest, quality=90)
        with Image.open(dest) as im: im.load()
        records.append({'variant':v, 'path':str(dest), 'sha256':sha(dest)})
    (OUT / 'comparison_manifest.json').write_text(json.dumps({'reference':manifest['reference'], 'review03_manifest_sha256':sha(OUT/'manifest.json'), 'review02_manifest_sha256':sha(OLD_RENDER/'manifest.json'), 'boards':records}, indent=2), encoding='utf-8')
    print('Comparison boards:', json.dumps(records, indent=2)); sys.exit(0)

# Run under Mixar. Hash both states before any output; fail closed on unchanged GLBs.
rows, old = readiness()
if not all(r['changed'] for r in rows): raise RuntimeError('Both active GLBs must differ from snapshot; use --check')
import bpy
from mathutils import Vector
OUT.mkdir(parents=True, exist_ok=True)
source = CORE.read_text(encoding='utf-8').split("if __name__=='__main__':")[0]
def replace(old_text, new_text):
    global source
    if source.count(old_text) != 1: raise RuntimeError('Unexpected renderer source: ' + old_text)
    source = source.replace(old_text, new_text, 1)
replace("OUT = ROOT / 'output/soviet-housing-low'", 'OUT = Path(%r)' % str(OUT))
replace('scene.cycles.samples = 48', 'scene.cycles.samples = 16')
replace('scene.render.resolution_x = 1600', 'scene.render.resolution_x = 1200')
replace('scene.render.resolution_y = 820', 'scene.render.resolution_y = 760')
replace('    width, depth, height = hi - lo', '    lo, hi = BASE_LO.copy(), BASE_HI.copy()\n    center = (lo + hi) / 2\n    width, depth, height = hi - lo')
start = source.index('    for label, direction, scale in ('); end = source.index('        selected_views=', start)
source = source[:start] + "    for label, direction, scale in (\n        ('full', Vector((-.33,-1,.16)), overview_scale*1.1),\n        ('roof', Vector((-.35,-1,.90)), overview_scale*1.1),\n        ('entrada', Vector((-.20,-1,.05)), 12.0),\n        ('sacadas', Vector((-.30,-1,.12)), 14.0),\n        ('hero_vertical', Vector((-.20,-1,.05)), 18.0),\n    ):\n" + source[end:]
start = source.index("        if label=='detalhe':"); end = source.index('        camera.location', start)
source = source[:start] + "        if label=='entrada': target = Vector((8.5, lo.y, lo.z + 2.5))\n        if label=='sacadas': target = Vector((width * .25, lo.y, lo.z + height * .55))\n        if label=='hero_vertical': target = Vector((8.5, lo.y, lo.z + height * .5))\n        scene.render.resolution_x = 760 if label=='hero_vertical' else 1200\n        scene.render.resolution_y = 1200 if label=='hero_vertical' else 760\n" + source[end:]
# Ignore inherited view filter variables: every invocation renders all requested views.
import os
for key in ('HOUSING_VIEWS','HOUSING_ROOF_ONLY','HOUSING_MATERIAL_DETAIL_ONLY','HOUSING_PREVIEW_ONLY'): os.environ.pop(key, None)
ns = {'__file__':str(CORE), '__name__':'review03_core', 'BASE_LO':Vector(old['baseline_bounds'][0]), 'BASE_HI':Vector(old['baseline_bounds'][1])}
exec(compile(source, str(CORE), 'exec'), ns)
records = [ns['render_variant'](v) for v in VARIANTS]
for row, record in zip(rows, records):
    if sha(ACTIVE/model(row['variant'])) != row['active_sha256'] or record['model_sha256'] != row['active_sha256']: raise RuntimeError('GLB changed during render')
if readiness()[0] != rows: raise RuntimeError('Input changed during rendering')
manifest = {'renderer':'Mixar Cycles 16 samples; review-02 matched cameras; vertical hero is new', 'renderer_source_sha256':sha(CORE), 'adapter_sha256':sha(Path(__file__)), 'review02_manifest_sha256':sha(OLD_RENDER/'manifest.json'), 'baseline_bounds':old['baseline_bounds'], 'inputs':rows, 'reference':{'path':str(REF),'sha256':sha(REF)}, 'records':records}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2), encoding='utf-8')
print('Review 03 render complete. Run --verify and --board with system Python.')
