"""Pavilion-only adapter: original asset, existing renderer/window lifecycle.

Validate on opening; no generator, engine, polling, startup, or resident server.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'ferramentas'))
import review_glock19 as lifecycle

spec = importlib.util.spec_from_file_location('pavilion_glb_audit', ROOT / 'ferramentas/fuel_station/validate.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
OUT = ROOT / 'output/covered-market-pavilion/viewer'
MODEL = ROOT / 'assets/environment_3d/covered_market_pavilion/pavilhao_feira.glb'
UI = ROOT / 'ferramentas/catalog_ui'
TOKEN = 'df2f164c14a94e6f9e8c65ccaac36b71'
_base_atomic_write = lifecycle.atomic_write


def atomic_write(path, data):
    for attempt in range(6):
        try:
            return _base_atomic_write(path, data)
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(.05 * (attempt + 1))


def replace_once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError('Shared viewer contract changed: ' + anchor)
    return text.replace(anchor, replacement)


def prepare():
    claim = json.loads((Path(__file__).parent / 'ownership.json').read_text(encoding='utf-8'))
    if claim['token'] != TOKEN:
        raise ValueError('Pavilion ownership changed; refusing publication')
    meta = json.loads(MODEL.with_suffix('.asset.json').read_text(encoding='utf-8'))
    if hashlib.sha256(MODEL.read_bytes()).hexdigest() != meta['sha256']:
        raise ValueError('Pavilion GLB differs from provenance')
    audit = validator.Audit(MODEL).run()
    if audit['errors'] or audit['warnings']:
        raise ValueError('Pavilion resource audit failed: ' + json.dumps(audit))
    if any(audit['statistics'][key] != meta[key] for key in ('meshes', 'triangles')):
        raise ValueError('Pavilion inventory mismatch')
    data = {'covered-market-pavilion': {'label': 'Pavilhão de feira', 'url': '/asset.glb',
            'description': 'Exterior autoral por script local; avaliação visual pendente'}}
    page = replace_once((UI / 'viewer.html').read_text(encoding='utf-8'), '__MODEL_JSON__', json.dumps(data, ensure_ascii=False).replace('<', '\\u003c'))
    page = replace_once(page, '<title>Modelo 3D</title>', '<title>Pavilhão de feira — avaliação</title>')
    page = replace_once(page, '</style>', '[hidden]{display:none!important}.views{display:flex!important;position:absolute;bottom:12px;left:12px;gap:6px;z-index:2}.views button{padding:7px 12px;background:#fff;border:1px solid #bbb;border-radius:6px;cursor:pointer}</style>')
    page = replace_once(page, '<button data-view="reset">Reiniciar</button>', '<button data-view="reset">3/4</button><button data-view="front">Frente</button><button data-view="reverse">Verso</button><button data-view="top">Cobertura</button>')
    runtime = (UI / 'viewer.js').read_text(encoding='utf-8')
    runtime = replace_once(runtime, 'function setView(view){', 'function setView(view){\n     const damping=controls.enableDamping;controls.enableDamping=false;controls.update();controls.enableDamping=damping;')
    runtime = replace_once(runtime, "if(view==='front')", "if(view==='reverse'){camera.up.set(0,1,0);camera.position.set(-fitDistance*.4,targetY+fitDistance*.5,-fitDistance)}\n     else if(view==='front')")
    runtime = replace_once(runtime, 'fitDistance=Math.max(size.y/(2*Math.tan(vfov/2)),size.x/(2*Math.tan(hfov/2)),size.z/(2*Math.tan(hfov/2)))*1.48;', 'fitDistance=radius/Math.sin(Math.min(vfov,hfov)/2)*1.15;')
    runtime = replace_once(runtime, 'ground.receiveShadow=true;scene.add(ground)', 'ground.receiveShadow=true')
    OUT.mkdir(parents=True, exist_ok=True)
    target = OUT / 'review.html'
    if not target.is_file() or target.read_text(encoding='utf-8') != page:
        atomic_write(target, page.encode('utf-8'))
    return page.encode('utf-8'), runtime.encode('utf-8'), MODEL, meta


if __name__ == '__main__':
    lifecycle.OUT = OUT
    lifecycle.prepare = prepare
    lifecycle.atomic_write = atomic_write
    try:
        lifecycle.main()
    except Exception:
        import traceback
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'review-error.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise
