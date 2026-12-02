"""Bomba manual: validate the original and reuse the window-scoped shared viewer."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys
import time

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'ferramentas'))
import review_glock19 as lifecycle
spec=importlib.util.spec_from_file_location('fence_stile_viewer_audit',ROOT/'ferramentas/fuel_station/validate.py')
validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
OUT=ROOT/'output/rural-hand-pump/viewer'
MODEL=ROOT/'assets/environment_3d/rural_hand_pump/bomba_manual_rural.glb'
UI=ROOT/'ferramentas/catalog_ui'
OWNER='fuel-market-urban-industrial-follow-on'
ASSET_ID='rural_hand_pump'
original_atomic=lifecycle.atomic_write


def atomic_write(path,data):
    for attempt in range(6):
        try:return original_atomic(path,data)
        except PermissionError:
            if attempt==5:raise
            time.sleep(.05*(attempt+1))


def replace_once(text,anchor,value):
    if text.count(anchor)!=1:raise ValueError('Shared viewer contract changed: '+anchor)
    return text.replace(anchor,value)


def check_claim():
    claim=json.loads((HERE/'ownership.json').read_text(encoding='utf8'))
    if claim['asset_id']!=ASSET_ID or claim['owner']!=OWNER or claim['status'] not in ('reserved','visual_resource_delivered_human_engine_integration_pending'):
        raise ValueError('Pump ownership/status changed')
    return claim


def prepare():
    check_claim()
    meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf8'))
    if hashlib.sha256(MODEL.read_bytes()).hexdigest()!=meta['sha256']:raise ValueError('Pump provenance mismatch')
    report=validator.Audit(MODEL).run()
    if report['errors'] or report['warnings']:raise ValueError(report)
    if any(report['statistics'][key]!=meta[key] for key in ('meshes','triangles')):raise ValueError('Pump inventory mismatch')
    data={'rural-hand-pump':{'label':'Bomba manual rural','url':'/asset.glb','description':'Estrutura autoral estática; estética e integração pendentes'}}
    page=replace_once((UI/'viewer.html').read_text(encoding='utf8'),'__MODEL_JSON__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c'))
    page=replace_once(page,'<title>Modelo 3D</title>','<title>Bomba manual rural — avaliação</title>')
    page=replace_once(page,'</style>','[hidden]{display:none!important}.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:white;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page=replace_once(page,'<button data-view="reset">Reiniciar</button>','<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Topo</button>')
    runtime=(UI/'viewer.js').read_text(encoding='utf8')
    runtime=replace_once(runtime,'function setView(view){','function setView(view){\n const damping=controls.enableDamping;controls.enableDamping=false;controls.update();controls.enableDamping=damping;')
    runtime=replace_once(runtime,"if(view==='front')","if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(-fitDistance*.4,targetY+fitDistance*.5,-fitDistance)}\n else if(view==='front')")
    runtime=replace_once(runtime,'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;','fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.15;')
    runtime=replace_once(runtime,'ground.receiveShadow=true;scene.add(ground)','ground.receiveShadow=true')
    # Keep a fine shadow map, then fit its frustum to this prop after loading.
    # The shared renderer and canonical mesh remain unchanged.
    runtime=replace_once(runtime,'key.shadow.mapSize.set(1024,1024);key.shadow.camera.left=-12;key.shadow.camera.right=12;key.shadow.camera.top=12;key.shadow.camera.bottom=-12;key.shadow.bias=-.0003;',
                         'key.shadow.mapSize.set(2048,2048);key.shadow.camera.left=-3;key.shadow.camera.right=3;key.shadow.camera.top=3;key.shadow.camera.bottom=-3;key.shadow.bias=-.00003;')
    runtime=replace_once(runtime,'targetY=height*.48;', '''targetY=height*.48;
     key.target.position.set(0,targetY,0);scene.add(key.target);
     key.position.set(-3*radius,targetY+5*radius,4*radius);
     const d=key.position.distanceTo(key.target.position);
     key.shadow.camera.left=-2.6*radius;key.shadow.camera.right=2.6*radius;
     key.shadow.camera.top=2.6*radius;key.shadow.camera.bottom=-2.6*radius;
     key.shadow.camera.near=Math.max(radius*.05,d-2.5*radius);key.shadow.camera.far=d+3*radius;
     key.shadow.bias=.0001;key.shadow.normalBias=radius*.004;key.shadow.camera.updateProjectionMatrix();''')
    runtime=replace_once(runtime,'camera.near=Math.max(radius/1000,.005);camera.far=radius*80;',
                         'camera.near=Math.max(radius/40,.001);camera.far=radius*48;')
    OUT.mkdir(parents=True,exist_ok=True);path=OUT/'review.html'
    if not path.exists() or path.read_text(encoding='utf8')!=page:atomic_write(path,page.encode('utf8'))
    return page.encode('utf8'),runtime.encode('utf8'),MODEL,meta


if __name__=='__main__':
    lifecycle.OUT=OUT;lifecycle.prepare=prepare;lifecycle.atomic_write=atomic_write
    try:lifecycle.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True);(OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf8')
        raise
