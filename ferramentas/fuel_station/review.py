"""Fuel-station adapter: existing renderer and window-scoped read-only lifecycle."""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as lifecycle
from validate import Audit

OUT = ROOT / 'output/fuel-station'
MODEL = ROOT / 'assets/environment_3d/fuel_station/fuel_station.glb'
UI = ROOT / 'ferramentas/catalog_ui'


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    raw = MODEL.read_bytes()
    if hashlib.sha256(raw).hexdigest() != meta['sha256']:
        raise ValueError('Model and provenance hash differ')
    audit = Audit(MODEL).run()
    if audit['errors'] or audit['warnings']:
        raise ValueError('Model failed resource audit: ' + json.dumps(audit))
    if audit['statistics']['meshes'] != meta['meshes'] or audit['statistics']['triangles'] != meta['triangles']:
        raise ValueError('Model inventory differs from metadata')
    data = {'fuel-station': {'label': meta['label'], 'url': '/asset.glb',
            'description': 'Exterior autoral por script local; avaliação visual pendente'}}
    page = (UI / 'viewer.html').read_text(encoding='utf-8').replace('__MODEL_JSON__', json.dumps(data, ensure_ascii=False))
    page = page.replace('<title>Modelo 3D</title>', '<title>Posto de combustível — avaliação</title>')
    page = page.replace('</style>', '.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page = page.replace('<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Cobertura</button>')
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    runtime = runtime.replace("if(view==='front')", "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(0,targetY+fitDistance*.22,-fitDistance)}\n     else if(view==='front')")
    runtime = runtime.replace('targetY+fitDistance*.39', 'targetY+fitDistance*.23')
    runtime = runtime.replace('ground.position.y=-.012', 'ground.position.y=-.30')
    runtime = runtime.replace('))*1.48;', '))*1.28;')
    page_path = OUT / 'review.html'
    if not page_path.is_file() or page_path.read_text(encoding='utf-8') != page:
        lifecycle.atomic_write(page_path, page.encode('utf-8'))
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
