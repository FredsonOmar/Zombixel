"""Exact baseline86/candidate87 missing secondleaf frontal capture.
Same camera/light83/wear85; only add missing left secondleaf, right leaf unchanged.
"""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65'
OUT=BASE/'second-leaf87'
case=os.environ.get('SECOND87_CASE','candidate')
assert case in ('baseline','candidate')
models=BASE/'door-photo86/candidate' if case=='baseline' else OUT/'candidate'
folder=OUT/'captures'/case
assert not folder.exists()
claim=json.loads((OUT/'claim.json').read_text());assert claim['owner']=='soviet-housing-conversation-video-exterior'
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
manifest['second87_adapter_sha256']=sha(__file__)
manifest['second87_case']=case
manifest['purpose']='Secondleaf87 corrects missing left door confirmed by user, not an empty left doorway. Adds static recessed leaf only; right86door/lamplight83/paint85/top79/materials/images/camera unchanged. Recess/dimensions authorial, no hidden mechanism/interior inferred.'
path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('SECOND87_CAPTURE_OK',case,flush=True)
