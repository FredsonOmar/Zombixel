"""Verify current pavilion delivery from real artifacts; no engine/build side effects."""
from pathlib import Path
import hashlib
import json
import re
from PIL import Image
import audit_export as api

ROOT=api.ROOT
OUT=ROOT/'output/covered-market-pavilion'
MODEL=api.MODEL
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
claim=json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf8'))
assert claim['token']=='df2f164c14a94e6f9e8c65ccaac36b71'
meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'))
assert meta['sha256']==sha(MODEL)
audit=api.audit(MODEL)
assert audit['passed'],audit
for key in ('meshes','triangles'):
    assert meta[key]==audit['glb']['statistics'][key]
assert len(meta['sources'])==6
for source in meta['sources']:
    assert sha(ROOT/source['path'])==source['sha256']
builds=json.loads((OUT/'build-audit.json').read_text(encoding='utf8'))
assert builds['identical'] and len(builds['results'])==2
for row in builds['results']:
    assert row['sha256']==sha(MODEL) and row['audit']['passed']
    raw=OUT/'staging'/('build%d-raw.glb'%row['build'])
    assert sha(raw)==row['raw_sha256']
    assert not api.audit(raw)['tangent']['passed']
    assert row['repair']['after']['passed']
render=json.loads((OUT/'render-manifest.json').read_text(encoding='utf8'))
assert render['model_sha256']==sha(MODEL)
assert render['script_sha256']==sha(Path(__file__).parent/'render.py')
assert {row['view'] for row in render['images']}=={'hero','reverse','roof','detail'}
for row in render['images']:
    path=ROOT/row['file']
    assert sha(path)==row['sha256']
    with Image.open(path) as image:
        image.load()
        assert image.size==(1000,650)
board=json.loads((OUT/'board-manifest.json').read_text(encoding='utf8'))
assert board['model_sha256']==sha(MODEL)
assert board['sha256']==sha(ROOT/board['file'])
assert board['render_manifest_sha256']==sha(OUT/'render-manifest.json')
with Image.open(ROOT/board['file']) as image:image.load()
browser=json.loads((OUT/'viewer/browser-validation.json').read_text(encoding='utf8'))
assert browser['sha256']==sha(MODEL) and browser['orbit'] and browser['zoom'] and not browser['render_errors']
assert [row['mode'] for row in browser['results']]==['close','crash','unchanged-reopen']
assert all(row['sha256']==sha(MODEL) and row['listener_closed'] and row['supervisor_closed'] and row['browser_closed'] for row in browser['results'])
for name in ('hero','front','reverse','top'):
    with Image.open(OUT/'viewer'/('browser-'+name+'.png')) as image:image.load()
log=(OUT/'final-tests.log').read_text(encoding='utf8')
assert re.search(r'\nOK\s*$',log) and 'FAILED' not in log and 'skipped' not in log
tests=int(re.search(r'Ran (\d+) tests',log).group(1))
base=json.loads((OUT/'protected-baseline.json').read_text(encoding='utf8'))
drift=[{'path':p,'prior_sha256':v,'current_sha256':sha(ROOT/p) if (ROOT/p).is_file() else None} for p,v in base.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=v]
allowed={'assets/environment_3d/soviet_housing/bloco_baixo_video_conservado.glb','assets/environment_3d/soviet_housing/bloco_baixo_video_envelhecido.glb',
         'assets/environment_3d/agricultural_grain_silo/silo_agricola.asset.json'}
# A separate live production recorded visual approval in its metadata. Its GLB
# still matches the original baseline; retain the drift instead of restoring it.
silo=ROOT/'assets/environment_3d/agricultural_grain_silo/silo_agricola.glb'
assert sha(silo)==base[silo.relative_to(ROOT).as_posix()]
assert json.loads(silo.with_suffix('.asset.json').read_text(encoding='utf8'))['sha256']==sha(silo)
assert all(row['path'] in allowed for row in drift),drift
result={'status':'visual_resource_delivered_human_engine_integration_pending','designs':1,'glbs':1,'stalls':3,'pillars':6,
        'model':MODEL.relative_to(ROOT).as_posix(),'sha256':sha(MODEL),'model_bytes':MODEL.stat().st_size,
        'meshes':meta['meshes'],'triangles':meta['triangles'],'dimensions_m_z_up':meta['dimensions_m_z_up'],
        'embedded_images_decoded':audit['glb']['statistics']['decoded_images'],'tests_passed':tests,
        'renders_verified':len(render['images']),'builds_byte_identical':2,'browser_modes_verified':len(browser['results']),
        'baseline_total':len(base),'baseline_unchanged':len(base)-len(drift),'baseline_divergences_not_restored':drift,
        'central_STOP_preserved':Path('C:/Projects/regression-automation/state/STOP').exists(),
        'godot_import_and_regression':'not_launched_STOP_preserved','main_catalog_republished':False,
        'viewer_html_bytes':(OUT/'viewer/review.html').stat().st_size,
        'shared_renderer_source_bytes':(ROOT/'ferramentas/catalog_ui/viewer.js').stat().st_size,
        'shared_vendor_bytes':(ROOT/'ferramentas/catalog_ui/vendor.js').stat().st_size,
        'limitations':['Artistic proportions and simplified joints/sharp edges; aesthetic approval pending.',
                       'Wood-plank map is a grain approximation for beams, not a verified beam scan.',
                       'Finite support/aisle ray samples, not navigation/collision/structural certification.',
                       'Staged audited builds; GLB and metadata are separate atomic replacements, not crash-transactional pair.',
                       'No Godot, collision, LOD, commerce gameplay or integration.']}
(OUT/'delivery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(result,ensure_ascii=False,indent=2))
