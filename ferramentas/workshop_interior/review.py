"""Read-only, window-scoped viewer for the separately authored workshop interior."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'ferramentas'))
import review_glock19 as lifecycle

OUT = ROOT/'output/workshop-interior'
MODEL = ROOT/'assets/environment_3d/workshop_interior/interior_oficina.glb'
UI = ROOT/'ferramentas/catalog_ui'


def prepare():
    claim = json.loads((Path(__file__).parent/'ownership.json').read_text(encoding='utf-8'))
    if claim['asset_id'] != 'workshop_interior' or claim['owner'] != 'workshop-shed-approved-follow-on-interior':
        raise ValueError('Workshop interior ownership changed')
    meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    raw = MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta['sha256']:
        raise ValueError('Interior model and provenance differ')
    if lifecycle.validate_glb(raw) != meta['meshes']:
        raise ValueError('Interior mesh count differs from provenance')
    data = {'workshop-interior': {'label':meta['label'], 'url':'/asset.glb',
            'description':'Interior em corte · autoria local por script · em avaliação'}}
    page = (UI/'viewer.html').read_text(encoding='utf-8')
    page = page.replace('__MODEL_JSON__', json.dumps(data,ensure_ascii=False))
    page = page.replace('<title>Modelo 3D</title>', '<title>Interior da oficina — avaliação</title>')
    page = page.replace('</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Topo do corte</button>')
    runtime = (UI/'viewer.js').read_text(encoding='utf-8')
    fit = 'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;'
    if runtime.count(fit)!=1:
        raise ValueError('Shared viewer framing API changed')
    runtime = runtime.replace(fit, 'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.12;')
    # Cutaway floor depth must fit too, not only its front-facing extent.
    reset = 'function setView(view){'
    if runtime.count(reset)!=1:
        raise ValueError('Shared viewer reset API changed')
    runtime = runtime.replace(reset, reset+'controls.enableDamping=false;controls.update();')
    anchor = "if(view==='front')"
    if runtime.count(anchor) != 1:
        raise ValueError('Shared viewer camera API changed')
    runtime = runtime.replace(anchor, "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(0,targetY+fitDistance*.18,-fitDistance)}\n     else if(view==='front')")
    OUT.mkdir(parents=True,exist_ok=True)
    target = OUT/'review.html'
    if not target.is_file() or target.read_text(encoding='utf-8') != page:
        lifecycle.atomic_write(target,page.encode('utf-8'))
    return page.encode('utf-8'),runtime.encode('utf-8'),MODEL,meta


def main():
    lifecycle.OUT = OUT
    lifecycle.prepare = prepare
    lifecycle.main()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True,exist_ok=True)
        (OUT/'review-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
