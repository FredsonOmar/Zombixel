"""Reimport exact staging/baseline GLBs; front/top/oblique canopy inspection.
Identical cameras, sun, world and ground for A/B. New views, not camera16 fit.
"""
import hashlib
import json
import os
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
ROUND = ROOT / 'output/soviet-housing-video-exterior/review-65'
CORE = ROOT / 'ferramentas/soviet_housing/render.py'
variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')
case = os.environ.get('REVIEW65_CASE','candidate')
assert variant in ('video_envelhecido','video_conservado') and case in ('candidate','baseline')
models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'
folder = ROUND/'captures'/case/variant
assert not folder.exists(),'Fresh capture directory required'
model = models/('bloco_baixo_'+variant+'.glb')
assert model.is_file()
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
claim = json.loads((ROUND/'production-claim.json').read_text())
assert claim['owner']=='soviet-housing-conversation-video-exterior'
source = CORE.read_text()
source = source.split("if __name__=='__main__':")[0]

def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)

replace("OUT = ROOT / 'output/soviet-housing-low'", 'OUT = Path(%r)'%str(folder))
replace("path = ROOT / 'assets/environment_3d/soviet_housing' / ('bloco_baixo_' + variant + '.glb')", "path = Path(%r) / ('bloco_baixo_' + variant + '.glb')"%str(models))
replace('scene.cycles.samples = 48','scene.cycles.samples = 24')
replace('scene.render.resolution_x = 1600','scene.render.resolution_x = 1200')
replace('scene.render.resolution_y = 820','scene.render.resolution_y = 900')
replace('background.inputs[\'Strength\'].default_value = .10',"background.inputs['Strength'].default_value = .25")
replace('sun_data.energy = 3.5','sun_data.energy = 1.0')
replace('sun_data.angle = 0.025','sun_data.angle = .20')
a=source.index('    for label, direction, scale in (')
b=source.index('        selected_views=',a)
source=source[:a]+"    for label,direction,scale in (('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1)):\n"+source[b:]
replace('        camera_data.ortho_scale = scale', '''        camera_data.ortho_scale = scale
        poses = {
            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),
            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),
            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),
        }
        position,look_at,lens = poses[label]
        camera.location=Vector(position)
        target=Vector(look_at)
        camera_data.lens=lens
        aim(camera,target)''')
for key in ('HOUSING_VIEWS','HOUSING_ROOF_ONLY','HOUSING_MATERIAL_DETAIL_ONLY','HOUSING_PREVIEW_ONLY'):
    os.environ.pop(key,None)
namespace={'__file__':str(CORE),'__name__':'canopy65_inspection'}
exec(compile(source,str(CORE),'exec'),namespace)
row=namespace['render_variant'](variant)
assert row['model_sha256']==sha(model)
manifest={'case':case,'variant':variant,'record':row,'adapter_sha256':sha(__file__),'core_sha256':sha(CORE),'lighting':'Core sun/world/ground, energy1/angle.20/world.25/AgX-.35; no fixture light or floor63 change. New fixed inspection cameras; not reference-camera recovery.'}
(folder/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('CAPTURE65_OK',case,variant,len(row['renders']),flush=True)
