"""Guardhouse-only configuration, reusing original viewer and lifecycle."""
from pathlib import Path
import hashlib
import json
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'ferramentas'))
import review_glock19 as lifecycle
OUT=ROOT/'output/guardhouse'
MODEL=ROOT/'assets/environment_3d/guardhouse/guarita.glb'


def prepare():
    meta=json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    raw=MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=meta['sha256'] or lifecycle.validate_glb(raw)!=meta['meshes']:
        raise ValueError('Modelo e inventário não correspondem')
    models={'guardhouse':{'label':meta['label'],'url':'/asset.glb','description':'Exterior autoral por script, sem integração ao mundo'}}
    page=(lifecycle.UI/'viewer.html').read_text(encoding='utf-8').replace('__MODEL_JSON__',json.dumps(models,ensure_ascii=False))
    page=page.replace('<title>Modelo 3D</title>','<title>Guarita de vigilância — avaliação</title>')
    page=page.replace('</style>','.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:8px 12px;border:1px solid #bbb;border-radius:5px;background:white;cursor:pointer}</style>')
    page=page.replace('<button data-view="reset">Reiniciar</button>','<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Porta de serviço</button><button data-view="top">Cobertura</button>')
    runtime=(lifecycle.UI/'viewer.js').read_text(encoding='utf-8')
    anchor="if(view==='front')"
    if runtime.count(anchor)!=1:
        raise ValueError('Renderer compartilhado mudou')
    runtime=runtime.replace(anchor,"if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(0,targetY+fitDistance*.18,-fitDistance)}else if(view==='front')")
    OUT.mkdir(parents=True,exist_ok=True)
    lifecycle.atomic_write(OUT/'review.html',page.encode('utf-8'))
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
