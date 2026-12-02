"""97 same-camera/detail/front comparison, retained96layout, novisibilityfilter."""
from pathlib import Path
import hashlib,json,os
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'output/soviet-housing-video-exterior/review-65/panel-detail97'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=json.loads((OUT/'claim.json').read_text());assert c['owner']=='soviet-housing-conversation-video-exterior'
ADAPTER=Path(__file__).with_name('render_canopy65.py')
for case in os.environ.get('DETAIL97_CAPTURE_CASES','before,after').split(','):
    assert case in ('before','after');models=Path(c['source_models'][0]['path']).parent if case=='before' else OUT/'candidate/closed'
    for view in os.environ.get('DETAIL97_CAPTURE_VIEWS','detail,front').split(','):
        assert view in ('detail','front');folder=OUT/'captures'/case/view;assert not folder.exists();source=ADAPTER.read_text()
        def replace(old,new):
            global source
            assert source.count(old)==1,old
            source=source.replace(old,new,1)
        replace("variant = os.environ.get('REVIEW65_VARIANT','video_envelhecido')","variant = 'video_envelhecido'")
        replace("case = os.environ.get('REVIEW65_CASE','candidate')","case = 'candidate'")
        replace("models = ROUND/'candidate' if case=='candidate' else ROUND/'baseline-review64/assets/environment_3d/soviet_housing'","models = Path(%r)"%str(models))
        replace("folder = ROUND/'captures'/case/variant","folder = Path(%r)"%str(folder))
        replace("(('front',Vector((0,-1,0)),1),('top',Vector((0,-1,1)),1),('oblique',Vector((-.5,-1,.2)),1))","((%r,Vector((0,-1,0)),1),)"%view)
        poses="            'front': ((7.50,-13.4,3.35),(7.50,-5.15,2.5),50),\n            'top': ((7.50,-8.7,8.1),(7.50,-5.15,2.75),43),\n            'oblique': ((3.25,-11.8,4.3),(7.40,-5.15,2.85),50),"
        replace(poses,"            'front': ((7.50,-12.2,2.6),(7.50,-4.84,2.0),55),\n            'detail': ((5.36,-8.10,2.15),(5.65,-4.74,1.99),58),")
        ns={'__file__':str(ADAPTER),'__name__':'detail97_capture'};exec(compile(source,str(ADAPTER),'exec'),ns)
        path=folder/'manifest.json';m=json.loads(path.read_text());m['detail97_adapter_sha256']=sha(__file__);m['purpose']='Reimported actualclosedGLB A/B, samecamera/light perview; no modelvisibilityfilter. Door95/top79 preserved. Photo camera andlighting notmatched.';m['case97']=case
        path.write_text(json.dumps(m,indent=2),encoding='utf-8');print('DETAIL97_CAPTURE_OK',case,view,flush=True)
