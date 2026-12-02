"""Additional roof-only inspection cameras for unchanged staging65 GLB."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ROUND = ROOT / 'output/soviet-housing-video-exterior/review-65'
ADAPTER = Path(__file__).with_name('render_canopy65.py')
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
receipt = json.loads((ROUND/'delivery-staging65.json').read_text())
model = ROUND/'candidate/bloco_baixo_video_envelhecido.glb'
expected = next(row['sha256'] for row in receipt['models'] if Path(row['candidate']).name==model.name)
assert sha(model)==expected
source = ADAPTER.read_text()

def replace(old,new):
    global source
    assert source.count(old)==1, old
    source=source.replace(old,new,1)

replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')", "variant = 'video_envelhecido'")
replace("case = os.environ.get('REVIEW65_CASE','candidate')", "case = 'candidate'")
replace("folder = ROUND/'captures'/case/variant", "folder = ROUND/'roof-extra-views'")
replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))", "(('roof_top',Vector((0,-1,1)),1),('roof_left',Vector((-.5,-1,.2)),1),('roof_right',Vector((.5,-1,.2)),1),('roof_below',Vector((0,-1,-.2)),1))")
replace("            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),\n            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),\n            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),", "            'roof_top': ((7.50,-7.8,8.0),(7.50,-5.15,3.15),38),\n            'roof_left': ((2.3,-9.3,5.5),(7.50,-5.15,3.10),44),\n            'roof_right': ((12.7,-9.3,5.5),(7.50,-5.15,3.10),44),\n            'roof_below': ((7.50,-10.7,1.6),(7.50,-5.20,3.10),38),")
namespace = {'__file__':str(ADAPTER),'__name__':'roof_extra65_capture'}
exec(compile(source,str(ADAPTER),'exec'),namespace)
assert sha(model)==expected
manifest_path=ROUND/'roof-extra-views/manifest.json'
manifest=json.loads(manifest_path.read_text())
manifest['extra_camera_adapter_sha256']=sha(__file__)
manifest['purpose']='More requested canopy views of unchanged staging65, not design revision or approval. Same sun/world/ground as initial inspection.'
manifest_path.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('ROOF_EXTRA65_OK',len(manifest['record']['renders']),expected,flush=True)
