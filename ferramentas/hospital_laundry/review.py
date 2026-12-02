"""Isolated, read-only review of the hospital laundry GLB."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as lifecycle

OUT = ROOT / 'output/hospital-laundry'
MODEL = ROOT / 'assets/environment_3d/hospital_laundry/hospital_laundry.glb'
UI = ROOT / 'ferramentas/catalog_ui'


def prepare():
    # Validate the real exported model against its metadata on every open.
    meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    raw = MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta['sha256']:
        raise ValueError('GLB e metadados possuem hashes diferentes')
    if lifecycle.validate_glb(raw) != meta['meshes']:
        raise ValueError('Inventário de malhas do GLB difere dos metadados')
    data = {'hospital-laundry': {'label': meta['label'], 'url': '/asset.glb',
            'description': 'Lavanderia hospitalar autoral; avaliação estética pendente'}}
    page = (UI / 'viewer.html').read_text(encoding='utf-8').replace('__MODEL_JSON__', json.dumps(data, ensure_ascii=False))
    page = page.replace('<title>Modelo 3D</title>', '<title>Lavanderia hospitalar — avaliação</title>')
    page = page.replace('</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Outro ângulo</button><button data-view="top">Planta</button>')
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    anchor = "if(view==='front')"
    if runtime.count(anchor) != 1:
        raise ValueError('Viewer compartilhado incompatível: âncora de câmera')
    runtime = runtime.replace(anchor, "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(fitDistance*.25,targetY+fitDistance*.8,fitDistance)}\n     else if(view==='front')")
    runtime = runtime.replace('targetY+fitDistance*.39', 'targetY+fitDistance*.65')
    fit = 'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;'
    if runtime.count(fit) != 1:
        raise ValueError('Viewer compartilhado incompatível: enquadramento')
    runtime = runtime.replace(fit, 'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.10;')
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / 'review.html'
    if not path.exists() or path.read_text(encoding='utf-8') != page:
        lifecycle.atomic_write(path, page.encode('utf-8'))
    return page.encode('utf-8'), runtime.encode('utf-8'), MODEL, meta


if __name__ == '__main__':
    lifecycle.OUT = OUT
    lifecycle.prepare = prepare
    try:
        lifecycle.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
