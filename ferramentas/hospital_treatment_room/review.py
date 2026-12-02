"""One-model configuration of the existing read-only window-owned renderer."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas'))
import review_glock19 as lifecycle

spec=importlib.util.spec_from_file_location('treatment_glb_audit',ROOT/'ferramentas/fuel_station/validate.py')
audit_module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)
OUT=ROOT/'output/hospital-treatment-room'
MODEL=ROOT/'assets/environment_3d/hospital_treatment_room/hospital_treatment_room.glb'
UI=ROOT/'ferramentas/catalog_ui'


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    claim=json.loads((MODEL.parent/'production-claim.json').read_text(encoding='utf-8'))
    if meta['owner']!=claim['owner'] or meta['owner']!='hospital-entrance-and-nursing-sequence':
        raise ValueError('Treatment-room ownership record changed')
    if hashlib.sha256(MODEL.read_bytes()).hexdigest()!=meta['sha256']:
        raise ValueError('Treatment GLB differs from provenance')
    audit=audit_module.Audit(MODEL).run()
    if audit['errors'] or audit['warnings']:
        raise ValueError('Treatment GLB audit: '+json.dumps(audit))
    stats=audit['statistics']
    if stats['meshes']!=meta['meshes'] or stats['triangles']!=meta['triangles']:
        raise ValueError('Treatment GLB inventory mismatch')
    models={'hospital-treatment-room':{'label':meta['label'],'url':'/asset.glb','description':'Geometria autoral por script; avaliação visual pendente'}}
    page=(UI/'viewer.html').read_text(encoding='utf-8').replace('__MODEL_JSON__',json.dumps(models,ensure_ascii=False))
    page=page.replace('<title>Modelo 3D</title>','<title>Sala de tratamento — avaliação</title>')
    page=page.replace('</style>','.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page=page.replace('<button data-view="reset">Reiniciar</button>','<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Planta</button>')
    runtime=(UI/'viewer.js').read_text(encoding='utf-8')
    runtime=runtime.replace("if(view==='front')","if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(-fitDistance*.4,targetY+fitDistance*.75,-fitDistance)}\n     else if(view==='front')")
    runtime=runtime.replace('targetY+fitDistance*.39','targetY+fitDistance*.65')
    runtime=runtime.replace('ground.position.y=-.012','ground.position.y=-.25')
    fit='fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;'
    if runtime.count(fit)!=1:
        raise ValueError('Shared viewer fit API changed')
    runtime=runtime.replace(fit,'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.10;')
    path=OUT/'review.html'
    if not path.is_file() or path.read_text(encoding='utf-8')!=page:
        lifecycle.atomic_write(path,page.encode('utf-8'))
    return page.encode('utf-8'),runtime.encode('utf-8'),MODEL,meta


if __name__=='__main__':
    lifecycle.OUT=OUT
    lifecycle.prepare=prepare
    try:
        lifecycle.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
