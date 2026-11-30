"""Same inspection cameras and lighting as extra65; roof patina79 only, fixed77 leaves/shape/images/light."""
import hashlib
import os
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'roof-patina79'
variant=os.environ.get('PATINA79_VARIANT','video_envelhecido')
assert variant in ('video_envelhecido','video_conservado')
ADAPTER=Path(__file__).with_name('render_canopy65.py')
source=ADAPTER.read_text()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
model=OUT/'candidate-soft'/('bloco_baixo_'+variant+'.glb')
expected=sha(model)


def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)


replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')", "variant = %r"%variant)
replace("case = os.environ.get('REVIEW65_CASE','candidate')", "case = 'candidate'")
replace("models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'", "models = ROUND/'roof-patina79/candidate-soft'")
replace("folder = ROUND/'captures'/case/variant", "folder = ROUND/'roof-patina79/inspection-soft'/variant")
replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))", "(('roof_top',Vector((0,-1,1)),1),('roof_left',Vector((-.5,-1,.2)),1),)")
replace("            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),\n            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),\n            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),", "            'roof_top': ((7.50,-7.8,8.0),(7.50,-5.15,3.15),38),\n            'roof_left': ((2.3,-9.3,5.5),(7.50,-5.15,3.10),44),\n            'roof_right': ((12.7,-9.3,5.5),(7.50,-5.15,3.10),44),\n            'roof_below': ((7.50,-10.7,1.6),(7.50,-5.20,3.10),38),")
namespace={'__file__':str(ADAPTER),'__name__':'patina79_capture'}
exec(compile(source,str(ADAPTER),'exec'),namespace)
assert sha(model)==expected
path=OUT/'inspection-soft'/variant/'manifest.json'
manifest=json.loads(path.read_text());manifest['patina79_inspection_adapter_sha256']=sha(__file__)
manifest['purpose']='Top patina79, centre/separate profiles/geometry71 fixed, same cameras/light as extra65. No aesthetic acceptance or reference camera recovery.'
path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('PATINA79_CAPTURE_OK',expected,flush=True)
