"""Open94 separate static inspection; front and oblique, no new interior."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'door-frame94/open-inspection'
case=os.environ.get('OPEN94_CASE','candidate')
assert case in ('baseline','candidate')
models=BASE/'door-frame94/candidate' if case=='baseline' else OUT/'candidate'
folder=OUT/'captures'/case
assert not folder.exists()
claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(OUT.parent/'delivery94.json')==claim['delivery94_sha256']
ADAPTER=Path(__file__).with_name('render_canopy65.py');source=ADAPTER.read_text()


def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)


replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')","variant = 'video_envelhecido'")
replace("case = os.environ.get('REVIEW65_CASE','candidate')","case = 'candidate'")
replace("models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'","models = Path(%r)"%str(models))
replace("folder = ROUND/'captures'/case/variant","folder = Path(%r)"%str(folder))
replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))","(('front',Vector((0,-1,0)),1),('oblique',Vector((-.5,-1,.2)),1))")
replace("            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),\n            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),\n            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),","            'front': ((7.50,-12.2,2.6),(7.50,-4.84,2.0),55),\n            'oblique': ((5.15,-10.5,2.9),(7.50,-4.45,1.95),55),")
namespace={'__file__':str(ADAPTER),'__name__':'open94_capture'}
exec(compile(source,str(ADAPTER),'exec'),namespace)
path=folder/'manifest.json';manifest=json.loads(path.read_text())
manifest['open94_adapter_sha256']=sha(__file__)
manifest['open94_case']=case
manifest['purpose']='Separate static75degree opening of both94leafassemblies with handles. Originalclosed94unchanged. Existingdarkbacking kept; no interior or workinghinges invented. Frame/top/light/materials preserved. Frontcamera matches94, oblique is extra inspection.'
path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('OPEN94_CAPTURE_OK',case,flush=True)
