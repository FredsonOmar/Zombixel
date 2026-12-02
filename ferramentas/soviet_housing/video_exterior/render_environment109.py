"""109 real plaster side edges, actualGLBreimport fixedcamera/light."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'output/soviet-housing-video-exterior/review-65/equal-window102'
OUT=BASE.parent/'environment109';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
accepted=json.loads((BASE/'user-ta-certo.json').read_text());source_model=next(x for x in accepted['models'] if x['case']=='closed');assert sha(source_model['path'])==source_model['sha256'];model={'path':str(OUT/'candidate/closed/bloco_baixo_video_envelhecido.glb')};model['sha256']=sha(model['path'])
folder=OUT/'capture';assert not folder.exists()
ADAPTER=Path(__file__).with_name('render_canopy65.py');source=ADAPTER.read_text()
def replace(old,new):
    global source
    assert source.count(old)==1,old
    source=source.replace(old,new,1)
replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')","variant = 'video_envelhecido'")
replace("case = os.environ.get('REVIEW65_CASE','candidate')","case = 'candidate'")
replace("models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'","models = Path(%r)"%str(Path(model['path']).parent))
replace("folder = ROUND/'captures'/case/variant","folder = Path(%r)"%str(folder))
replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))","(('detail',Vector((0,-1,0)),1),)")
poses="            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),\n            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),\n            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),"
replace(poses,"            'detail': ((5.20,-8.60,4.00),(7.50,-4.20,4.725),65),")
ns={'__file__':str(ADAPTER),'__name__':'environment109_capture'};exec(compile(source,str(ADAPTER),'exec'),ns)
p=folder/'manifest.json';m=json.loads(p.read_text());assert m['record']['model_sha256']==model['sha256'];m['environment109_adapter_sha256']=sha(__file__);m['purpose']='Actual109reimportsamecamera/light108context; only12sourcefront/bevel/returnfaceslocallyretessellatedanddeformedatsiderimsmidheight, allfinish/images/sill108/upperedge105/acceptedleaf102exact. Tinyrecessionartisticnotmeasured, noclaimofexactreferenceorhiddenhardware.';p.write_text(json.dumps(m,indent=2),encoding='utf-8');assert sha(model['path'])==model['sha256'];print('ENVIRONMENT109_CAPTURE_OK',p,flush=True)
