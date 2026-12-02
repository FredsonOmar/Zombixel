"""Exact baseline83/candidate84 left-pier frontal capture.
Same front camera/daylight/emission83; existing left-front material assignment only.
"""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'left-pier84'
case=os.environ.get('PIER84_CASE','candidate')
assert case in ('baseline','candidate')
models=BASE/'bulb-light83/candidate' if case=='baseline' else OUT/'candidate-complete'
folder=OUT/'captures-complete'/case
assert not folder.exists()
claim=json.loads((OUT/'claim-refined84.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(claim['top_approval'])==claim['top_approval_sha256']
ADAPTER=Path(__file__).with_name('render_canopy65.py');source=ADAPTER.read_text()


def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)


replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')","variant = 'video_envelhecido'")
replace("case = os.environ.get('REVIEW65_CASE','candidate')","case = 'candidate'")
replace("models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'","models = Path(%r)"%str(models))
replace("folder = ROUND/'captures'/case/variant","folder = Path(%r)"%str(folder))
replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))","(('front',Vector((0,-1,0)),1),)")
replace("            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),\n            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),\n            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),","            'front': ((7.50,-12.2,2.6),(7.50,-4.84,2.0),55),\n            'bulb_detail': ((7.50,-7.35,3.04),(7.50,-4.84,3.02),60),")
namespace={'__file__':str(ADAPTER),'__name__':'fixture81_capture'}
exec(compile(source,str(ADAPTER),'exec'),namespace)
path=folder/'manifest.json';manifest=json.loads(path.read_text())
manifest['pier84_adapter_sha256']=sha(__file__)
manifest['pier84_case']=case
manifest['purpose']='Entrance paint84 vs exact83; left wall2triangles plus lower entry overlays/caps120triangles use existing paint61. All cornergeometry/materials/34images/door pose/emission/camera/light exact83; outside pink plinth and accepted roof79 untouched. Hidden overlay faces are authored colour continuation.'
path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('PIER84_CAPTURE_OK',case,flush=True)
