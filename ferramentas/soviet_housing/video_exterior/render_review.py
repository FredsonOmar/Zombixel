"""Independent Mixar review. Run: mixar -b --factory-startup -t 4 --python-exit-code 5 --python ferramentas/soviet_housing/video_exterior/render_review.py

Uses the existing renderer as an in-memory adapter; never writes model/build files.
Missing video states are recorded, not polled. Re-run after publication.
"""
import sys
from pathlib import Path
if '--board' in sys.argv:
    import json, hashlib
    from PIL import Image, ImageDraw, ImageFont
    root = Path(__file__).resolve().parents[3]
    out = root / 'output/soviet-housing-video-exterior/renders'
    manifest_path = out / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    font = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 26)
    titlefont = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 34)
    for record in manifest['records']:
        views = record['renders']
        board = Image.new('RGB', (1240, 70 + len(views)*810), '#20252b')
        draw = ImageDraw.Draw(board)
        draw.text((20, 16), record['variant'] + ' | Mixar | SHA256 ' + record['model_sha256'][:12], font=titlefont, fill='white')
        for i, view in enumerate(views):
            p = Path(view['path'])
            if hashlib.sha256(p.read_bytes()).hexdigest() != view['sha256']: raise RuntimeError('Image hash mismatch: '+str(p))
            with Image.open(p) as im:
                im.load(); im = im.convert('RGB'); im.thumbnail((1200,760)); board.paste(im, (20, 110+i*810))
            draw.text((20, 75+i*810), view['view'], font=font, fill='white')
        path=out / (record['variant']+'_prancha.png'); board.save(path)
        with Image.open(path) as im: im.load()
        record['board']={'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    manifest_path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    sys.exit(0)
import bpy, hashlib, json, os
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / 'assets/environment_3d/soviet_housing'
OUT = ROOT / 'output/soviet-housing-video-exterior/renders'
OUT.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
protected = sorted(ASSETS.glob('*.glb'))
before = {str(p): sha(p) for p in protected if '_video_' not in p.name}
if len(before) != 14:
    raise RuntimeError('Expected exactly 14 existing non-video GLBs, got %d' % len(before))

# Establish the baseline envelope once, then use exactly the same camera and light
# for all conditions, rather than independently auto-fitting each asset.
baseline = ASSETS / 'bloco_baixo_conservado.glb'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(baseline)); bpy.context.view_layer.update()
points = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type == 'MESH' for c in o.bound_box]
if not points: raise RuntimeError('Empty baseline')
lo = Vector([min(p[i] for p in points) for i in range(3)])
hi = Vector([max(p[i] for p in points) for i in range(3)])
center = (lo + hi) / 2
print('BASELINE BOUNDS', list(lo), list(hi), flush=True)

# Adapt the existing renderer in memory: preserve its daylight, ground, camera
# and GLB import code, and override only output, shared bounds and view presets.
source_path = ROOT / 'ferramentas/soviet_housing/render.py'
source = source_path.read_text(encoding='utf-8')
source = source[:source.index("if __name__=='__main__':")]
source = source.replace("OUT = ROOT / 'output/soviet-housing-low'", "OUT = Path(%r)" % str(OUT))
source = source.replace('scene.cycles.samples = 48', 'scene.cycles.samples = 16')
source = source.replace('scene.render.resolution_x = 1600', 'scene.render.resolution_x = 1200')
source = source.replace('scene.render.resolution_y = 820', 'scene.render.resolution_y = 760')
source = source.replace('    width, depth, height = hi - lo', '    lo, hi = BASE_LO.copy(), BASE_HI.copy()\n    center = (lo + hi) / 2\n    width, depth, height = hi - lo')
start = source.index('    for label, direction, scale in (')
end = source.index('        selected_views=', start)
source = source[:start] + '''    for label, direction, scale in (
        ('full', Vector((-.33, -1, .16)), overview_scale * 1.1),
        ('roof', Vector((-.35, -1, .90)), overview_scale * 1.1),
        ('entrada', Vector((-.20, -1, .05)), 12.0),
        ('sacadas', Vector((-.30, -1, .12)), 14.0),
    ):
''' + source[end:]
start = source.index("        if label=='detalhe':")
end = source.index('        camera.location', start)
source = source[:start] + '''        if label=='entrada': target = Vector((8.5, lo.y, lo.z + 2.5))
        if label=='sacadas': target = Vector((width * .25, lo.y, lo.z + height * .55))
''' + source[end:]
namespace = {'__file__': str(source_path), '__name__': 'housing_review_adapter', 'BASE_LO':lo, 'BASE_HI':hi}
exec(compile(source, str(source_path), 'exec'), namespace)
records=[]; missing=[]
selected_variants=os.environ.get('REVIEW_VARIANTS','conservado,video_conservado,video_envelhecido').split(',')
for variant, views in [('conservado','full,entrada,sacadas'),('video_conservado','full,roof,entrada,sacadas'),('video_envelhecido','full,roof,entrada,sacadas')]:
    if variant not in selected_variants:continue
    p=ASSETS / ('bloco_baixo_'+variant+'.glb')
    if not p.is_file() or (variant.startswith('video_') and os.environ.get('REVIEW_BASELINE_ONLY') == '1'):
        missing.append(str(p) + (' (not rendered: baseline-only)' if p.is_file() else ' (absent)')); continue
    os.environ['HOUSING_VIEWS']=os.environ.get('REVIEW_VIEWS',views)
    records.append(namespace['render_variant'](variant))
for p,h in before.items():
    if not Path(p).is_file() or sha(p)!=h: raise RuntimeError('Protected asset changed: '+p)
manifest={'renderer':'Mixar Cycles; adapter of ferramentas/soviet_housing/render.py','renderer_source_sha256':sha(source_path),'baseline_bounds':[list(lo),list(hi)],'protected_glbs_sha256':before,'missing':missing,'records':records,'references':{str(p):sha(p) for p in [ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-03.png', ROOT/'docs/main/references/soviet-buildings/video-exterior-frames/frame-45.png']}}
manifest_path=OUT/'manifest.json'
if manifest_path.exists():
    previous=json.loads(manifest_path.read_text(encoding='utf-8'))
    prior={row['variant']:row for row in previous['records']}
    for row in records:
        old=prior.get(row['variant'])
        if old and old['model_sha256']==row['model_sha256']:
            merged={v['view']:v for v in old['renders']}
            merged.update({v['view']:v for v in row['renders']})
            row['renders']=[merged[key] for key in ('full','roof','entrada','sacadas') if key in merged]
        prior[row['variant']]=row
    for row in prior.values():
        for view in row['renders']:
            if sha(view['path'])!=view['sha256']:raise RuntimeError('Stale render merge')
    manifest['records']=[prior[key] for key in ('conservado','video_conservado','video_envelhecido') if key in prior]
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
import shutil, subprocess
python = shutil.which('python')
if not python: raise RuntimeError('System Python with Pillow required to create boards')
subprocess.run([python, str(Path(__file__).resolve()), '--board'], check=True)
print('REVIEW COMPLETE',len(records),'missing',missing,flush=True)
