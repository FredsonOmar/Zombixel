"""Final bounded review03 capture, preserving review02 A/B cameras.
Use REVIEW03_VARIANT=video_conservado and REVIEW03_VIEWS=entrada,hero_vertical.
No model writes; imports the actual GLB and merges only identical-model evidence.
"""
import hashlib,json,os
from pathlib import Path
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'output/soviet-housing-video-exterior/review-03/final'
OUT.mkdir(parents=True,exist_ok=True)
CORE=ROOT/'ferramentas/soviet_housing/render.py'
BASE=ROOT/'output/soviet-housing-video-exterior/review-03/baseline-review02/output/soviet-housing-video-exterior/review-02/final/new/manifest.json'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
baseline=json.loads(BASE.read_text());variant=os.environ['REVIEW03_VARIANT']
if variant not in ('video_conservado','video_envelhecido'):raise ValueError(variant)
views=os.environ.get('REVIEW03_VIEWS','entrada,hero_vertical')
if not set(views.split(',')).issubset({'full','roof','entrada','sacadas','hero_vertical'}):raise ValueError(views)
for key in ('HOUSING_ROOF_ONLY','HOUSING_MATERIAL_DETAIL_ONLY','HOUSING_PREVIEW_ONLY'):os.environ.pop(key,None)
os.environ['HOUSING_VIEWS']=views
source=CORE.read_text().split("if __name__=='__main__':")[0]

def replace(old,new):
    global source
    if source.count(old)!=1:raise RuntimeError('Unexpected shared renderer source: '+old)
    source=source.replace(old,new,1)

replace("OUT = ROOT / 'output/soviet-housing-low'",'OUT = Path(%r)'%str(OUT))
replace('scene.cycles.samples = 48','scene.cycles.samples = 24')
replace('scene.render.resolution_x = 1600','scene.render.resolution_x = 1200')
replace('scene.render.resolution_y = 820','scene.render.resolution_y = 760')
replace('    width, depth, height = hi - lo','    lo, hi = BASE_LO.copy(), BASE_HI.copy()\n    center = (lo + hi) / 2\n    width, depth, height = hi - lo')
start=source.index('    for label, direction, scale in (');end=source.index('        selected_views=',start)
source=source[:start]+"    for label,direction,scale in (\n        ('full',Vector((-.33,-1,.16)),overview_scale*1.1),\n        ('roof',Vector((-.35,-1,.90)),overview_scale*1.1),\n        ('entrada',Vector((-.20,-1,.05)),12.0),\n        ('sacadas',Vector((-.30,-1,.12)),14.0),\n        ('hero_vertical',Vector((-.20,-1,.05)),18.0),\n    ):\n"+source[end:]
start=source.index("        if label=='detalhe':");end=source.index('        camera.location',start)
source=source[:start]+"        if label=='entrada': target=Vector((8.5,lo.y,lo.z+2.5))\n        if label=='sacadas': target=Vector((width*.25,lo.y,lo.z+height*.55))\n        scene.render.resolution_x=576 if label=='hero_vertical' else 1200\n        scene.render.resolution_y=1024 if label=='hero_vertical' else 760\n        camera_data.lens=32 if label=='hero_vertical' else 48\n"+source[end:]
replace('        aim(camera, target)',"        if label=='hero_vertical':\n            camera.location=Vector((3.0,-14.0,1.55))\n            target=Vector((7.7,-4.5,5.8))\n        aim(camera, target)")
replace('        camera_data.ortho_scale = scale',"        camera_data.ortho_scale = scale\n        sun_data.energy=1.0 if label=='hero_vertical' else 3.5\n        sun_data.angle=.20 if label=='hero_vertical' else .025\n        background.inputs['Strength'].default_value=.25 if label=='hero_vertical' else .10")
ns={'__file__':str(CORE),'__name__':'review03_final','BASE_LO':Vector(baseline['baseline_bounds'][0]),'BASE_HI':Vector(baseline['baseline_bounds'][1])}
exec(compile(source,str(CORE),'exec'),ns)
record=ns['render_variant'](variant)
# Underlying renderer records actual camera and target after the scoped override.
for view in record['renders']:
    view['lens_mm']=32 if view['view']=='hero_vertical' else 48
    view['purpose']='additional low viewpoint with softer daylight; not exact camera calibration or matched A/B lighting' if view['view']=='hero_vertical' else 'matched review02 camera and daylight'
path=OUT/'manifest.json'
old=json.loads(path.read_text()) if path.exists() else {'records':[]}
records={r['variant']:r for r in old['records']}
previous=records.get(variant)
if previous and previous['model_sha256']==record['model_sha256']:
    combined={v['view']:v for v in previous['renders']};combined.update({v['view']:v for v in record['renders']});record['renders']=[combined[k] for k in ('full','roof','entrada','sacadas','hero_vertical') if k in combined]
records[variant]=record
for row in records.values():
    if sha(row['model'])!=row['model_sha256']:raise RuntimeError('Model changed during capture')
    for v in row['renders']:
        if sha(v['path'])!=v['sha256']:raise RuntimeError('Image changed')
manifest={'renderer':'Mixar Cycles 24 samples, matched review02 daylight; hero32mm low viewpoint additional','renderer_source_sha256':sha(CORE),'adapter_sha256':sha(__file__),'baseline_manifest_sha256':sha(BASE),'baseline_bounds':baseline['baseline_bounds'],'records':[records[k] for k in ('video_conservado','video_envelhecido') if k in records]}
path.write_text(json.dumps(manifest,indent=2))
print('FINAL_CAPTURE_OK',variant,views,flush=True)
